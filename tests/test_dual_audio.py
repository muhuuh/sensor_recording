import json
import logging
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest import mock
import wave
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/ops'))
import check_rig_capture as checker
import prepare_pi_recording as prep
from rasp_pi import record_session_pi as recorder


class AudioIdentityTests(unittest.TestCase):
    def card(self, root, number, name, usb=None, status='closed'):
        card = root / ('card' + str(number))
        (card / 'pcm0c/sub0').mkdir(parents=True)
        (card / 'id').write_text(name)
        (card / 'pcm0c/sub0/status').write_text(status)
        if usb:
            (card / 'usbid').write_text(usb)
            (card / 'stream0').write_text('RODE VideoMic GO II Capture')

    def test_card_numbers_can_change_without_switching_mics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.card(root, 7, 'sndrpigooglevoi')
            self.card(root, 2, 'II', '19f7:001c')
            devices = recorder.resolve_audio_devices(root)
            self.assertEqual(devices['audio']['device'], 'hw:CARD=sndrpigooglevoi,DEV=0')
            self.assertEqual(devices['audio_usb']['device'], 'hw:CARD=II,DEV=0')

    def test_missing_or_ambiguous_rode_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); self.card(root, 0, 'sndrpigooglevoi')
            with self.assertRaisesRegex(RuntimeError, 'missing'):
                recorder.resolve_audio_devices(root)
            self.card(root, 2, 'II', '19f7:001c')
            self.card(root, 3, 'II_1', '19f7:001c')
            with self.assertRaisesRegex(RuntimeError, 'Multiple'):
                recorder.resolve_audio_devices(root)

    def test_late_audio_process_failure_cannot_be_reported_running(self):
        group = recorder.AudioRecordings(Path('.'), logging.getLogger('test'))
        group.streams['audio_usb'] = {'proc':mock.Mock(poll=mock.Mock(return_value=1))}
        with self.assertRaisesRegex(RuntimeError, 'audio_usb capture exited'):
            group.check_running()

    def test_owned_running_process_is_cleanly_stopped_and_metadata_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); group = recorder.AudioRecordings(root, logging.getLogger('test'))
            log = (root / 'audio_usb_arecord.log').open('w')
            proc = mock.Mock(); proc.poll.side_effect = [None, 1]
            group.streams['audio_usb'] = dict(proc=proc, meta={}, handle=log, finalized=False)
            self.assertEqual(group.close(), [])
            proc.send_signal.assert_called_once_with(signal.SIGINT)
            meta = json.loads((root / 'audio_usb_meta.json').read_text())
            self.assertTrue(meta['controller_requested_stop'])
            self.assertFalse(meta['capture_errors_logged'])
            self.assertEqual(group.close(), [])

    def test_second_launch_failure_closes_first_owned_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            group = recorder.AudioRecordings(Path(tmp), logging.getLogger('test'))
            proc = mock.Mock(); proc.poll.side_effect = [None, 1]
            with mock.patch.object(recorder, 'start_audio_arecord', side_effect=[proc, OSError('device gone')]):
                group.start('audio', 30, 'i2s', 48000, 'S32_LE', 2)
                with self.assertRaises(OSError):
                    group.start('second', 30, 'usb', 48000, 'S24_3LE', 1)
            proc.send_signal.assert_called_once_with(signal.SIGINT)
            self.assertTrue(all(v['finalized'] for v in group.streams.values()))


class UsbValidationTests(unittest.TestCase):
    def write_capture(self, root, samples):
        samples = np.asarray(samples, dtype=np.int32)
        b = np.column_stack((samples & 255, (samples >> 8) & 255, (samples >> 16) & 255)).astype(np.uint8)
        with wave.open(str(root / 'audio_usb.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(3); w.setframerate(48000); w.writeframes(b.tobytes())
        meta = dict(identity={'usb_id':'19f7:001c'}, sample_format='S24_3LE', sample_rate_hz=48000,
                    channels=1, finalized_t_ns=2, capture_errors_logged=False, process_returncode=0,
                    controller_requested_stop=False, device='hw:CARD=II,DEV=0', audio_start_t_ns=1,
                    synchronization='Independent device clock')
        (root / 'audio_usb_meta.json').write_text(json.dumps(meta))
        (root / 'audio_usb_arecord.log').write_text('Recording WAVE')

    def test_signed_pcm24_extremes(self):
        payload = bytes.fromhex('000080 ffffff 000000 010000 ffff7f')
        np.testing.assert_allclose(checker.decode_pcm24(payload), [-1, -1/8388608, 0, 1/8388608, 8388607/8388608])

    def test_good_signal_and_single_clipped_sample_are_distinguished(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            samples = np.tile([100000, -100000], 24000)
            self.write_capture(root, samples)
            self.assertEqual(checker.validate_usb_audio(root, 1)['status'], 'pass')
            samples[100] = 8388607
            self.write_capture(root, samples)
            result = checker.validate_usb_audio(root, 1)
            self.assertEqual(result['status'], 'needs_review')
            self.assertEqual(result['clipped_samples'], 1)

    def test_zero_gap_across_read_boundaries_and_overrun_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            samples = np.tile([100000, -100000], 48000)
            samples[47700:48300] = 0
            self.write_capture(root, samples)
            with self.assertRaisesRegex(AssertionError, 'zero-filled gap'):
                checker.validate_usb_audio(root, 2)
            self.write_capture(root, np.tile([100000, -100000], 24000))
            (root / 'audio_usb_arecord.log').write_text('overrun!!!')
            with self.assertRaisesRegex(AssertionError, 'capture errors'):
                checker.validate_usb_audio(root, 1)

    def test_missing_usb_file_cannot_pass_preparation(self):
        value = {'run_id':'run', 'validator_exit':0, 'report':{'status':'pass','streams':{
            k:{'status':'pass'} for k in ('bme680.csv','scd4x.csv','pms5003.csv','thermal','camera','audio')}}}
        with self.assertRaisesRegex(RuntimeError, 'seven'):
            prep.validate_result(value, 'run')

    def test_truncated_or_missing_usb_wav_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_capture(root, np.tile([100000, -100000], 24000))
            wav = root / 'audio_usb.wav'
            wav.write_bytes(wav.read_bytes()[:-300])
            with self.assertRaisesRegex(AssertionError, 'Truncated'):
                checker.validate_usb_audio(root, 1)
            wav.unlink()
            with self.assertRaises(FileNotFoundError):
                checker.validate_usb_audio(root, 1)


if __name__ == '__main__':
    unittest.main()
