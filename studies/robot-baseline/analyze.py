"""Reproduce this study from catalogued immutable sessions; writes a new local run.

Usage from repository root: .venv/Scripts/python.exe studies/robot-baseline/analyze.py
No Pi access. See README.md beside this file for inputs, interpretation and retention.
"""
from __future__ import annotations
import argparse
import ast
import csv
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parent
COLORS = ('#146b91', '#b94e27')
OUT = None

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def validate_session(raw):
    destination=OUT/raw.name
    destination.mkdir(exist_ok=True)
    command=[sys.executable,'-B',str(ROOT/'scripts/ops/check_rig_capture.py'),
             '--session-dir',str(raw),'--out-dir',str(destination),
             '--no-previews','--require-usb-audio']
    completed=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
    if completed.returncode:
        (destination/'validation_error.log').write_text(completed.stdout+completed.stderr,encoding='utf-8')
        raise RuntimeError(f'{raw.name}: saved capture validation failed; see {destination}')
    report=json.loads((destination/'capture_validation.json').read_text())
    if report['status']!='pass':raise RuntimeError(f'{raw.name}: validation did not pass')

def verify_inputs(config):
    manifest_path=(STUDY/config['input_manifest']).resolve()
    if not manifest_path.is_relative_to(STUDY):raise ValueError('Input manifest must belong to study')
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    for session in config['sessions']:
        if not re.fullmatch(r'session_[0-9]{8}_[0-9]{6}',session):raise ValueError('Invalid session ID')
        raw=ROOT/'raw_logs/pi_sessions'/session
        expected=manifest['sessions'][session]['files']
        actual={p.relative_to(raw).as_posix() for p in raw.rglob('*') if p.is_file()}
        if actual!=set(expected):raise ValueError(f'{session}: raw inventory differs from manifest')
        for name,record in expected.items():
            path=raw/name
            if path.stat().st_size!=record['bytes'] or digest(path)!=record['sha256']:
                raise ValueError(f'{session}/{name}: raw hash differs from import')
    return manifest_path

def summarize(values, seconds=None):
    x = np.asarray(values, dtype=float)
    if not len(x):
        return {'n': 0}
    assert np.isfinite(x).all()
    p05, med, p95 = np.percentile(x, [5, 50, 95])
    result = dict(n=len(x), mean=float(x.mean()), median=float(med), p05=float(p05), p95=float(p95),
                  min=float(x.min()), max=float(x.max()), sd=float(x.std(ddof=1)) if len(x)>1 else 0.,
                  mad=float(np.median(abs(x-med))), zero_count=int(np.sum(x == 0)))
    if seconds is not None and len(x)>1:
        t = np.asarray(seconds)
        result.update(slope_per_min=float(np.polyfit(t-t[0], x, 1)[0]*60),
                      first_10s_median=float(np.median(x[t <= t[0]+10])),
                      last_10s_median=float(np.median(x[t >= t[-1]-10])))
    return result

def timing(ts, start):
    ts = np.asarray(ts, dtype=np.int64)
    dt = np.diff(ts)/1e9
    return dict(n=len(ts), nonincreasing_count=int(np.sum(dt <= 0)),
                first_s=float((ts[0]-start)/1e9), last_s=float((ts[-1]-start)/1e9),
                span_s=float((ts[-1]-ts[0])/1e9), median_gap_s=float(np.median(dt)),
                max_gap_s=float(dt.max()), achieved_hz=float((len(ts)-1)/(dt.sum())),
                gaps_over_2x_median=int(np.sum(dt > 2*np.median(dt))))

def csv_data(raw, filename, start):
    with (raw/filename).open(newline='') as f:
        rows = list(csv.DictReader(f))
    ts = np.array([int(r['t_ns']) for r in rows], dtype=np.int64)
    t = (ts-start)/1e9
    data = {k: np.array([float(r[k]) for r in rows]) for k in rows[0] if k != 't_ns'}
    quality = {'timing': timing(ts,start), 'exact_duplicate_rows':len(rows)-len({tuple(r.items()) for r in rows}),
               'nonfinite_cells':int(sum((~np.isfinite(x)).sum() for x in data.values())), 'metrics':{}}
    for k,x in data.items():
        quality['metrics'][k] = {'full':summarize(x,t), 'after_30s':summarize(x[t>=30],t[t>=30]),
                                'last_30s':summarize(x[t>=t[-1]-30],t[t>=t[-1]-30])}
    return quality, t, data

