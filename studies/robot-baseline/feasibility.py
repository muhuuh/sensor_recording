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


def interval_bounds(start, end, duration, cfg, shift=0):
    """Analysis candidates are separate from observed events and full context."""
    anchors = {'start': start+shift, 'end': end+shift}
    spans = {name: (anchors[event]+lo, anchors[event]+hi, 'summary_candidate')
             for name, (event, lo, hi) in cfg['windows'].items()}
    pad = cfg['transition_context_s']
    spans.update(pre_context=(0, start+shift, 'context_only'),
                 start_transition=(start+shift-pad, start+shift+pad, 'context_only'),
                 end_transition=(end+shift-pad, end+shift+pad, 'context_only'),
                 post_context=(end+shift, duration, 'context_only'))
    return {name: (max(0., lo), min(duration, hi), role)
            for name, (lo, hi, role) in spans.items() if min(duration, hi)>max(0., lo)}


def cached_interval_mask(rows, lo, hi, rode_to_mic=0):
    """Whole frames only. Legacy cache lacks clip counts, so also inspect peak."""
    return np.array([lo <= r['audio_elapsed_s']+rode_to_mic
                     and r['audio_elapsed_s']+rode_to_mic+r['window_s'] <= hi
                     and not r['startup_flag']
                     and not r.get('near_full_scale_count', 0)
                     and r['raw_peak_dbfs'] < db(.999) for r in rows], dtype=bool)


def interval_metrics(rows, psd, freq, mask):
    if not mask.any():
        return {'n_seconds': 0}
    selected = [r for r, keep in zip(rows, mask) if keep]
    metrics = {}
    for key in ('clean_rms_dbfs', 'high_low_db', 'band_100_300_dbfs',
                'band_300_1000_dbfs', 'band_1000_4000_dbfs',
                'band_4000_8000_dbfs', 'band_8000_16000_dbfs'):
        x = np.array([r[key] for r in selected])
        metrics[key] = dict(zip(('p10','median','p90'), map(float,np.percentile(x,[10,50,90]))))
    mean = psd[mask].mean(axis=0)
    peaks, _ = signal.find_peaks(mean)
    peaks = peaks[(freq[peaks]>=4000)&(freq[peaks]<20000)]
    peaks = sorted(peaks, key=lambda i: mean[i], reverse=True)[:3]
    return {'n_seconds': len(selected), 'metrics': metrics,
            'strongest_high_frequency_local_peaks_hz': [float(freq[i]) for i in peaks],
            'peak_interpretation': 'Peaks in mean cached PSD at 23.4375Hz bin spacing; not verified induction frequencies'}


