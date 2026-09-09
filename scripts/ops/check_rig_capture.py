"""Check a completed rig capture without modifying its raw files."""
from __future__ import annotations
import argparse
import ast
import re
import csv
import json
import wave
from pathlib import Path
import numpy as np
from PIL import Image


def decode_pcm24(payload):
    if len(payload) % 3:
        raise ValueError('Truncated packed PCM24 sample')
    b = np.frombuffer(payload, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    values = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    return ((values ^ 0x800000) - 0x800000).astype(np.float64) / 8388608.0


def validate_usb_audio(raw, expected, preview_dir=None):
    """Stream the RODE WAV in small chunks; never normalize the listening copy."""
    am = json.loads((raw / 'audio_usb_meta.json').read_text())
    assert am['identity']['usb_id'] == '19f7:001c', 'Unexpected USB microphone identity'
    assert am['sample_format'] == 'S24_3LE' and am['sample_rate_hz'] == 48000 and am['channels'] == 1, 'Unexpected USB recording configuration'
    assert am.get('finalized_t_ns') and am.get('capture_errors_logged') is False, 'USB capture did not finalize without errors'
    code = am.get('process_returncode')
    assert code == 0 or (am.get('controller_requested_stop') and code in (1, -2)), 'Unclean USB recorder exit'
    log = (raw / 'audio_usb_arecord.log').read_text(errors='replace')
    assert not re.search(r'overrun|xrun|error|failed|suspend', log, re.I), 'USB capture errors in arecord log'
    count_read = clips = longest_zero = trailing_zero = 0
    total = squares = peak = 0.0
    preview = None
    try:
        with wave.open(str(raw / 'audio_usb.wav'), 'rb') as w:
            rate, count = w.getframerate(), w.getnframes()
            assert w.getnchannels() == 1 and rate == 48000 and w.getsampwidth() == 3, 'Expected mono 48 kHz PCM24 RODE WAV'
            assert count > 0 and (expected <= 0 or count / rate >= expected * .75), 'USB audio too short'
            if preview_dir:
                preview = wave.open(str(preview_dir / 'rode_listen_16bit.wav'), 'wb')
                preview.setnchannels(1); preview.setsampwidth(2); preview.setframerate(rate)
            while True:
                payload = w.readframes(rate)
                if not payload:
                    break
                x = decode_pcm24(payload)
                count_read += len(x)
                total += float(x.sum()); squares += float(x @ x)
                peak = max(peak, float(np.abs(x).max()))
                clips += int(np.count_nonzero(np.abs(x) >= .999))
                zeros = x == 0
                edges = np.flatnonzero(np.diff(np.r_[False, zeros, False].astype(np.int8)))
                if len(edges):
                    lengths = edges[1::2] - edges[::2]
                    if edges[0] == 0:
                        lengths[0] += trailing_zero
                    longest_zero = max(longest_zero, int(lengths.max()))
                    trailing_zero = int(lengths[-1]) if edges[-1] == len(x) else 0
                else:
                    trailing_zero = 0
                if preview:
                    preview.writeframes(np.clip(np.rint(x * 32768), -32768, 32767).astype('<i2').tobytes())
            assert count_read == count, 'Truncated USB WAV payload'
    finally:
        if preview:
            preview.close()
    mean = total / count_read
    ac_rms = float(np.sqrt(max(0, squares / count_read - mean**2)))
    assert ac_rms > 1e-9, 'USB microphone is constant/silent'
    assert longest_zero < 480, 'USB audio contains a zero-filled gap of at least 10 ms'
    result = dict(status='needs_review' if clips else 'pass', seconds=round(count_read / 48000, 3),
                  frames=count_read, channels=1, rate_hz=48000, sample_width_bytes=3,
                  peak_dbfs=float(20 * np.log10(peak)) if peak else None,
                  ac_rms=ac_rms, dc_mean=mean, clipped_samples=clips,
                  longest_zero_run_samples=longest_zero, device=am['device'], identity=am['identity'],
                  mixer_before=am.get('mixer_before'), audio_start_t_ns=am['audio_start_t_ns'],
                  synchronization=am['synchronization'])
    original = raw / 'audio_meta.json'
    if original.exists():
        i2s = json.loads(original.read_text())
        result['launch_offset_from_i2s_s'] = (am['audio_start_t_ns'] - i2s['audio_start_t_ns']) / 1e9
    return result



def preparation_checks(raw, results, expected_seconds):
    """Additional broad sanity/log gates for a short pre-recording bench check."""
    problems = []
    bounds = {
        'bme680.csv': {'temp_c': (-40, 85), 'rh_pct': (0, 100), 'pressure_hpa': (300, 1100), 'gas_res_ohm': (0, None)},
        'scd4x.csv': {'co2_ppm': (1, 40000), 'temp_c': (-40, 85), 'rh_pct': (0, 100)},
        'pms5003.csv': {k: (0, None) for k in ('pm1_0_ugm3','pm2_5_ugm3','pm10_ugm3','pm1_0_cf1','pm2_5_cf1','pm10_cf1')},
    }
    for filename, fields in bounds.items():
        ranges = results.get(filename, {}).get('ranges', {})
        for field, (low, high) in fields.items():
            values = ranges.get(field)
            if not values or len(values) != 2 or not np.isfinite(values).all():
                problems.append(filename + ': missing/invalid ' + field)
            elif values[0] < low or (high is not None and values[1] > high) or (field == 'gas_res_ohm' and values[0] <= 0):
                problems.append(filename + ': implausible ' + field)
    for key in ('bme680.csv','scd4x.csv','pms5003.csv','thermal','camera','audio','audio_usb'):
        if results.get(key, {}).get('status') != 'pass':
            problems.append(key + ': basic stream check did not pass')
    for key in ('bme680.csv','scd4x.csv','pms5003.csv','thermal','camera'):
        stats=results.get(key,{})
        gap_limit=12 if key=='scd4x.csv' else 6
        if stats.get('max_gap_s', float('inf')) > gap_limit:
            problems.append(key + ': long sample gap')
    thermal=results.get('thermal',{}).get('range_c',[])
    if len(thermal)!=2 or not np.isfinite(thermal).all() or thermal[0] < -40 or thermal[1] > 300:
        problems.append('thermal: implausible temperatures')
    log_path=raw/'record.log'
    log=log_path.read_text(errors='replace') if log_path.exists() else ''
    summaries=re.findall(r'SUMMARY counts=(\{[^\r\n]+?\}) errs=(\{[^\r\n]+?\})',log)
    if not summaries:
        problems.append('No recorder completion summary')
    else:
        try:
            counts, errors=(ast.literal_eval(x) for x in summaries[-1])
            for key in ('bme','scd','mlx','pms','cam'):
                if not isinstance(counts.get(key),int) or counts[key] <= 0:
                    problems.append('Empty recorded stream: '+key)
                if errors.get(key) != 0:
                    problems.append('Sensor read errors: '+key)
        except (ValueError,SyntaxError,TypeError,AttributeError):
            problems.append('Malformed recorder completion summary')
    if re.search(r'\|\s*(ERROR|CRITICAL)\s*\||Traceback \(most recent call last\)',log):
        problems.append('Recorder error/traceback in log')
    if 'LIVE SENSOR SNAPSHOT' not in log:
        problems.append('No measured-value snapshots recorded')
    if not np.isfinite(expected_seconds) or expected_seconds != 30:
        problems.append('Preparation validation expects the requested 30-second test')
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--session-dir', type=Path, required=True)
    ap.add_argument('--out-dir', type=Path, required=True)
    ap.add_argument('--preparation', action='store_true', help='30-second readiness checks on the Pi; JSON only, no media previews')
    ap.add_argument('--no-previews', action='store_true', help='Check saved data without generating audio previews or thermal charts; supports any recording duration')
    ap.add_argument('--require-usb-audio', action='store_true', help='Require the additional RODE stream even if session metadata is missing its flag')
    args = ap.parse_args()
    previews = not args.preparation and not args.no_previews
    raw, out = args.session_dir.resolve(), args.out_dir.resolve()
    if out == raw or raw in out.parents:
        raise SystemExit('Choose an output directory outside the raw recording.')
    out.mkdir(parents=True, exist_ok=True)
    meta = json.loads((raw / 'meta.json').read_text())
    expected = float(meta['seconds'])
    results, failures, notes, quality_warnings = {}, [], [], []

    def times(ts):
        ts = np.asarray(ts, dtype=np.int64)
        assert len(ts) > 1 and np.all(np.diff(ts) > 0), 'Missing sequence or non-increasing timestamps'
        gaps = np.diff(ts) / 1e9
        span = float((ts[-1] - ts[0]) / 1e9)
        if expected > 0:
            assert span >= expected * 0.60, 'Recorded sequence covers too little of the requested test'
        return dict(samples=len(ts), span_s=round(span, 3), max_gap_s=round(float(gaps.max()), 3),
                    achieved_hz=round(float((len(ts) - 1) / span), 3))

    for filename in ('bme680.csv', 'scd4x.csv', 'pms5003.csv'):
        try:
            with (raw / filename).open(newline='') as f:
                rows = list(csv.DictReader(f))
            stats = times([r['t_ns'] for r in rows])
            fields = [k for k in rows[0] if k != 't_ns']
            values = np.array([[float(r[k]) for k in fields] for r in rows])
            assert np.isfinite(values).all(), 'Non-finite readings'
            stats['ranges'] = {k: [float(values[:, i].min()), float(values[:, i].max())] for i, k in enumerate(fields)}
            stats['status'] = 'pass'
            results[filename] = stats
        except Exception as e:
            results[filename] = dict(status='fail', error=str(e)); failures.append(filename)
    try:
        with np.load(raw / 'mlx90640.npz', allow_pickle=False) as z:
            frames, thermal_ts = z['frames'].copy(), z['t_ns'].copy()
        stats = times(thermal_ts)
        assert frames.shape == (len(thermal_ts), 24, 32), 'Unexpected thermal array shape'
        assert np.isfinite(frames).all(), 'Non-finite thermal pixels'
        stats.update(status='pass', shape=list(frames.shape), range_c=[float(frames.min()), float(frames.max())])
        parity = np.indices((24, 32)).sum(axis=0) % 2
        parity_gap = np.abs(np.median(frames[:, parity == 0], axis=1) - np.median(frames[:, parity == 1], axis=1))
        suspicious = np.flatnonzero(parity_gap > 15).tolist()
        stats['checkerboard_suspect_frame_indices'] = suspicious
        stats['max_checkerboard_median_gap_c'] = float(parity_gap.max())
        if suspicious:
            stats['status'] = 'needs_review'
            quality_warnings.append('Thermal frames %s have a large alternating-pixel temperature gap; inspect before use.' % suspicious)
        results['thermal'] = stats
        if stats['achieved_hz'] < 3:
            notes.append('Thermal capture is about %.2f Hz although the configured target is 4 Hz; this validates data capture, not 4 Hz performance.' % stats['achieved_hz'])
    except Exception as e:
        results['thermal'] = dict(status='fail', error=str(e)); failures.append('thermal')
        frames = None
    try:
        images = sorted((raw / 'camera_frames').glob('frame_*.jpg'))
        stats = times([int(f.stem.split('_')[1]) for f in images])
        sizes = set()
        for f in images:
            with Image.open(f) as im:
                im.load(); sizes.add(im.size)
        stats.update(status='pass', decoded_images=len(images), image_sizes=[list(s) for s in sorted(sizes)])
        results['camera'] = stats
    except Exception as e:
        results['camera'] = dict(status='fail', error=str(e)); failures.append('camera')
    try:
        am = json.loads((raw / 'audio_meta.json').read_text())
        with wave.open(str(raw / 'audio.wav'), 'rb') as w:
            channels, rate, width, count = w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getnframes()
            payload = w.readframes(count)
        assert channels == 2 and rate == 48000 and width == 4, 'Expected stereo 48 kHz PCM32'
        assert len(payload) == count * channels * width, 'Truncated WAV payload'
        x = np.frombuffer(payload, dtype='<i4').reshape(-1, channels).astype(np.float64) / 2**31
        active = int(am['active_channel']); assert active in (0, 1)
        duration = count / rate
        assert duration > 0 and (expected <= 0 or duration >= expected * 0.75), 'Audio too short'
        ac = x - x.mean(axis=0)
        rms = np.sqrt(np.mean(ac**2, axis=0)); clip = np.mean(np.abs(x) >= .999, axis=0)
        assert rms[active] > 1e-9, 'Active microphone channel is constant/silent'
        assert clip[active] < .01, 'More than 1 percent of active samples clipped'
        results['audio'] = dict(status='pass', seconds=round(duration, 3), channels=channels, rate_hz=rate,
                                active_channel=active, ac_rms=rms.tolist(), clipped_fraction=clip.tolist(),
                                dc_mean=x.mean(axis=0).tolist())
        if previews:
            # Listening copy only: select active channel, remove DC and normalize peak.
            mono = ac[:, active]; gain = .8 / max(float(np.max(np.abs(mono))), 1e-12)
            pcm = np.clip(mono * gain * 32767, -32768, 32767).astype('<i2')
            with wave.open(str(out / 'mic_listen_normalized.wav'), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())
            notes.append('mic_listen_normalized.wav is a mono PCM16 listening derivative with DC removed and peak normalized; raw audio remains unchanged.')
    except Exception as e:
        results['audio'] = dict(status='fail', error=str(e)); failures.append('audio'); ac = None
    usb_required = args.preparation or args.require_usb_audio or meta.get('sensors', {}).get('usb_audio', False)
    if usb_required or (raw / 'audio_usb.wav').exists():
        try:
            results['audio_usb'] = validate_usb_audio(raw, expected, out if previews else None)
            if results['audio_usb']['status'] != 'pass':
                quality_warnings.append('RODE USB audio contains clipped samples; review gain and source conditions.')
            notes.append('Both microphones use independent clocks. Audio metadata records host launch times, not measured hardware sample synchronization or drift.')
            if previews:
                notes.append('rode_listen_16bit.wav retains original amplitude without normalization; raw 24-bit RODE audio remains unchanged.')
        except Exception as e:
            results['audio_usb'] = dict(status='fail', error=str(e)); failures.append('audio_usb')
    if args.preparation:
        readiness_problems = preparation_checks(raw, results, expected)
        failures.extend(readiness_problems)
        notes.append('Seven-stream preparation: zero particles and the I2S unused silent channel are valid; RODE is mono. Calibration, robot acoustics and framing are not established.')
    report = dict(session=raw.name, raw_directory=str(raw), status='fail' if failures else ('needs_review' if quality_warnings else 'pass'),
                  scope='File integrity and basic live signal checks, not calibration or robot readiness',
                  expected_seconds=expected, streams=results, notes=notes, quality_warnings=quality_warnings, failed_streams=failures)
    (out / 'capture_validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if frames is not None and previews:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 3, figsize=(12, 3.7), constrained_layout=True)
        for ax, idx in zip(axes[:2], [0, len(frames)-1]):
            im = ax.imshow(frames[idx], cmap='inferno', vmin=frames.min(), vmax=frames.max())
            ax.set_title('Thermal frame %d' % (idx+1)); ax.set_xlabel('Sensor column'); ax.set_ylabel('Sensor row')
        fig.colorbar(im, ax=axes[:2], label='Temperature (C)', shrink=.8)
        t = (thermal_ts - thermal_ts[0]) / 1e9
        axes[2].plot(t, frames.mean(axis=(1,2)), label='Frame mean')
        axes[2].plot(t, frames.max(axis=(1,2)), label='Hottest pixel')
        axes[2].set(xlabel='Seconds', ylabel='Temperature (C)', title='Thermal response'); axes[2].legend()
        fig.savefig(out / 'thermal_review.png', dpi=160); plt.close(fig)
    print(json.dumps(report, indent=2))
    return 1 if failures else (2 if quality_warnings else 0)


if __name__ == '__main__':
    raise SystemExit(main())