def db(x, multiplier=20):
    return float(multiplier*np.log10(max(float(x),1e-30)))

def decode_pcm(payload, width, channels):
    """Decode signed little-endian PCM without mixing active and silent channels."""
    if width == 3:
        b=np.frombuffer(payload,dtype=np.uint8).reshape(-1,3).astype(np.int32)
        ints=b[:,0] | b[:,1]<<8 | b[:,2]<<16
        values=((ints^0x800000)-0x800000)/8388608.
    elif width in (2,4):
        values=np.frombuffer(payload,dtype='<i'+str(width))/(2.**(8*width-1))
    else:
        raise ValueError(f'Unsupported PCM width: {width}')
    return values.reshape(-1,channels)

def audio_profile(raw, filename, start):
    meta = json.loads((raw/('audio_usb_meta.json' if filename=='audio_usb.wav' else 'audio_meta.json')).read_text())
    levels, spectra, bands = [], [], [(0,100),(100,300),(300,1000),(1000,4000),(4000,12000),(12000,24001)]
    settled_spectra=[]
    settled_count=0
    settled_total=settled_squares=0.
    count=clips=zero_count=longest_zero=trailing=0
    total=squares=peak=0.
    with wave.open(str(raw/filename),'rb') as w:
        fs, channels, width, expected = w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes()
        active = meta['active_channel']
        while payload:=w.readframes(fs):
            samples=decode_pcm(payload,width,channels)
            x=samples[:,active]
            ac=x-x.mean()
            total+=float(x.sum()); squares+=float(x@x); peak=max(peak,float(abs(x).max()))
            clips+=int(np.sum(abs(x)>=.999)); zero_count+=int(np.sum(x==0))
            edges=np.flatnonzero(np.diff(np.r_[False,x==0,False].astype(np.int8)))
            if len(edges):
                lengths=edges[1::2]-edges[::2]
                if edges[0]==0: lengths[0]+=trailing
                longest_zero=max(longest_zero,int(lengths.max()))
                trailing=int(lengths[-1]) if edges[-1]==len(x) else 0
            else: trailing=0
            levels.append([count/fs,len(x)/fs,db(np.sqrt(np.mean(ac**2))),db(abs(x).max())])
            if count/fs>=5:
                settled_count+=len(x);settled_total+=float(x.sum());settled_squares+=float(x@x)
            count+=len(x)
            if len(x)==fs:
                window=np.hanning(fs)
                p=abs(np.fft.rfft(ac*window))**2/(fs*np.sum(window**2))
                p[1:-1]*=2
                assert np.isclose(p.sum(),np.sum((ac*window)**2)/np.sum(window**2),rtol=1e-10)
                spectra.append(p)
                if count/fs>=6:settled_spectra.append(p)
    assert count==expected
    spectra=np.asarray(spectra)
    freq=np.fft.rfftfreq(fs,1/fs)
    mean_psd,median_psd=spectra.mean(axis=0),np.median(spectra,axis=0)
    settled_spectra=np.asarray(settled_spectra)
    valid=freq>=20
    indexes=np.flatnonzero(valid)[np.argsort(mean_psd[valid])[::-1]]
    peaks=[]
    for i in indexes:
        if all(abs(freq[i]-p['hz'])>=10 for p in peaks):
            peaks.append({'hz':float(freq[i]),'mean_psd_dbfs_per_hz':db(mean_psd[i],10)})
        if len(peaks)==5:break
    stem=filename.removesuffix('.wav')
    destination=OUT/raw.name
    destination.mkdir(exist_ok=True)
    np.savez_compressed(destination/(stem+'_noise_psd.npz'),frequency_hz=freq,mean_psd=mean_psd,median_psd=median_psd,
                        p10_psd=np.percentile(spectra,10,axis=0),p90_psd=np.percentile(spectra,90,axis=0),
                        after5_mean_psd=settled_spectra.mean(axis=0),after5_median_psd=np.median(settled_spectra,axis=0))
    with (destination/(stem+'_levels_1s.csv')).open('w',newline='') as f:
        writer=csv.writer(f); writer.writerow(['audio_elapsed_s','window_duration_s','ac_rms_dbfs','peak_dbfs']);writer.writerows(levels)
    band_values={f'{lo}-{min(hi,24000)}_hz':db(mean_psd[(freq>=lo)&(freq<hi)].sum(),10) for lo,hi in bands}
    gain=re.search(r"name='Mic Capture Volume'.*?: values=(\d+)",meta.get('mixer_before',{}).get('output',''),re.S)
    log=(raw/('audio_usb_arecord.log' if stem=='audio_usb' else 'audio_arecord.log')).read_text()
    result=dict(seconds=count/fs,rate_hz=fs,channels=channels,active_channel=active,sample_width_bytes=width,
                ac_rms_dbfs=db(np.sqrt(max(0,squares/count-(total/count)**2))),dc_mean=total/count,
                after5_ac_rms_dbfs=db(np.sqrt(max(0,settled_squares/settled_count-(settled_total/settled_count)**2))),
                after5_full_spectral_windows=len(settled_spectra),
                peak_dbfs=db(peak),clipped_samples=clips,zero_fraction=zero_count/count,longest_zero_run_samples=longest_zero,
                one_second_rms_dbfs=summarize(np.array(levels)[:,2]),noise_profile_full_seconds=len(spectra),
                dominant_spectral_bins=peaks,mean_psd_band_power_dbfs=band_values,
                host_launch_offset_s=(meta['audio_start_t_ns']-start)/1e9,
                capture_errors_logged=meta['capture_errors_logged'],process_returncode=meta['process_returncode'],
                controller_requested_stop=meta['controller_requested_stop'],gain_db=int(gain[1]) if gain else None,
                log_error_matches=re.findall(r'overrun|xrun|error|failed|suspend',log,re.I))
    return result,np.array(levels),freq,mean_psd