def review_intervals(config_path, run_id=None):
    """RF-B4.2/B4.3 and RF-B6.1: reuse cache; no filtering/audio derivatives."""
    config = json.loads(config_path.read_text(encoding='utf-8'))
    cfg = config['interval_review']
    base = ROOT/'output/studies'/STUDY.name
    parent = (base/cfg['parent_run']).resolve()
    if parent.parent != base.resolve():
        raise ValueError('Parent run must be in this study')
    inherited = json.loads((parent/'run.json').read_text())
    if inherited['status'] != 'complete':
        raise ValueError('Incomplete parent')
    for name, expected in inherited['sources'].items():
        if digest(parent/'source'/Path(name).name) != expected:
            raise ValueError('Parent source snapshot mismatch')
    if digest(parent/'source/session_events.csv') != inherited['annotations_sha256']:
        raise ValueError('Parent annotations changed')
    files = [parent/n for n in ('run.json','audio_features.csv','spectra.npz','quality.json')]
    annotations = ROOT/config['annotations']
    input_hashes = {p.relative_to(ROOT).as_posix():digest(p) for p in files+[annotations]}
    quality = json.loads((parent/'quality.json').read_text())
    with annotations.open(newline='',encoding='utf-8') as handle:
        events = [r for r in csv.DictReader(handle) if r['event']=='cooking_on_induction_reported']
    with (parent/'audio_features.csv').open(newline='') as handle:
        records = [{k: v if k in ('label','session_id','microphone') else float(v)
                    for k,v in r.items()} for r in csv.DictReader(handle)]
    groups = {(label,mic):[r for r in records if r['label']==label and r['microphone']==mic]
              for label in cfg['labels'] for mic in MIC_FILES}
    cache = np.load(parent/'spectra.npz',allow_pickle=False)
    freq = cache['frequency_hz']
    for (label,mic), rows in groups.items():
        if [r['audio_elapsed_s'] for r in rows] != list(range(len(rows))):
            raise ValueError('Missing, duplicate or unordered cached audio frames')
        p = cache[f'{label}_{mic}_psd']
        if p.shape != (len(rows),len(freq)) or not np.isfinite(p).all() or (p<0).any():
            raise ValueError('Invalid PSD cache')
        # Verify feature/cache relationship; current source is not a replay of parent code.
        ratio = 10*np.log10(p[:,(freq>=4000)&(freq<16000)].sum(axis=1)/p[:,(freq>=100)&(freq<1000)].sum(axis=1))
        np.testing.assert_allclose(ratio,[r['high_low_db'] for r in rows],atol=1e-8)
    run_id = run_id or datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',run_id):
        raise ValueError('Invalid run ID')
    out = base/run_id
    out.mkdir(exist_ok=False)
    (out/'source').mkdir()
    sources = [STUDY/'analyze.py',Path(__file__)]
    for path in sources+[annotations]:
        shutil.copyfile(path,out/'source'/path.name)
    provenance = dict(study_id=STUDY.name,run_id=run_id,status='running',
        created_utc=datetime.now(timezone.utc).isoformat(),tasks=['RF-B4.2','RF-B4.3','RF-B6.1'],
        parent_run=cfg['parent_run'],config=config,config_sha256=digest(config_path),
        annotations_sha256=digest(annotations),input_hashes=input_hashes,
        sources={p.relative_to(ROOT).as_posix():digest(p) for p in sources},
        git_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        python=platform.python_version(),packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','matplotlib']},
        scope='Cached audio interval review; raw files not decoded or changed; no denoising or sensor analysis',
        inherited_raw_verification='Parent records verified raw hashes; raw files not rehashed in this cache-only review',
        cache_validation='Current consumed hashes recorded; contiguous frames, PSD shape and high/low ratio checked; original cache has no historical artifact hashes')
    dump(out/'run.json',provenance)
    temp = tempfile.TemporaryDirectory(prefix='sensor-interval-plots-')
    os.environ['MPLCONFIGDIR']=temp.name
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(len(cfg['labels']),2,figsize=(15,12),sharey=True,layout='constrained')
        sfig, saxes = plt.subplots(len(cfg['labels']),2,figsize=(15,12),sharex=True,sharey='col',layout='constrained')
        intervals, comparison = [], {}
        for rownum,label in enumerate(cfg['labels']):
            sid=quality[label]['session_id']
            matches=[e for e in events if e['session_id']==sid]
            if len(matches)!=1 or 'audio_usb.wav' not in matches[0]['time_basis']:
                raise ValueError('Expected one RODE-file heating anchor')
            start,end=map(float,(matches[0]['start_s'],matches[0]['end_s']))
            duration=quality[label]['audio']['rode']['seconds']
            if not 0 <= start < end <= duration:
                raise ValueError('Invalid human bounds')
            comparison[label] = dict(session_id=sid,rode_heating_bounds_s=[start,end],audio={})
            for col,mic in enumerate(('rode','i2s')):
                q=quality[label]['audio'][mic];rows=groups[label,mic];psd=cache[f'{label}_{mic}_psd']
                offset=q['host_launch_offset_s']-quality[label]['audio']['rode']['host_launch_offset_s']
                result={'quality':q,'mic_file_time_to_rode_axis_add_s':offset,
                        'mapping':'RODE file axis is direct; I2S launch-offset proxy only, not synchronized samples', 'scenarios':{}}
                for shift in cfg['anchor_shifts_s']:
                    result['scenarios'][str(shift)]={}
                    for name,(lo,hi,role) in interval_bounds(start,end,duration,cfg,shift).items():
                        mask=cached_interval_mask(rows,lo,hi,offset)
                        if shift==0:
                            intervals.append(dict(label=label,session_id=sid,microphone=mic,
                                file='raw_logs/pi_sessions/'+sid+'/'+MIC_FILES[mic]+'.wav',interval=name,role=role,
                                rode_axis_start_s=lo,rode_axis_end_s=hi,mic_file_start_s=max(0,lo-offset),
                                mic_file_end_s=min(q['seconds'],hi-offset),included_full_seconds=int(mask.sum()),
                                capture_loss_flag=int(q['capture_errors']),anchor_precision='human estimate; unspecified',
                                source_status='candidate, not independently certified free of speech/handling'))
                        if role=='context_only':continue
                        stats=interval_metrics(rows,psd,freq,mask)
                        stats['sufficient_length']=stats['n_seconds']>=cfg['minimum_summary_s']
                        result['scenarios'][str(shift)][name]=stats
                        if shift==0 and stats['sufficient_length']:
                            saxes[rownum,col].plot(freq,10*np.log10(np.maximum(psd[mask].mean(axis=0),1e-30)),label=name.replace('_',' '),lw=1)
                comparison[label]['audio'][mic]=result
                t=np.array([r['audio_elapsed_s'] for r in rows])+offset-start
                use=(freq>=100)&(freq<=20000)
                mesh=axes[rownum,col].pcolormesh(t+.5,freq[use],10*np.log10(np.maximum(psd[:,use].T,1e-30)),
                                               shading='auto',vmin=-115,vmax=-45,cmap='magma',rasterized=True)
                axes[rownum,col].set_yscale('log');axes[rownum,col].set_ylim(100,20000)
                axes[rownum,col].set_title(f'{label} / {mic.upper()}'+(' / capture gaps' if q['capture_errors'] else ''))
                for anchor in (0,end-start):
                    axes[rownum,col].axvspan(anchor-30,anchor+30,color='cyan',alpha=.12)
                    axes[rownum,col].axvline(anchor,color='cyan',lw=1)
                axes[rownum,col].set_xlabel('Seconds relative to human heating start (RODE axis)')
                axes[rownum,col].set_ylabel('Frequency, Hz')
                saxes[rownum,col].set_xscale('log');saxes[rownum,col].set_xlim(100,20000)
                saxes[rownum,col].set_title(f'{label} / {mic.upper()}')
                saxes[rownum,col].set_xlabel('Frequency, Hz');saxes[rownum,col].set_ylabel('Mean PSD, dBFS/Hz')
                saxes[rownum,col].grid(alpha=.15)
        fig.suptitle('Full pre/heating/post audio context — existing 1s Welch spectra\nCyan: human start/removal and ±30s review context; no hard cropping or source separation')
        fig.colorbar(mesh,ax=axes,label='PSD dBFS/Hz; fixed scale across microphones/sessions',shrink=.7)
        fig.savefig(out/'context.png',dpi=150);plt.close(fig)
        saxes[0,0].legend(fontsize=8,loc='lower left')
        sfig.suptitle('Fixed candidate intervals — background, heating and post context\nSame-session mean PSD; absolute microphone sensitivities are not calibrated')
        sfig.savefig(out/'spectra.png',dpi=150);plt.close(sfig)
        csv_write(out/'intervals.csv',intervals)
        dump(out/'comparison.json',dict(method=cfg,sessions=comparison,
            exclusions='Startup and near-full-scale frames excluded using cached peak; no source-based masking. B1/B2 remain separate historical context; C2 cannot be event-aligned.',
            uncertainty='1s observations are correlated, not independent samples. Shift scenarios are sensitivity only; they do not bound unknown capture loss. No food-only or burn-specific attribution.'))
        for path,expected in input_hashes.items():
            if digest(ROOT/path)!=expected:raise ValueError('Input changed during review')
        provenance.update(status='complete',inputs_unchanged_after=True,
            artifacts=sorted(p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()))
        dump(out/'run.json',provenance)
        print(json.dumps({'status':'complete','output':str(out),'interval_rows':len(intervals)}),flush=True)
    except Exception as exc:
        provenance.update(status='failed',error=repr(exc));dump(out/'run.json',provenance)
        raise
    finally:
        cache.close();temp.cleanup()
    return out


