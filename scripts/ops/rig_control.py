"""Control the sensor rig from Windows: no interactive Pi terminal required."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TARGET = 'valle@cooking-pi'
SSH_OPTIONS = ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ConnectionAttempts=1',
               '-o', 'StrictHostKeyChecking=yes']


def remote(action, *, stream=False, timeout=80, **fields):
    source = (ROOT / 'rasp_pi/rig_remote_control.py').read_text(encoding='utf-8')
    request = {'action': action, **fields}
    program = source + "\ntry:\n    value = main(" + repr(request) + ")\n    print(json.dumps(value), flush=True)\nexcept KeyboardInterrupt:\n    pass\nexcept Exception as e:\n    print(str(e), file=sys.stderr)\n    sys.exit(1)\n"
    # Bytes preserve LF when Windows sends a multiline program to Linux over SSH.
    command = ['ssh', *SSH_OPTIONS, TARGET, '/usr/bin/python3 -']
    if stream:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE)
        try:
            proc.stdin.write(program.encode('utf-8')); proc.stdin.close()
            code = proc.wait()
        except KeyboardInterrupt:
            if proc.poll() is None:
                proc.terminate(); proc.wait(timeout=10)
            print('Stopped viewing. The Pi recording continues; use the stop command to save it.')
            return False
        if code:
            raise RuntimeError('Live view disconnected. Use status/watch to reconnect; recording is held on the Pi.')
        return True
    result = subprocess.run(command, input=program.encode('utf-8'), capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors='replace').strip() or 'Remote command failed')
    return json.loads(result.stdout)


def verify_copy(directory, manifest):
    actual = {}
    for f in sorted(directory.rglob('*')):
        if f.is_file():
            h = hashlib.sha256()
            with f.open('rb') as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    h.update(block)
            actual[f.relative_to(directory).as_posix()] = {'bytes': f.stat().st_size, 'sha256': h.hexdigest()}
    if actual != manifest:
        raise RuntimeError('Copy verification failed: relative paths, sizes or SHA-256 hashes differ.')
    return {'status': 'pass', 'file_count': len(actual), 'bytes': sum(x['bytes'] for x in actual.values()),
            'every_relative_path_size_sha256_matches': True}


def fetch(run_id=None):
    manifest = remote('manifest', run_id=run_id, timeout=180)
    name = manifest['session_name']
    if not re.fullmatch(r'session_\d{8}_\d{6}', name):
        raise RuntimeError('Unexpected session name')
    destination = ROOT / 'raw_logs/pi_sessions' / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    out = ROOT / 'output/operations/control' / manifest['run_id']
    out.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        # Rerunning fetch is safe only if the complete folder already matches.
        verification = verify_copy(destination, manifest['files'])
        print('Existing local copy matches; no overwrite needed.')
    else:
        result = subprocess.run(['scp', *SSH_OPTIONS, '-r', TARGET + ':' + manifest['remote_path'],
                                 str(destination.parent)])
        if result.returncode:
            raise RuntimeError('Copy incomplete. Pi source preserved; inspect the local partial folder before retrying.')
        verification = verify_copy(destination, manifest['files'])
    verification.update(session_name=name, run_id=manifest['run_id'])
    (out / 'transfer_verification.json').write_text(json.dumps(verification, indent=2), encoding='utf-8')
    (out / 'pi_sha256_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f"Verified {verification['file_count']} files. Raw data: {destination}")
    print(f'Review output: {out}')
    check = subprocess.run([sys.executable, str(ROOT / 'scripts/ops/check_rig_capture.py'),
                            '--session-dir', str(destination), '--out-dir', str(out)],
                           capture_output=True)
    if check.stdout:
        try:
            report = json.loads(check.stdout)
            print('Raw-data checks:', report['status'])
            for name, stream in report['streams'].items():
                amount = str(stream['samples']) + ' samples' if 'samples' in stream else str(stream.get('seconds', '?')) + ' seconds'
                print('  ' + name + ': ' + stream['status'] + ' | ' + amount)
            for note in report.get('quality_warnings', []) + report.get('notes', []):
                print('  Note:', note)
        except (ValueError, KeyError, TypeError):
            print(check.stdout.decode(errors='replace'))
    if check.stderr:
        print(check.stderr.decode(errors='replace'), file=sys.stderr)
    # This recording project validates raw captures; the old cooking training pipeline stays separate.
    (out / 'controller_result.json').write_text(json.dumps({'transfer': verification,
                                                            'raw_check_exit': check.returncode}, indent=2), encoding='utf-8')
    if check.returncode:
        raise RuntimeError('Files copied, but validation requires attention. Read capture_validation.json and the output above.')
    print('HEALTH FILE CHECKS PASS. Review camera framing and listen to the audio preview before a real recording.')
    return destination


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['check', 'install', 'health', 'start', 'watch', 'status', 'stop', 'fetch', 'gain', 'diagnose', 'validate'])
    ap.add_argument('--seconds', type=int, help='health defaults to 30; start defaults to 0 (until stop)')
    ap.add_argument('--snapshot-interval', type=float, default=5, help='Seconds between measured-value snapshots; default 5')
    ap.add_argument('--run-id', help='Select an earlier controller run; default is the latest one on the Pi')
    ap.add_argument('--rode-gain-db', type=int, help='Explicit RODE gain 0..24 dB for gain/start/health/diagnose; verified before capture')
    ap.add_argument('--label', help='Operator label saved with a new run, e.g. robot_check or robot_on_no_cooking')
    ap.add_argument('--notes', help='Actual mounting, machine state and app-verified pad/filter settings saved with a new run')
    return ap


def validate_on_pi(run_id=None):
    """Validate a completed 30s/10s-snapshot run; return only reports, no raw files."""
    import prepare_pi_recording as prep
    state = remote('status', run_id=run_id)
    selected = state['run']['run_id']
    if not state['finished'] or state['result']['exit_code'] != 0:
        raise RuntimeError('Selected recording has not finished successfully; preserved without validation.')
    value = prep.pi_prepare('validate', run_id=selected,
                            checker_source=(ROOT/'scripts/ops/check_rig_capture.py').read_text(encoding='utf-8'))
    folder = ROOT/'output/operations/control'/selected
    folder.mkdir(parents=True, exist_ok=True)
    (folder/'validation_on_pi.json').write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
    print('Validation report:', folder/'validation_on_pi.json')
    print(json.dumps({'run_id':selected, 'label':state['run'].get('label'), 'notes':state['run'].get('notes'),
                      'report':value['report']}, indent=2))
    prep.validate_result(value, selected)
    peak = value['report']['streams']['audio_usb']['peak_dbfs']
    if peak is not None and peak > -6:
        print('File checks pass, but RODE has less than 6 dB peak headroom. Lower gain/review the source before accepting.')
        return 2
    print('All seven basic checks passed. Review framing/listening and machine conditions; raw files remain on Pi.')
    return 0


def main():
    ap = parser(); args = ap.parse_args()
    if args.seconds is not None and args.seconds < 0:
        ap.error('--seconds must be >= 0')
    if args.action == 'health' and args.seconds == 0:
        ap.error('health must be a finite-duration test; use start for manual stop')
    if args.rode_gain_db is not None and (not 0 <= args.rode_gain_db <= 24 or args.action not in ('gain','start','health','diagnose')):
        ap.error('--rode-gain-db requires gain/start/health/diagnose and a value from 0 to 24')
    if args.action == 'diagnose':
        if args.seconds not in (None, 30):
            ap.error('diagnose uses the verified 30-second sensor validation; use start for other durations')
        args.seconds, args.snapshot_interval = 30, 10
    if args.action == 'gain':
        print(json.dumps(remote('gain', rode_gain_db=args.rode_gain_db), indent=2))
        return 0
    if args.action == 'validate':
        return validate_on_pi(args.run_id)
    import math
    if not math.isfinite(args.snapshot_interval) or args.snapshot_interval < 0:
        ap.error('--snapshot-interval must be finite and >= 0')
    if args.action == 'install':
        data = (ROOT / 'rasp_pi/record_session_pi.py').read_bytes()
        print(json.dumps(remote('install', recorder_b64=base64.b64encode(data).decode()), indent=2))
    elif args.action == 'check':
        result = remote('check')
        print(json.dumps(result, indent=2))
        return 1 if result['issues'] else 0
    elif args.action in ('health', 'start', 'diagnose'):
        seconds = args.seconds if args.seconds is not None else (30 if args.action == 'health' else 0)
        result = remote('start', seconds=seconds, snapshot_interval_s=args.snapshot_interval, kind=args.action,
                        rode_gain_db=args.rode_gain_db, label=args.label, notes=args.notes)
        print('Started run:', result['run_id'], flush=True)
        print('Duration:', str(seconds) + ' seconds (automatic stop)' if seconds else 'until the Windows stop command', flush=True)
        print('Snapshots:', args.snapshot_interval, 'seconds; heartbeat: about 5 seconds.', flush=True)
        print('Streams: BME680, SCD4x, thermal, PMS5003, camera, I2S mic and RODE USB mic.', flush=True)
        if result.get('rode_gain_request'):
            print('Verified RODE gain:', result['rode_gain_request']['actual_db'], 'dB; internal pad/filter settings are separate.', flush=True)
        if result.get('label'):
            print('Label:', result['label'], flush=True)
        if args.action == 'diagnose':
            if not remote('watch', stream=True, run_id=result['run_id']):
                print('Bounded diagnostic continues on Pi. Use status, then validate --run-id ' + result['run_id'])
                return 130
            return validate_on_pi(result['run_id'])
        elif args.action == 'health':
            print('Running a short saved health test; live output follows.', flush=True)
            if not remote('watch', stream=True, run_id=result['run_id']):
                print('Health capture will stop at its configured duration. Run status, then fetch after completion.')
                return 130
            fetch(result['run_id'])
        else:
            print('Use watch for live readings, stop to save, and fetch to download/check.')
    elif args.action == 'watch':
        remote('watch', stream=True, run_id=args.run_id)
    elif args.action == 'fetch':
        fetch(args.run_id)
    elif args.action == 'status':
        result = remote('status', run_id=args.run_id)
        print('Run:', result['run']['run_id'])
        print('State:', 'finished' if result['finished'] else 'active or awaiting completion')
        print('Requested duration:', result['run']['seconds'], 'seconds (0 = manual stop)')
        if result['finished']:
            print('Recorder exit code:', result['result']['exit_code'])
    else:
        print(json.dumps(remote(args.action, run_id=args.run_id), indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, subprocess.TimeoutExpired, ValueError) as e:
        print('Rig command failed:', e, file=sys.stderr)
        raise SystemExit(1)