def main(argv=None):
    global OUT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=STUDY/'study.json')
    parser.add_argument('--run-id',help='New unique local run ID; an existing run is never overwritten')
    parser.add_argument('--review-intervals', action='store_true', help='Review cached audio with current human event anchors; no raw preprocessing')
    parser.add_argument('--review-sources', action='store_true', help='Characterize predeclared background and heating-tone bands in original audio')
    args=parser.parse_args(argv)
    config_path=args.config.resolve()
    config=json.loads(config_path.read_text(encoding='utf-8'))
    if config['study_id']!=STUDY.name:raise ValueError('Wrong study ID')
    if config.get('mode')=='feasibility':
        if args.review_intervals and args.review_sources:
            raise ValueError('Select one review mode')
        from feasibility import run, review_intervals, review_sources
        method=review_sources if args.review_sources else review_intervals if args.review_intervals else run
        return method(config_path,args.run_id)
    if args.review_intervals or args.review_sources:
        raise ValueError('Interval review requires the feasibility configuration')
    SESSIONS=tuple(config['sessions'])
    if not SESSIONS or len(SESSIONS)>len(COLORS) or len(set(SESSIONS))!=len(SESSIONS):
        raise ValueError('This comparison currently supports one or two distinct sessions')
    manifest_path=verify_inputs(config)
    run_id=args.run_id or (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:8])
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',run_id):raise ValueError('Invalid run ID')
    OUT=ROOT/'output/studies'/STUDY.name/run_id
    OUT.mkdir(parents=True,exist_ok=False)
    plot_cache=tempfile.TemporaryDirectory(prefix='sensor-recording-plot-')
    os.environ['MPLCONFIGDIR']=plot_cache.name
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    code_paths=[Path(__file__),ROOT/'scripts/ops/check_rig_capture.py',ROOT/'rasp_pi/usb_microphone_probe.py']
    source_dir=OUT/'source'
    source_dir.mkdir()
    for path in code_paths:
        shutil.copyfile(path,source_dir/path.name)
    git=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True)
    metadata={
        'schema_version':1,'study_id':STUDY.name,'run_id':run_id,'status':'running',
        'created_utc':datetime.now(timezone.utc).isoformat(),'sessions':list(SESSIONS),
        'input_manifest':manifest_path.relative_to(ROOT).as_posix(),'input_manifest_sha256':digest(manifest_path),
        'config':config,'config_sha256':digest(config_path),
        'code_sha256':{p.relative_to(ROOT).as_posix():digest(p) for p in code_paths},
        'code_snapshots':{p.relative_to(ROOT).as_posix():'source/'+p.name for p in code_paths},
        'git_commit':git.stdout.strip() if git.returncode==0 else None,
        'python':platform.python_version(),
        'packages':{name:importlib.metadata.version(name) for name in ('numpy','Pillow','matplotlib')},
        'random_seed':None,'raw_hashes_verified_before':True,
    }
    (OUT/'run.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
    results={'schema_version':1,'baseline_id':config['baseline_id'],'conditions':config['conditions'],
             'methods':config['methods'],'sessions':{}}
    try:
        series={}; audio_series={}; thermal_series={}
        for name in SESSIONS:
            raw=ROOT/'raw_logs/pi_sessions'/name
            validate_session(raw)
            meta=json.loads((raw/'meta.json').read_text());start=meta['session_start_t_ns']
            rec={'requested_seconds':meta['seconds'],'start_utc':datetime.fromtimestamp(start/1e9,timezone.utc).isoformat(),'streams':{}}
            for filename in ('bme680.csv','scd4x.csv','pms5003.csv'):
                stats,t,data=csv_data(raw,filename,start);rec['streams'][filename]=stats;series[name,filename]=(t,data)
                assert stats['timing']['nonincreasing_count']==0 and stats['nonfinite_cells']==0
                bounds={'temp_c':(-40,85),'rh_pct':(0,100),'pressure_hpa':(300,1100),'gas_res_ohm':(1,float('inf')),'co2_ppm':(1,40000)}
                stats['broad_range_violations']={field:int(np.sum((x<bounds.get(field,(0,float('inf')))[0])|(x>bounds.get(field,(0,float('inf')))[1]))) for field,x in data.items()}
                if filename=='pms5003.csv':
                    rec['pms_order_violations']=int(np.sum((data['pm1_0_ugm3']>data['pm2_5_ugm3'])|(data['pm2_5_ugm3']>data['pm10_ugm3'])))
                    rec['pms_cf1_atmospheric_differing_cells']=int(sum(np.sum(data[a]!=data[b]) for a,b in zip(('pm1_0_ugm3','pm2_5_ugm3','pm10_ugm3'),('pm1_0_cf1','pm2_5_cf1','pm10_cf1'))))
            bt,bd=series[name,'bme680.csv'];st,sd=series[name,'scd4x.csv']
            rec['scd_minus_interpolated_bme']={k:summarize(sd[k]-np.interp(st,bt,bd[k])) for k in ('temp_c','rh_pct')}
            with np.load(raw/'mlx90640.npz',allow_pickle=False) as z:frames,ts=z['frames'],z['t_ns']
            t=(ts-start)/1e9; med=np.median(frames,axis=(1,2));hot=frames.max(axis=(1,2))
            rec['thermal']={'timing':timing(ts,start),'pixel_range_c':[float(frames.min()),float(frames.max())],
                            'frame_median_c':{'full':summarize(med,t),'last_30s':summarize(med[t>=t[-1]-30],t[t>=t[-1]-30])},
                            'frame_max_c':summarize(hot,t)}
            thermal_series[name]=(t,med,hot,frames)
            for filename in ('audio.wav','audio_usb.wav'):
                rec[filename],levels,freq,psd=audio_profile(raw,filename,start);audio_series[name,filename]=(levels,freq,psd)
            log=(raw/'record.log').read_text()
            counts,errors=re.findall(r'SUMMARY counts=(\{[^\r\n]+?\}) errs=(\{[^\r\n]+?\})',log)[-1]
            rec['recorder_summary']={'counts':ast.literal_eval(counts),'errors':ast.literal_eval(errors),
                                    'error_log_matches':re.findall(r'\|\s*(?:ERROR|CRITICAL)\s*\||Traceback',log)}
            rec['validator_status']=json.loads((OUT/name/'capture_validation.json').read_text())['status']
            results['sessions'][name]=rec

        (OUT/'baseline_summary.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
        plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2})
        fig,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained')
        panels=[('bme680.csv','gas_res_ohm','BME680 gas resistance (kΩ)',1000),('scd4x.csv','co2_ppm','SCD4x CO₂ (ppm)',1),
                ('pms5003.csv','pm2_5_ugm3','PMS5003 PM2.5 (µg/m³)',1),('pms5003.csv','pm10_ugm3','PMS5003 PM10 (µg/m³)',1)]
        for ax,(sensor,field,title,scale) in zip(axes.flat,panels):
            for name,color in zip(SESSIONS,COLORS):
                t,data=series[name,sensor];ax.plot(t,data[field]/scale,color=color,label=name)
            ax.set_title(title);ax.set_xlabel('Seconds from session start')
        for name,color in zip(SESSIONS,COLORS):
            for sensor,style in [('bme680.csv','-'),('scd4x.csv','--')]:
                t,data=series[name,sensor]
                axes[2,0].plot(t,data['temp_c'],style,color=color,label=f'{name[-6:]} {sensor[:-4]}')
                axes[2,1].plot(t,data['rh_pct'],style,color=color)
        axes[0,0].legend();axes[2,0].legend(fontsize=8)
        axes[2,0].set_title('Air temperature (°C); solid BME, dashed SCD');axes[2,1].set_title('Relative humidity (%); solid BME, dashed SCD')
        for ax in axes[2]:ax.set_xlabel('Seconds from session start')
        fig.suptitle('Robot baseline · sessions from study.json\nSeparate runs aligned by elapsed time; axes show observed data, not acceptance limits',fontsize=14)
        fig.savefig(OUT/'sensor_trends.png',dpi=150);plt.close(fig)
        fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
        for col,filename in enumerate(('audio.wav','audio_usb.wav')):
            for name,color in zip(SESSIONS,COLORS):
                levels,freq,psd=audio_series[name,filename]
                axes[0,col].plot(levels[:,0],levels[:,2],color=color,label=name)
                axes[1,col].semilogx(freq[20:],10*np.log10(np.maximum(psd[20:],1e-30)),color=color,alpha=.8)
            axes[0,col].set_title('I2S active channel' if col==0 else 'RODE USB, +12 dB gain')
            axes[0,col].set_xlabel('Seconds from audio start');axes[0,col].set_ylabel('1-second AC RMS (dBFS)');axes[0,col].legend()
            axes[1,col].set_xlabel('Frequency (Hz)');axes[1,col].set_ylabel('Mean power density (dBFS/Hz)')
        fig.suptitle('Raw audio baseline · no gain normalization or calibrated SPL\nEach microphone is compared only with itself across the two sessions',fontsize=14)
        fig.savefig(OUT/'audio_baseline.png',dpi=150);plt.close(fig)
        verify_inputs(config)
        metadata.update(status='complete',raw_hashes_verified_after=True,
                        completed_utc=datetime.now(timezone.utc).isoformat())
        metadata['artifacts']={p.relative_to(OUT).as_posix():digest(p) for p in OUT.rglob('*')
                               if p.is_file() and p.name!='run.json' and 'matplotlib_cache' not in p.parts}
    except Exception as exc:
        metadata.update(status='failed',error=str(exc))
        raise
    finally:
        (OUT/'run.json').write_text(json.dumps(metadata,indent=2)+'\n',encoding='utf-8')
        plot_cache.cleanup()
    print(json.dumps({'status':'complete','run_id':run_id,'output':str(OUT),'sessions':list(SESSIONS)},indent=2))
    return OUT

if __name__=='__main__':
    main()