def source_band_features(psd, freq, cfg):
    """Predeclared physical band power and local tonal contrast; no classifier."""
    def select(bounds):
        lo,hi=bounds
        return (freq>=lo)&(freq<hi)
    df=freq[1]-freq[0]
    bands={name:select(cfg[name+'_band_hz']) for name in ('tone','rumble','broad','low')}
    side=np.logical_or.reduce([select(b) for b in cfg['sidebands_hz']])
    if not all(mask.any() for mask in [*bands.values(),side]):
        raise ValueError('Frequency grid does not cover configured bands')
    result={name+'_dbfs':10*np.log10(np.maximum(psd[mask].sum(axis=0)*df,1e-30))
            for name,mask in bands.items()}
    result['tone_local_contrast_db']=10*np.log10(np.maximum(psd[bands['tone']].mean(axis=0),1e-30)/
                                                np.maximum(psd[side].mean(axis=0),1e-30))
    result['broad_low_db']=result['broad_dbfs']-result['low_dbfs']
    return result


def source_window(raw, mic, lo, hi, proxy_offset, quality, config):
    """Read original samples with filter preroll; frame times stay on RODE axis."""
    cfg=config['source_review'];stem=MIC_FILES[mic]
    with wave.open(str(raw/(stem+'.wav')),'rb') as handle:
        fs=handle.getframerate();duration=handle.getnframes()/fs
        first=max(0.,lo-proxy_offset);last=min(duration,hi-proxy_offset)
        read_first=max(0,int((first-cfg['filter_preroll_s'])*fs))
        read_last=min(handle.getnframes(),int(last*fs))
        handle.setpos(read_first)
        x=decode_pcm(handle.readframes(read_last-read_first),handle.getsampwidth(),handle.getnchannels())[:,quality['active_channel']]
    if fs!=config['audio']['sample_rate_hz']:raise ValueError('Unexpected sample rate')
    sos=signal.butter(config['audio']['highpass_order'],config['audio']['highpass_hz'],fs=fs,btype='highpass',output='sos')
    clean,_=signal.sosfilt(sos,x,zi=signal.sosfilt_zi(sos)*x[0])
    n=cfg['nperseg'];hop=cfg['hop']
    freq,t,psd=signal.spectrogram(clean,fs,window='hann',nperseg=n,noverlap=n-hop,
                                detrend='constant',scaling='density',mode='psd')
    left=np.arange(len(t))*hop;right=left+n
    clips=np.r_[0,np.cumsum(abs(x)>=.999)]
    absolute=t+read_first/fs+proxy_offset
    full=(absolute-n/(2*fs)>=lo-1e-9)&(absolute+n/(2*fs)<=hi+1e-9)
    valid=full & (clips[right]-clips[left]==0) & (absolute-proxy_offset-n/(2*fs)>=config['audio']['exclude_startup_s'])
    if not valid.any():raise ValueError('No valid full source-review frames')
    return freq,absolute[full],psd[:,full],valid[full]


