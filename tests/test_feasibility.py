"""Scientific contracts: formats, power, missingness, and conservative filtering."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np
from scipy import signal

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studies/robot-baseline'))
import feasibility as f
from analyze import decode_pcm


class FeasibilityContracts(unittest.TestCase):
    def setUp(self):
        self.config=json.loads((ROOT/'studies/robot-baseline/feasibility.json').read_text())

    def test_packed_24_bit_extremes_and_channel_order(self):
        ints=np.array([-8388608,-1,0,8388607,123456,-234567],dtype=np.int32)
        u=ints&0xffffff
        payload=np.column_stack([u&255,(u>>8)&255,(u>>16)&255]).astype(np.uint8).tobytes()
        np.testing.assert_array_equal(decode_pcm(payload,3,2),ints.reshape(-1,2)/8388608.)

    def test_alignment_never_uses_future_values_or_fills_stale_gaps(self):
        idx,age,usable=f.causal_align(np.array([2.,7.]),np.array([10.,20.]),np.arange(10.),2.)
        np.testing.assert_array_equal(usable,[False,False,True,True,True,False,False,True,True,True])
        self.assertEqual(idx[6],0)
        self.assertEqual(age[6],4)

    def test_native_temporal_features_preserve_spikes_and_do_not_look_ahead(self):
        t=np.arange(60.);x=t.copy();x[40]=1000
        original=x.copy()
        ref,med,slope=f.temporal_features(t,x)
        np.testing.assert_array_equal(x,original)
        self.assertAlmostEqual(slope[30],60)
        self.assertLess(med[39],40)
        self.assertEqual(ref,17)

    def test_zero_noise_mask_roundtrips_and_attenuation_is_bounded(self):
        cfg=self.config['audio'];rng=np.random.default_rng(18)
        x=rng.normal(0,.01,48000)
        y,details=f.spectral_suppress(x,48000,np.zeros(1025),cfg)
        np.testing.assert_allclose(x,y,atol=1e-14)
        self.assertEqual(details['minimum_mask_gain'],1)
        z,details=f.spectral_suppress(x,48000,np.ones(1025),cfg)
        np.testing.assert_allclose(z,x*.25,atol=1e-14)

    def test_welch_band_power_has_physical_scaling(self):
        fs=48000;t=np.arange(fs)/fs;x=.1*np.sin(2*np.pi*3000*t)
        freq,p=signal.welch(x,fs,nperseg=2048,noverlap=1536)
        self.assertAlmostEqual(p.sum()*(freq[1]-freq[0]),.1**2/2,places=8)
        features,_=f.spectral_features(p,freq,self.config['audio'])
        self.assertAlmostEqual(features['band_1000_4000_dbfs'],10*np.log10(.1**2/2),places=5)
        self.assertAlmostEqual(features['centroid_hz'],3000,places=3)

    def test_comparisons_exclude_startup_clipping_and_partial_windows(self):
        rows=[dict(approximate_session_s=t,window_s=1,startup_flag=int(t==5),
                   near_full_scale_count=int(t==7),capture_loss_flag=1) for t in [5,6,7,8.5]]
        np.testing.assert_array_equal(f.audio_window_mask(rows,5,9),[False,True,False,False])

    def test_optional_noise_processing_does_not_run_by_default(self):
        with patch.object(f,'listening_trials') as listen, patch.object(f,'microphone_alignment') as align:
            self.assertIsNone(f.optional_noise_trials(None,self.config,{},{}))
            self.assertIsNone(f.optional_noise_trials(None,{}, {},{}))
            listen.assert_not_called();align.assert_not_called()

    def test_interval_context_preserves_pre_post_and_bounds_short_tail(self):
        cfg=self.config['interval_review']
        spans=f.interval_bounds(150,397,429.625,cfg)
        self.assertEqual(spans['pre_context'],(0.,150,'context_only'))
        self.assertEqual(spans['start_transition'],(120,180,'context_only'))
        self.assertEqual(spans['post'],(412,429.625,'summary_candidate'))
        self.assertEqual(spans['post_context'],(397,429.625,'context_only'))
        self.assertEqual(f.interval_bounds(150,397,429.625,cfg,10)['heating_early'],
                         (175,205,'summary_candidate'))

    def test_cached_mask_handles_legacy_clips_partial_frames_and_proxy_offset(self):
        rows=[dict(audio_elapsed_s=t,window_s=1,startup_flag=int(t==0),
                   raw_peak_dbfs=0 if t==2 else -10) for t in range(5)]
        np.testing.assert_array_equal(f.cached_interval_mask(rows,0,4.5),[False,True,False,True,False])
        np.testing.assert_array_equal(f.cached_interval_mask(rows,1,4,-.01),[False,False,False,True,False])

    def test_source_tonal_contrast_does_not_call_flat_broadband_a_tone(self):
        cfg=self.config['source_review'];freq=np.fft.rfftfreq(8192,1/48000)
        flat=np.full((len(freq),2),1e-9)
        result=f.source_band_features(flat,freq,cfg)
        np.testing.assert_allclose(result['tone_local_contrast_db'],0,atol=1e-12)
        x=.1*np.sin(2*np.pi*11015.625*np.arange(48000)/48000)
        ff,p=signal.welch(x,48000,nperseg=8192,noverlap=6144)
        result=f.source_band_features(p[:,None],ff,cfg)
        self.assertGreater(result['tone_local_contrast_db'][0],40)
        self.assertAlmostEqual(result['tone_dbfs'][0],10*np.log10(.1**2/2),places=5)

    def test_source_frames_keep_file_time_and_exclude_full_scale_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);fs=48000;x=.02*np.sin(2*np.pi*230*np.arange(8*fs)/fs);x[int(6.5*fs)]=.99999
            with wave.open(str(raw/'audio_usb.wav'),'wb') as w:
                w.setnchannels(1);w.setsampwidth(4);w.setframerate(fs);w.writeframes((x*2147483648).astype('<i4').tobytes())
            freq,t,p,valid=f.source_window(raw,'rode',6,7,0,{'active_channel':0},self.config)
            self.assertGreater(valid.sum(),0);self.assertGreater((~valid).sum(),0)
            self.assertTrue(np.all(t>=6+8192/(2*fs)-1e-9));self.assertTrue(np.all(t<=7-8192/(2*fs)+1e-9))
            self.assertTrue(np.all(abs(t[~valid]-6.5)<=8192/(2*fs)))

    def test_overrun_logs_override_false_metadata_without_discarding_wav(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);fs=48000;t=np.arange(fs*2)/fs
            x=np.column_stack([.02*np.sin(2*np.pi*1000*t)+.03,np.zeros(len(t))])
            with wave.open(str(raw/'audio.wav'),'wb') as w:
                w.setnchannels(2);w.setsampwidth(4);w.setframerate(fs)
                w.writeframes((x*2147483648).astype('<i4').tobytes())
            (raw/'meta.json').write_text(json.dumps({'session_start_t_ns':0}))
            meta={'active_channel':0,'audio_start_t_ns':1000000000,'stop_requested_t_ns':3000000000,
                  'capture_errors_logged':False,'process_returncode':1,'controller_requested_stop':True}
            (raw/'audio_meta.json').write_text(json.dumps(meta))
            (raw/'audio_arecord.log').write_text('overrun!!! (at least 643.118 ms long)\nAborted by signal Interrupt...')
            q,rows,*_=f.audio_session(raw,'fixture','i2s',self.config['audio'])
            self.assertEqual(q['status'],'limited');self.assertEqual(q['seconds'],2)
            self.assertEqual(q['dead_channels'],[False,True])
            self.assertEqual(rows[-1]['raw_zcr'],0)
            self.assertGreater(rows[-1]['clean_zcr'],0)
            self.assertEqual(q['logged_overrun_minimum_ms'],[643.118])
            (raw/'audio_arecord.log').write_text('Aborted by signal Interrupt...')
            q,*_=f.audio_session(raw,'fixture','i2s',self.config['audio'])
            self.assertFalse(q['capture_errors'])


if __name__=='__main__':unittest.main()
