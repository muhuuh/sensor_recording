"""Robot feasibility methods, invoked by analyze.py with feasibility.json.

Raw data are immutable. Frames/elapsed windows are observations, not independent
experiments or precise burn labels. No model, source classifier, or Pi access.
"""
from __future__ import annotations

import csv
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import uuid
import wave
from datetime import datetime, timezone

import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter

from analyze import ROOT, STUDY, db, decode_pcm, digest, summarize, timing, verify_inputs

MIC_FILES = {'i2s': 'audio', 'rode': 'audio_usb'}
COLORS = {'B1':'#999999','B2':'#333333','C1':'#2678a8','C2':'#9167ab',
          'C3':'#b7a666','C4':'#c83737','C5':'#229467'}


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def csv_write(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def stats(x, t=None):
    x = np.asarray(x, float)
    good = np.isfinite(x)
    return summarize(x[good], np.asarray(t)[good] if t is not None else None)


def temporal_features(t, x, opening=(5,30), median_s=15, slope_s=30):
    """Use native timestamps; never replace peaks or interpolate across gaps."""
    t, x = np.asarray(t), np.asarray(x)
    use = (t >= opening[0]) & (t < opening[1]) & np.isfinite(x)
    reference = float(np.median(x[use])) if use.any() else float('nan')
    med, slope = np.full(len(x), np.nan), np.full(len(x), np.nan)
    for i, ti in enumerate(t):
        near = (t >= ti-median_s) & (t <= ti) & np.isfinite(x)
        if near.any():
            med[i] = np.median(x[near])
        near = (t >= ti-slope_s) & (t <= ti) & np.isfinite(x)
        if near.sum() >= 3 and np.ptp(t[near]) > 0:
            slope[i] = np.polyfit(t[near]-ti, x[near], 1)[0]*60
    return reference, med, slope


def causal_align(t, x, grid, max_age):
    """Last observed sample only; retain its age and missing/stale status."""
    idx = np.searchsorted(t, grid, side='right')-1
    present = idx >= 0
    safe = np.maximum(idx, 0)
    age = np.where(present, grid-t[safe], np.nan)
    usable = present & (age <= max_age) & np.isfinite(x[safe])
    return safe, age, usable


def pcen_spectrum(psd, cfg):
    """Frequency-bin PCEN at 1 Hz; explicit scale/state, distinct from dBFS."""
    s = np.sqrt(np.maximum(psd, 0))*cfg['magnitude_scale']
    T = cfg['time_constant_s']
    b = (np.sqrt(1+4*T*T)-1)/(2*T*T)
    smooth = np.empty_like(s)
    smooth[0] = s[0]
    for i in range(1,len(s)):
        smooth[i] = (1-b)*smooth[i-1]+b*s[i]
    return (s/(cfg['eps']+smooth)**cfg['gain']+cfg['bias'])**cfg['power']-cfg['bias']**cfg['power']


def spectral_features(psd, freq, cfg, previous=None):
    use = (freq >= cfg['feature_domain_hz'][0]) & (freq <= cfg['feature_domain_hz'][1])
    f, p = freq[use], np.maximum(psd[use], 1e-30)
    total = p.sum()
    norm = p/total
    centroid = float(f@norm)
    fields = {
        'centroid_hz': centroid,
        'rolloff85_hz': float(f[min(np.searchsorted(np.cumsum(norm), .85),len(f)-1)]),
        'bandwidth_hz':float(np.sqrt(((f-centroid)**2)@norm)),
        'flatness':float(np.exp(np.log(p).mean())/p.mean()),
        'entropy':float(-(norm*np.log(norm)).sum()/np.log(len(norm))),
        'positive_flux':float(np.maximum(0,norm-previous).sum()) if previous is not None else 0.,
    }
    df = freq[1]-freq[0]
    for lo,hi in cfg['bands_hz']:
        fields[f'band_{lo}_{hi}_dbfs'] = db(psd[(freq>=lo)&(freq<hi)].sum()*df,10)
    lo = psd[(freq>=100)&(freq<1000)].sum()
    hi = psd[(freq>=4000)&(freq<16000)].sum()
    fields['high_low_db'] = db(hi/max(lo,1e-30),10)
    return fields, norm


def audio_window_mask(rows, lo, hi):
    """Full windows only; retain loss flags but exclude startup/clipped frames."""
    return np.array([
        lo <= r['approximate_session_s'] and r['approximate_session_s']+r['window_s'] <= hi
        and not r['startup_flag'] and not r.get('near_full_scale_count', 0)
        for r in rows
    ], dtype=bool)


def audio_session(raw, label, mic, cfg):
    stem = MIC_FILES[mic]
    meta = json.loads((raw/(stem+'_meta.json')).read_text())
    start = json.loads((raw/'meta.json').read_text())['session_start_t_ns']
    offset = (meta['audio_start_t_ns']-start)/1e9
    log = (raw/(stem+'_arecord.log')).read_text()
    overruns = [float(x) for x in re.findall(r'overrun.*?at least ([\d.]+) ms',log)]
    errors = bool(overruns or meta.get('capture_errors_logged') or re.search(r'xrun|I/O error|read error|failed',log,re.I))
    rows, powers = [], []
    with wave.open(str(raw/(stem+'.wav')), 'rb') as w:
        fs,ch,width,expected = w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes()
        if fs != cfg['sample_rate_hz']:
            raise ValueError(f'{raw.name}/{mic}: unexpected sampling rate {fs}')
        active = int(meta['active_channel'])
        if not 0 <= active < ch:
            raise ValueError('Invalid active channel')
        sos = signal.butter(cfg['highpass_order'],cfg['highpass_hz'],btype='highpass',fs=fs,output='sos')
        zi, previous = None, None
        count=clips=zeros=0
        sums,squares = np.zeros(ch),np.zeros(ch)
        raw_peak=0.
        second=0
        while payload := w.readframes(fs):
            X = decode_pcm(payload,width,ch)
            x = X[:,active]
            sums += X.sum(axis=0)
            squares += (X*X).sum(axis=0)
            count += len(x)
            clips += int((abs(x)>=.999).sum())
            zeros += int((x==0).sum())
            raw_peak=max(raw_peak,float(abs(x).max()))
            if zi is None:
                zi = signal.sosfilt_zi(sos)*x[0]
            clean,zi = signal.sosfilt(sos,x,zi=zi)
            if len(x) < fs:
                break  # Quality totals include the tail; features use full one-second frames.
            freq,p = signal.welch(clean,fs=fs,window='hann',nperseg=cfg['welch_nperseg'],
                                  noverlap=cfg['welch_nperseg']-cfg['welch_hop'],detrend='constant')
            feats, previous = spectral_features(p,freq,cfg,previous)
            powers.append(p)
            energy = np.mean(clean[:len(clean)//480*480].reshape(-1,480)**2,axis=1)
            feats.update(raw_ac_rms_dbfs=db(np.std(x)),clean_rms_dbfs=db(np.sqrt(np.mean(clean**2))),
                         raw_peak_dbfs=db(abs(x).max()),raw_dc_mean=float(x.mean()),
                         raw_zcr=float(np.mean(x[:-1]*x[1:]<0)),
                         clean_zcr=float(np.mean(clean[:-1]*clean[1:]<0)),
                         energy_rise_p95=float(np.percentile(np.maximum(0,np.diff(energy)),95)),
                         crest_db=db(abs(clean).max()/max(np.sqrt(np.mean(clean**2)),1e-30)))
            rows.append(dict(session_id=raw.name,label=label,microphone=mic,audio_elapsed_s=second,
                             approximate_session_s=second+offset,window_s=1,
                             near_full_scale_count=int((abs(x)>=.999).sum()),
                             capture_loss_flag=int(errors),startup_flag=int(second<cfg['exclude_startup_s']),**feats))
            second += 1
    if count != expected or not rows:
        raise ValueError(f'{raw.name}/{mic}: truncated/empty WAV; actual {count}, expected {expected}')
    means=sums/count
    variances=np.maximum(0,squares/count-means**2)
    dominant=int(np.argmax(variances))
    if variances[active] <= 1e-12 or dominant != active:
        raise ValueError(f'{raw.name}/{mic}: active channel disagrees with measured signal')
    psd=np.asarray(powers)
    pcen=pcen_spectrum(psd,cfg['pcen'])
    for r,pc in zip(rows,pcen):
        r['pcen_mean']=float(pc.mean())
        r['pcen_p95']=float(np.percentile(pc,95))
    gain=re.search(r"name='Mic Capture Volume'.*?: values=(\d+)",meta.get('mixer_before',{}).get('output',''),re.S)
    stop=meta.get('stop_requested_t_ns',meta.get('finalized_t_ns'))
    quality=dict(status='limited' if errors or clips else 'usable_for_descriptive_screen',rate_hz=fs,channels=ch,
                 width_bytes=width,active_channel=active,channel_dc=means.tolist(),channel_variance=variances.tolist(),
                 dead_channels=(variances<=1e-12).tolist(),seconds=count/fs,full_feature_seconds=len(rows),
                 clipped_samples=clips,zero_fraction=zeros/count,peak_dbfs=db(raw_peak),
                 clipping_definition='Samples with absolute normalized PCM >=0.999; inspect flagged frames, not proof of an extended clipped passage',
                 host_launch_offset_s=offset,host_stop_minus_launch_s=(stop-meta['audio_start_t_ns'])/1e9 if stop else None,
                 capture_errors=errors,logged_overrun_minimum_ms=overruns,
                 loss_location='unknown' if errors else 'no logged overrun',
                 process_returncode=meta.get('process_returncode'),controlled_stop=meta.get('controller_requested_stop'),
                 gain_db=int(gain[1]) if gain else None,
                 timing='Host launch bounds only; sample position after any overrun cannot be mapped precisely to sensor time')
    return quality,rows,freq,psd,pcen


def valid_sensor(metric,x):
    good=np.isfinite(x)
    if metric=='rh_pct':good &= (x>=0)&(x<=100)
    elif metric=='temp_c':good &= (x>=-40)&(x<=85)
    elif metric=='pressure_hpa':good &= (x>=300)&(x<=1100)
    elif metric=='gas_res_ohm':good &= x>0
    elif metric.startswith('pm') or metric=='co2_ppm':good &= x>=0
    return good


def sensor_session(raw,label,cfg):
    start=json.loads((raw/'meta.json').read_text())['session_start_t_ns']
    output,quality,series=[],{},{}
    for sensor in ('bme680','scd4x','pms5003'):
        with (raw/(sensor+'.csv')).open(newline='') as f: native=list(csv.DictReader(f))
        ts=np.array([int(r['t_ns']) for r in native],dtype=np.int64)
        if len(ts)<2 or np.any(np.diff(ts)<=0):raise ValueError(f'{raw.name}/{sensor}: invalid timestamp order')
        t=(ts-start)/1e9
        q=dict(timing=timing(ts,start),exact_duplicate_rows=len(native)-len({tuple(r.items()) for r in native}),metrics={})
        for metric in native[0]:
            if metric=='t_ns':continue
            raw_x=np.array([float(r[metric]) for r in native])
            valid=valid_sensor(metric,raw_x)
            x=np.where(valid,raw_x,np.nan)
            reference,med,slope=temporal_features(t,x,cfg['opening_reference_s'],cfg['rolling_median_s'],cfg['slope_s'])
            delta=x-reference
            # Suspect jump is a flag only, never a replacement or a burning label.
            d=np.diff(x); finite_d=d[np.isfinite(d)]
            threshold=6*np.median(abs(finite_d-np.median(finite_d))) if len(finite_d) else np.inf
            jumps=np.r_[False,abs(d)>max(threshold,1e-12)]
            q['metrics'][metric]=dict(invalid_cells=int((~valid).sum()),flat_adjacent_fraction=float(np.mean(d==0)),
                                       jump_flags=int(jumps.sum()),opening_reference=reference if np.isfinite(reference) else None,
                                       full=stats(x,t),after30=stats(x[t>=30],t[t>=30]),
                                       opening_reference_is_verified_no_cooking=False)
            series[(sensor,metric)]=(t,raw_x,med,slope)
            grid=np.arange(0,int(np.floor(t[-1]))+1,dtype=float)
            idx,age,usable=causal_align(t,x,grid,cfg['max_age_s'][sensor])
            for j,g in enumerate(grid):
                i=idx[j];present=np.isfinite(age[j]);ok=usable[j]
                val=lambda a:float(a[i]) if ok and np.isfinite(a[i]) else ''
                output.append(dict(session_id=raw.name,label=label,sensor=sensor,metric=metric,session_elapsed_s=int(g),
                                   source_elapsed_s=float(t[i]) if present else '',source_age_s=float(age[j]) if present else '',
                                   missing_or_stale=int(not ok),startup_flag=int(g<cfg['warmup_flag_s']),
                                   raw_value=val(raw_x),trailing15s_median=val(med),slope30s_per_min=val(slope),
                                   delta_from_opening_5_30s=val(delta),
                                   log_gas_resistance=float(np.log(x[i])) if ok and metric=='gas_res_ohm' else '',
                                   jump_flag=int(jumps[i]) if present else ''))
        quality[sensor]=q
    return quality,output,series


def read_excerpt(raw, mic, session_lo, session_hi):
    stem=MIC_FILES[mic]
    meta=json.loads((raw/(stem+'_meta.json')).read_text())
    start=json.loads((raw/'meta.json').read_text())['session_start_t_ns']
    offset=(meta['audio_start_t_ns']-start)/1e9
    with wave.open(str(raw/(stem+'.wav')),'rb') as w:
        fs=w.getframerate()
        lo=max(0,int(round((session_lo-offset)*fs)))
        hi=min(w.getnframes(),int(round((session_hi-offset)*fs)))
        if hi<=lo:raise ValueError('Empty listening interval')
        w.setpos(lo)
        X=decode_pcm(w.readframes(hi-lo),w.getsampwidth(),w.getnchannels())
    return X[:,int(meta['active_channel'])],fs,offset


def spectral_suppress(x, fs, noise_psd, cfg):
    """Conservative Wiener-style soft attenuation; not a cooking source label."""
    n=cfg['welch_nperseg'];overlap=n-cfg['welch_hop']
    f,t,z=signal.stft(x,fs=fs,window='hann',nperseg=n,noverlap=overlap,
                      detrend=False,boundary='zeros',padded=True,scaling='psd')
    noise=np.asarray(noise_psd).copy()
    noise[1:-1] /= 2  # Welch one-sided density -> complex STFT density.
    power=abs(z)**2
    gain=np.sqrt(np.maximum(0,1-noise[:,None]/np.maximum(power,1e-30)))
    gain=np.maximum(cfg['suppression_amplitude_floor'],gain)
    gain=uniform_filter(gain,size=(3,5),mode='nearest')
    _,y=signal.istft(z*gain,fs=fs,window='hann',nperseg=n,noverlap=overlap,
                     input_onesided=True,boundary=True,scaling='psd')
    return y[:len(x)],dict(mean_mask_gain=float(gain.mean()),minimum_mask_gain=float(gain.min()))


def listening_trials(out,config,sessions,noise):
    details={}
    for mic in MIC_FILES:
        parts=[];index=[];cursor=0
        for label,lo,hi in config['audio']['listen_intervals']:
            raw=ROOT/'raw_logs/pi_sessions'/sessions[label]
            x,fs,offset=read_excerpt(raw,mic,lo,hi)
            x=x-x.mean()
            sos=signal.butter(config['audio']['highpass_order'],config['audio']['highpass_hz'],btype='highpass',fs=fs,output='sos')
            clean=signal.sosfilt(sos,x,zi=signal.sosfilt_zi(sos)*x[0])[0]
            suppressed,mask=spectral_suppress(clean,fs,noise[mic],config['audio'])
            attenuation=db(np.sqrt(np.mean(suppressed**2))/max(np.sqrt(np.mean(clean**2)),1e-30))
            for variant,clip in [('raw_dc_removed',x),('hp20_and_soft_suppression',suppressed)]:
                clip=clip.copy();fade=min(int(.02*fs),len(clip)//2)
                clip[:fade]*=np.linspace(0,1,fade);clip[-fade:]*=np.linspace(1,0,fade)
                parts += [clip,np.zeros(fs)]
                index.append(dict(label=label,session_id=sessions[label],variant=variant,
                                  approximate_source_session_s=[lo,hi],source_audio_s=[lo-offset,hi-offset],
                                  playback_s=[cursor,cursor+len(clip)/fs],suppression_rms_change_db=attenuation,
                                  **mask))
                cursor+=len(clip)/fs+1
        audio=np.concatenate(parts)
        scale=min(10**(config['audio']['listen_gain_limit_db']/20),.9/max(abs(audio).max(),1e-30))
        with wave.open(str(out/(mic+'_listening.wav')),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(fs)
            w.writeframes(np.round(audio*scale*32767).astype('<i2').tobytes())
        details[mic]=dict(playback_gain_db=db(scale),segments=index,
                          note='Same fixed gain across all segments/variants in this pack; 1s silence between clips. No per-clip normalization. Human listening pending.')
    return details


def microphone_alignment(sessions):
    results={}
    for label,sid in sessions.items():
        samples=[]
        for lo in [30,150,300]:
            raw=ROOT/'raw_logs/pi_sessions'/sid
            try:
                a,fs,_=read_excerpt(raw,'i2s',lo,lo+10)
                b,_,_=read_excerpt(raw,'rode',lo,lo+10)
            except ValueError:continue
            if min(len(a),len(b))<fs*5:continue
            a=signal.resample_poly(a-a.mean(),1,8);b=signal.resample_poly(b-b.mean(),1,8)
            n=min(len(a),len(b));a=a[:n];b=b[:n]
            corr=signal.correlate(a,b,mode='full',method='fft')
            lags=signal.correlation_lags(n,n)
            keep=abs(lags)<=300
            c=corr[keep]/max(np.sqrt((a@a)*(b@b)),1e-30);lag=lags[keep][np.argmax(abs(c))]
            f,coh=signal.coherence(a,b,fs=fs/8,nperseg=1024)
            samples.append(dict(approximate_session_s=[lo,lo+10],lag_ms=float(lag/(fs/8)*1000),
                                peak_abs_correlation=float(abs(c).max()),
                                median_coherence_100_2000hz=float(np.median(coh[(f>=100)&(f<=2000)]))))
        results[label]=dict(blocks=samples,
                            interpretation='Screen only: tonal aliases, device drift, cooking in both microphones and unknown loss preclude assuming an independent noise reference. No two-microphone cancellation applied.')
    return results


def optional_noise_trials(out, config, sessions, noise):
    """Default off: choose this experiment only after the raw-audio checkpoint."""
    if not config.get('optional_noise_trials', False):
        return None
    trials = listening_trials(out, config, sessions, noise)
    trials['alignment_screen'] = microphone_alignment(sessions)
    trials['claim_boundary'] = 'Attenuation and frequency contrast are not measured cooking-source SNR or proven perceptual improvement.'
    return trials


def make_plots(out,audio,sensor,windows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140})
    fig,axes=plt.subplots(3,2,figsize=(12,10),sharex=True,layout='constrained')
    for col,mic in enumerate(MIC_FILES):
        for row,(key,title) in enumerate([('clean_rms_dbfs','Level after20Hz high-pass [dBFS]'),('high_low_db','4-16kHz /100-1000Hz energy [dB]'),('centroid_hz','Power-weighted centroid [Hz]')]):
            ax=axes[row,col]
            for label,rec in audio.items():
                data=rec[mic]['rows'];t=np.array([r['approximate_session_s'] for r in data]);y=np.array([r[key] for r in data])
                take=np.array([not r['startup_flag'] for r in data])
                ax.plot(t[take],y[take],color=COLORS[label],lw=.8,alpha=.8,label=label)
            ax.axvspan(60,120,color=COLORS['C4'],alpha=.07)
            ax.set_title(mic.upper()+' · '+title);ax.grid(alpha=.18)
    axes[0,0].legend(ncol=4,fontsize=8)
    for ax in axes[-1]:ax.set_xlabel('Approximate seconds from session start')
    fig.suptitle('Robot audio across seven sessions\nB1/B2 background · C1/C2/C5 non-burning · C3 unknown · C4 burning case',fontsize=13)
    fig.supxlabel('Pink region: C4 recalled onset range only. C3/C4 have audio loss; no sample-accurate cross-stream alignment.',fontsize=9)
    fig.savefig(out/'audio_comparison.png');plt.close(fig)

    channels=[('pms5003','pm2_5_ugm3','PM2.5 [µg/m³]'),('bme680','gas_res_ohm','Gas resistance [Ω], log scale'),
              ('scd4x','co2_ppm','CO₂ [ppm]'),('bme680','temp_c','BME temperature [°C]'),
              ('bme680','rh_pct','BME relative humidity [%]'),('scd4x','rh_pct','SCD relative humidity [%]')]
    fig,axes=plt.subplots(3,2,figsize=(12,10),sharex=True,layout='constrained')
    for ax,(name,key,title) in zip(axes.flat,channels):
        for label,ss in sensor.items():
            t,x,med,_=ss[(name,key)]
            ax.plot(t,x,color=COLORS[label],alpha=.2,lw=.6)
            ax.plot(t,med,color=COLORS[label],lw=1,label=label)
        ax.set_title(title);ax.axvspan(60,120,color=COLORS['C4'],alpha=.07);ax.grid(alpha=.18)
        if key=='gas_res_ohm':ax.set_yscale('log')
    axes[0,0].legend(ncol=4,fontsize=8)
    for ax in axes[-1]:ax.set_xlabel('Seconds from original sensor timestamps / session start')
    fig.suptitle('Environmental sensor evolution\nThin: original values · Thick: trailing15s median; spikes preserved',fontsize=13)
    fig.supxlabel('Pink: C4 estimated burning onset only. Cooling, carry-over and sensor startup may change these signals.',fontsize=9)
    fig.savefig(out/'sensor_comparison.png');plt.close(fig)

    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    for col,mic in enumerate(MIC_FILES):
        for row,(lo,hi) in enumerate([(30,60),(120,180)]):
            ax=axes[row,col]
            for label,rec in audio.items():
                r=rec[mic]; t=np.array([v['approximate_session_s'] for v in r['rows']]);select=(t>=lo)&(t<hi)
                if select.sum()<10:continue
                ps=r['psd'][select].mean(axis=0);f=r['freq'];use=(f>=20)&(f<=24000)
                ax.semilogx(f[use],10*np.log10(np.maximum(ps[use],1e-30)),color=COLORS[label],lw=1,label=label)
            ax.set_title(f'{mic.upper()} · elapsed {lo}-{hi}s');ax.set_ylim(-135,-45);ax.set_xlim(20,24000)
            ax.set_xlabel('Frequency [Hz]');ax.set_ylabel('Mean PSD [dBFS/Hz]');ax.grid(alpha=.15)
    axes[0,0].legend(ncol=4,fontsize=8)
    fig.suptitle('Frequency shape at matched elapsed windows\nElapsed time is not an exact match of food stage or robot activity',fontsize=13)
    fig.savefig(out/'spectral_comparison.png');plt.close(fig)

    fig,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
    pcmax=max(np.percentile(audio[l]['rode']['pcen'],99) for l in ['C1','C4','C5'])
    for row,label in enumerate(['C1','C4','C5']):
        r=audio[label]['rode'];f=r['freq'];use=(f>=100)&(f<=20000)
        t=np.array([v['approximate_session_s'] for v in r['rows']]);take=(t>=5)&(t<240)
        for col,(data,lo,hi,cmap) in enumerate([(10*np.log10(np.maximum(r['psd'],1e-30)),-125,-55,'magma'),(r['pcen'],0,pcmax,'viridis')]):
            ax=axes[row,col]
            im=ax.pcolormesh(t[take],f[use],data[take][:,use].T,shading='nearest',vmin=lo,vmax=hi,cmap=cmap)
            ax.set_yscale('log');ax.set_ylim(100,20000);ax.set_xlim(5,240)
            ax.set_title(f'{label} RODE · '+('PSD [dBFS/Hz]' if col==0 else 'PCEN [dimensionless]'))
            if label=='C4':ax.axvline(60,color='white',ls='--',lw=1);ax.axvline(120,color='white',ls='--',lw=1)
            ax.set_xlabel('Approximate session seconds');ax.set_ylabel('Frequency [Hz]')
            fig.colorbar(im,ax=ax,shrink=.7)
    fig.suptitle('RODE time-frequency structure and adaptive feature normalization\nEach column has fixed scales; PCEN changes representation, not source identity',fontsize=13)
    fig.savefig(out/'time_frequency.png');plt.close(fig)


def run(config_path,run_id=None):
    config=json.loads(config_path.read_text())
    manifests=[verify_inputs(g) for g in config['input_groups']]
    ids=[sid for g in config['input_groups'] for sid in g['sessions']]
    if len(set(ids))!=len(ids) or len(config['session_labels'])!=len(ids):raise ValueError('Duplicate/mismatched input IDs')
    sessions=dict(zip(config['session_labels'],ids))
    annotations=ROOT/config['annotations']
    with annotations.open(newline='') as f:events=list(csv.DictReader(f))
    if any(r['session_id'] not in ids for r in events):raise ValueError('Annotation outside selected dataset')
    run_id=run_id or datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',run_id):raise ValueError('Invalid run ID')
    out=ROOT/'output/studies'/STUDY.name/run_id
    out.mkdir(parents=True,exist_ok=False)
    sources=[STUDY/'analyze.py',Path(__file__)]
    (out/'source').mkdir()
    for p in sources:shutil.copyfile(p,out/'source'/p.name)
    shutil.copyfile(annotations,out/'source'/'session_events.csv')
    provenance=dict(study_id=STUDY.name,run_id=run_id,status='running',created_utc=datetime.now(timezone.utc).isoformat(),
                    config=config,config_sha256=digest(config_path),annotations_sha256=digest(annotations),
                    input_manifests={p.relative_to(ROOT).as_posix():digest(p) for p in manifests},
                    sources={p.relative_to(ROOT).as_posix():digest(p) for p in sources},
                    python=platform.python_version(),packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','matplotlib']},
                    git_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                    raw_hashes_verified_before=True,analysis_mode='offline descriptive; no trained model; no precise onset/lead-time claim')
    dump(out/'run.json',provenance)
    cache=tempfile.TemporaryDirectory(prefix='sensor-feasibility-plot-');os.environ['MPLCONFIGDIR']=cache.name
    try:
        audio,environment,quality={},{},{}
        audio_rows,sensor_rows=[],[]
        for label,sid in sessions.items():
            print(f'Processing {label} {sid}',flush=True)
            raw=ROOT/'raw_logs/pi_sessions'/sid
            envq,srows,env=sensor_session(raw,label,config['sensors'])
            environment[label]=env;sensor_rows+=srows
            quality[label]=dict(session_id=sid,sensors=envq,audio={});audio[label]={}
            for mic in MIC_FILES:
                q,rows,f,p,pc=audio_session(raw,label,mic,config['audio'])
                quality[label]['audio'][mic]=q
                audio[label][mic]=dict(rows=rows,freq=f,psd=p,pcen=pc)
                audio_rows+=rows
        noise={}
        for mic in MIC_FILES:
            noise[mic]=np.mean([audio[b][mic]['psd'][-30:].mean(axis=0) for b in ['B1','B2']],axis=0)
        summaries=dict(sessions={},limitations=config['window_interpretation'],labels=events)
        for label,sid in sessions.items():
            summaries['sessions'][label]=dict(session_id=sid,audio={},sensors={})
            for mic,r in audio[label].items():
                for row,p in zip(r['rows'],r['psd']):
                    df=r['freq'][1]-r['freq'][0]
                    row['power_excess_over_background_db']=db(p.sum()/max(noise[mic].sum(),1e-30),10)
                    row['positive_psd_excess_fraction']=float(np.maximum(0,p-noise[mic]).sum()/max(p.sum(),1e-30))
                domain=['raw_ac_rms_dbfs','clean_rms_dbfs','high_low_db','centroid_hz','rolloff85_hz','flatness','positive_flux','pcen_mean','pcen_p95','power_excess_over_background_db']
                t=np.array([v['approximate_session_s'] for v in r['rows']])
                result={}
                for lo,hi in config['comparison_windows_s']:
                    take=audio_window_mask(r['rows'],lo,hi)
                    result[f'{lo}-{hi}s']={k:stats(np.array([v[k] for v in r['rows']])[take]) for k in domain}
                summaries['sessions'][label]['audio'][mic]=result
            for (sensor,metric),(t,x,med,slope) in environment[label].items():
                result={}
                for lo,hi in config['comparison_windows_s']:
                    take=(t>=lo)&(t<hi)&valid_sensor(metric,x)
                    result[f'{lo}-{hi}s']=stats(x[take],t[take])
                summaries['sessions'][label]['sensors'][sensor+'.'+metric]=result
        csv_write(out/'audio_features.csv',audio_rows)
        csv_write(out/'sensor_features.csv',sensor_rows)
        np.savez_compressed(out/'spectra.npz',frequency_hz=audio['B1']['rode']['freq'],
                            **{f'{label}_{mic}_{key}':r[key] for label,rec in audio.items() for mic,r in rec.items() for key in ['psd','pcen']})
        dump(out/'quality.json',quality);dump(out/'summary.json',summaries)
        trials=optional_noise_trials(out,config,sessions,noise)
        if trials is not None:
            dump(out/'noise_trial.json',trials)
        make_plots(out,audio,environment,config['comparison_windows_s'])
        for g in config['input_groups']:verify_inputs(g)
        provenance.update(status='complete',raw_hashes_verified_after=True,noise_trials_generated=trials is not None,
                          artifacts=[p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()])
        dump(out/'run.json',provenance)
        print(json.dumps({'status':'complete','output':str(out),'audio_rows':len(audio_rows),'sensor_rows':len(sensor_rows)}),flush=True)
    except Exception as e:
        provenance.update(status='failed',error=repr(e));dump(out/'run.json',provenance)
        raise
    finally:cache.cleanup()
    return out