def review_sources(config_path,run_id=None):
    """RF-B6.3: finer source characterization from fixed F7 windows only."""
    config=json.loads(config_path.read_text(encoding='utf-8'));cfg=config['source_review']
    base=ROOT/'output/studies'/STUDY.name;parent=(base/cfg['parent_interval_run']).resolve()
    if parent.parent!=base.resolve():raise ValueError('Parent outside study')
    parent_meta=json.loads((parent/'run.json').read_text())
    if parent_meta['status']!='complete':raise ValueError('Incomplete interval parent')
    # Conditions are updated for interpretation; F7 windows and its annotations remain immutable.
    with (parent/'intervals.csv').open(newline='',encoding='utf-8') as handle:
        windows=[r for r in csv.DictReader(handle) if r['role']=='summary_candidate' or r['interval'] in ('start_transition','end_transition')]
    parent_comparison=json.loads((parent/'comparison.json').read_text())['sessions']
    manifests=[verify_inputs(g) for g in config['input_groups'] if set(g['sessions']) & {r['session_id'] for r in windows}]
    annotations=ROOT/config['annotations'];catalog=ROOT/'docs/sessions.csv'
    inputs=[parent/n for n in ('run.json','intervals.csv','comparison.json')]+manifests+[annotations,catalog]
    raw_paths=sorted({ROOT/r['file'] for r in windows})
    for p in raw_paths:
        if not p.resolve().is_relative_to(ROOT/'raw_logs/pi_sessions'):raise ValueError('Invalid raw path')
    input_hashes={p.relative_to(ROOT).as_posix():digest(p) for p in inputs+raw_paths}
    run_id=run_id or datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8]
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',run_id):raise ValueError('Invalid run ID')
    out=base/run_id;out.mkdir(exist_ok=False);(out/'source').mkdir()
    sources=[STUDY/'analyze.py',Path(__file__)]
    for p in sources+[annotations,catalog]:shutil.copyfile(p,out/'source'/p.name)
    provenance=dict(study_id=STUDY.name,run_id=run_id,status='running',created_utc=datetime.now(timezone.utc).isoformat(),
        tasks=['RF-B6.3'],supports=['RF-B4.4','RF-B6.2','RF-D2.1','RF-D2.2'],parent_run=cfg['parent_interval_run'],
        config=config,config_sha256=digest(config_path),input_hashes=input_hashes,
        sources={p.relative_to(ROOT).as_posix():digest(p) for p in sources},
        python=platform.python_version(),packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','matplotlib']},
        git_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        raw_hashes_verified_before=True,scope='Original-audio selected windows; descriptive source candidates; no noise-removal trial',
        timing='RODE file time; I2S launch proxy only. Fine numerical resolution is not event certainty or loss correction.')
    dump(out/'run.json',provenance)
    temp=tempfile.TemporaryDirectory(prefix='sensor-source-plots-');os.environ['MPLCONFIGDIR']=temp.name
    try:
        rows=[];result={};plot_data={}
        for r in windows:
            label,mic,name=r['label'],r['microphone'],r['interval'];old=parent_comparison[label]['audio'][mic];q=old['quality']
            lo,hi=float(r['rode_axis_start_s']),float(r['rode_axis_end_s']);offset=old['mic_file_time_to_rode_axis_add_s']
            print(f'{label}/{mic}/{name}',flush=True)
            freq,t,p,valid=source_window(ROOT/'raw_logs/pi_sessions'/r['session_id'],mic,lo,hi,offset,q,config)
            features=source_band_features(p,freq,cfg)
            domain=(freq>=10600)&(freq<=11400);low=(freq>=180)&(freq<280);tone=(freq>=cfg['tone_band_hz'][0])&(freq<cfg['tone_band_hz'][1])
            mean=p[:,valid].mean(axis=1)
            summary=dict(source=r,valid_frames=int(valid.sum()),excluded_frames=int((~valid).sum()),
                metrics={k:dict(zip(('p10','median','p90'),map(float,np.percentile(x[valid],[10,50,90])))) for k,x in features.items()},
                rumble_peak_hz=float(freq[low][np.argmax(mean[low])]),tone_band_peak_hz=float(freq[tone][np.argmax(mean[tone])]),
                detail_frequency_hz=freq[domain].tolist(),detail_mean_psd=mean[domain].tolist(),
                limitations='Peak location alone is not tone presence; local contrast is relative PSD density, not food SNR. Overlapping frames are not independent trials.')
            result.setdefault(label,{}).setdefault(mic,{})[name]=summary
            for i,stamp in enumerate(t):
                rows.append(dict(label=label,session_id=r['session_id'],microphone=mic,interval=name,
                    rode_axis_center_s=float(stamp),mic_file_center_s=float(stamp-offset),valid=int(valid[i]),
                    capture_loss_flag=int(q['capture_errors']),**{k:float(v[i]) for k,v in features.items()}))
            plot_data[label,mic,name]=(t,features,valid)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from scipy.ndimage import median_filter
        labels=config['interval_review']['labels'];mics=('rode','i2s')
        fig,axes=plt.subplots(4,2,figsize=(15,12),layout='constrained',sharex=True,sharey=True)
        tf,taxes=plt.subplots(4,2,figsize=(15,12),layout='constrained',sharey=True)
        styles={'tone_local_contrast_db':('#8255aa','Narrow tone / neighboring spectrum'),
                'broad_dbfs':('#cf592f','4-16kHz change from near background'),
                'rumble_dbfs':('#207990','180-280Hz change from near background')}
        for i,label in enumerate(labels):
            start,end=parent_comparison[label]['rode_heating_bounds_s']
            for j,mic in enumerate(mics):
                for name in ('background_near','heating_early','heating_middle','heating_late','post'):
                    v=result[label][mic][name]
                    axes[i,j].plot(v['detail_frequency_hz'],10*np.log10(np.maximum(v['detail_mean_psd'],1e-30)),label=name.replace('_',' '))
                axes[i,j].set_title(f'{label} / {mic.upper()}');axes[i,j].set_xlabel('Frequency, Hz');axes[i,j].set_ylabel('Mean PSD, dBFS/Hz');axes[i,j].grid(alpha=.2)
                baseline=result[label][mic]['background_near']['metrics']
                for name in result[label][mic]:
                    if name=='background_earlier':continue
                    t,features,valid=plot_data[label,mic,name]
                    for metric,(color,title) in styles.items():
                        values=median_filter(features[metric],size=cfg['display_median_frames'],mode='nearest')
                        if metric!='tone_local_contrast_db':values=values-baseline[metric]['median']
                        values=np.where(valid,values,np.nan)
                        taxes[i,j].plot(t-start,values,color=color,lw=.8,label=title if name=='background_near' else None)
                for at in (0,end-start):taxes[i,j].axvline(at,color='#555',ls='--',lw=.8)
                taxes[i,j].axhline(0,color='#aaa',lw=.7);taxes[i,j].set_title(f'{label} / {mic.upper()}');taxes[i,j].set_xlabel('Seconds from human heating start; gaps are unsampled windows');taxes[i,j].set_ylabel('dB (definitions in legend)');taxes[i,j].grid(alpha=.15)
        axes[0,0].legend(fontsize=8);taxes[0,0].legend(fontsize=7,loc='upper left')
        fig.suptitle('Predeclared near-11kHz candidate: finer spectra before, during and after heating\n5.859Hz bins; same scales; a local peak does not identify its physical source')
        tf.suptitle('Selected source-review windows with onset/removal context\nDisplay median ~1s; numerical curves retained; C3/C4 gaps prevent precise stream synchronization')
        fig.savefig(out/'tone_spectra.png',dpi=150);tf.savefig(out/'source_trajectories.png',dpi=150);plt.close(fig);plt.close(tf)
        csv_write(out/'source_features.csv',rows)
        dump(out/'summary.json',dict(method=cfg,sessions=result,frame_seconds=cfg['nperseg']/48000,hop_seconds=cfg['hop']/48000,
            interpretation='Fixed bands probe F7 candidates. C4/C5 same-dish primary comparison; drying and induction attribution remain hypotheses. No sensor or burned-stage classifier.'))
        for name,expected in input_hashes.items():
            if digest(ROOT/name)!=expected:raise ValueError('Source input changed during processing')
        provenance.update(status='complete',consumed_raw_hashes_verified_after=True,feature_rows=len(rows),
            artifacts=sorted(p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()))
        dump(out/'run.json',provenance);print(json.dumps({'status':'complete','output':str(out),'rows':len(rows)}),flush=True)
    except Exception as exc:
        provenance.update(status='failed',error=repr(exc));dump(out/'run.json',provenance);raise
    finally:temp.cleanup()
    return out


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
