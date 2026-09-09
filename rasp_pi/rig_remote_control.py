"""Fixed operations sent over SSH by scripts/ops/rig_control.py; no extra service."""
import ast
import base64
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import uuid

BASE = Path('/home/valle/Documents/cooking_arm')
LOGS = BASE / 'logs'
CONTROL = BASE / 'control'
RECORDER = BASE / 'code/rasp_pi/record_session_pi.py'
LEGACY = BASE / 'code/record_session_pi.py'
PYTHON = BASE / '.venv/bin/python'
KNOWN_HASHES = {'14dcf37026c1db402a7ce5436d18bb8d8bf00e8f9e4bb4e38cff1b864453c89c',
                '968faa9f54bcdb511cff01917c4161cabc8e238af473c190818ccb0357fc9ce8',
                '9d577bce26e515ab4e655c1ba2b21a83874060cba2b59f05756bc16d9b533959',
                '2fc6ef29d7c07d9756d15a97aee59b1e5f3cb13c4f8a2ddc60a317a61b8be6bf'}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    temp = path.with_name(path.name + '.tmp')
    temp.write_text(json.dumps(value, indent=2), encoding='utf-8')
    temp.replace(path)


def run_dir(request):
    run_id = request.get('run_id')
    if not run_id:
        current = CONTROL / 'current.json'
        if not current.exists():
            raise RuntimeError('No recording started by this Windows controller yet.')
        run_id = json.loads(current.read_text())['run_id']
    if not re.fullmatch(r'rig_\d{8}_\d{6}_[0-9a-f]{8}', run_id):
        raise ValueError('Invalid run ID')
    path = CONTROL / 'runs' / run_id
    if not path.is_dir():
        raise RuntimeError('Run does not exist: ' + run_id)
    return path


def conflicts():
    found = []
    for folder in Path('/proc').glob('[0-9]*'):
        try:
            args = folder.joinpath('cmdline').read_bytes().split(b'\0')
            names = {Path(x.decode(errors='replace')).name for x in args if x}
            if names & {'record_session_pi.py', 'arecord', 'rpicam-still', 'libcamera-still'}:
                found.append(int(folder.name))
        except (OSError, ValueError):
            pass
    return found


def require_idle():
    found = conflicts()
    if found:
        raise RuntimeError('Existing capture process(es) must finish first: ' + str(found))
    current = CONTROL / 'current.json'
    if current.exists():
        previous = run_dir({})
        if not (previous / 'result.json').exists():
            raise RuntimeError('Previous controlled run is unfinished; inspect status before another start.')


def completed(path):
    result = path / 'result.json'
    if not result.exists():
        raise RuntimeError('Recording is still active or unfinished; stop it cleanly before downloading.')
    value = json.loads(result.read_text())
    if value['exit_code'] != 0:
        raise RuntimeError('Recorder failed; inspect watch/status output. Raw files are preserved.')
    log = (path / 'console.log').read_text(errors='replace')
    matches = re.findall(r'recorded raw session: ([^\r\n]+)', log)
    if not matches:
        raise RuntimeError('No clean completion/session path in recorder output.')
    session = Path(matches[-1].strip()).resolve()
    if session.parent != LOGS.resolve() or not re.fullmatch(r'session_\d{8}_\d{6}', session.name):
        raise RuntimeError('Unexpected recording path; refusing download.')
    return session


def check():
    details = {'hostname': os.uname().nodename, 'python': str(PYTHON),
               'recorder': str(RECORDER), 'capture_pids': conflicts()}
    issues = []
    for name, path in [('venv', PYTHON), ('recorder', RECORDER), ('I2C', Path('/dev/i2c-1')),
                       ('PMS serial', Path('/dev/ttyUSB0'))]:
        if not path.exists():
            issues.append(name + ' missing: ' + str(path))
    for name, cmd in [('microphone', ['arecord', '-l']), ('camera', ['rpicam-hello', '--list-cameras']),
                      ('desktop', ['rpi-connect', 'status'])]:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
            details[name] = (r.stdout + r.stderr).strip()
            if r.returncode:
                issues.append(name + ' check failed')
        except (OSError, subprocess.TimeoutExpired) as e:
            details[name] = str(e); issues.append(name + ' check unavailable')
    if PYTHON.exists() and RECORDER.exists():
        r = subprocess.run([str(PYTHON), str(RECORDER), '--help'], capture_output=True, text=True, timeout=12)
        details['snapshot_option_installed'] = '--snapshot_interval_s' in r.stdout
        if not details['snapshot_option_installed']:
            issues.append('Snapshot update required: run the Windows install command.')
        details['dual_audio_installed'] = '--enable_usb_audio' in r.stdout
        if not details['dual_audio_installed']:
            issues.append('Second microphone update required: run the Windows install command.')
        else:
            try:
                details['audio_devices'] = audio_devices()
            except RuntimeError as exc:
                issues.append(str(exc))
    details['issues'] = issues
    return details


def audio_devices():
    result = subprocess.run([str(PYTHON), str(RECORDER), '--audio_devices_json'],
                            capture_output=True, text=True, timeout=12)
    if result.returncode:
        raise RuntimeError('Both microphones are required: ' + result.stderr.strip()[-700:])
    try:
        devices = json.loads(result.stdout)
        if set(devices) != {'audio', 'audio_usb'}:
            raise ValueError('Incomplete microphone identities')
    except (ValueError, TypeError) as exc:
        raise RuntimeError('Invalid microphone identity report') from exc
    return devices


def install(request):
    require_idle()
    data = base64.b64decode(request['recorder_b64'], validate=True)
    ast.parse(data)
    new_hash = hashlib.sha256(data).hexdigest()
    old = [digest(p) for p in (RECORDER, LEGACY)]
    if len(set(old)) != 1 or any(h not in KNOWN_HASHES | {new_hash} for h in old):
        raise RuntimeError('Pi recorder differs from known versions. Ask Codex to compare/merge; no files changed.')
    if old[0] == new_hash:
        return {'status': 'already installed', 'sha256': new_hash}
    backup = CONTROL / 'backups' / ('install_' + time.strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:8])
    backup.mkdir(parents=True)
    for i, path in enumerate((RECORDER, LEGACY)):
        shutil.copy2(path, backup / ('record_session_pi_' + str(i) + '.py'))
    for path in (RECORDER, LEGACY):
        temp = path.with_name(path.name + '.rig_update')
        temp.write_bytes(data); shutil.copymode(path, temp); temp.replace(path)
    return {'status': 'installed', 'backup': str(backup), 'sha256': new_hash}


def rode_gain(gain_db=None):
    """Inspect/apply only the identified RODE input gain while captures are idle."""
    if gain_db is not None and (type(gain_db) is not int or not 0 <= gain_db <= 24):
        raise ValueError('RODE gain must be an integer from 0 to 24 dB; pad is a separate device control.')
    require_idle()
    device = audio_devices()['audio_usb']
    if device['capture_status'] != 'closed':
        raise RuntimeError('RODE capture is busy; no gain change applied.')
    args = ['amixer', '-c', device['card_id']]
    def read_gain():
        p = subprocess.run(args + ['cget', 'name=Mic Capture Volume'], capture_output=True, text=True, timeout=10)
        match = re.search(r': values=(\d+)\s', p.stdout)
        if p.returncode or not match or 'min=0,max=24' not in p.stdout or 'dBminmax-min=0.00dB,max=24.00dB' not in p.stdout:
            raise RuntimeError('Unexpected RODE gain control; inspect before changing settings.')
        return int(match.group(1))
    before = read_gain()
    if gain_db is not None:
        p = subprocess.run(args + ['cset', 'name=Mic Capture Volume', str(gain_db)], capture_output=True, text=True, timeout=10)
        if p.returncode:
            raise RuntimeError('RODE gain adjustment failed: ' + p.stderr.strip())
    after = read_gain()
    if gain_db is not None and after != gain_db:
        raise RuntimeError('RODE gain readback differs from request; do not start recording.')
    return dict(device=device, before_db=before, requested_db=gain_db, actual_db=after,
                pad_hpf_boost='Separate internal controls; not read or changed by ALSA gain command')


def start(request):
    seconds, interval = request['seconds'], request['snapshot_interval_s']
    if not isinstance(seconds, int) or seconds < 0 or not math.isfinite(interval) or interval < 0:
        raise ValueError('Seconds must be >= 0; snapshot interval must be finite and >= 0.')
    if not shutil.which('tmux'):
        raise RuntimeError('tmux is missing; ask Codex to restore the existing setup.')
    require_idle()
    help_result = subprocess.run([str(PYTHON), str(RECORDER), '--help'], capture_output=True, text=True, timeout=12)
    if help_result.returncode or '--enable_usb_audio' not in help_result.stdout:
        raise RuntimeError('Install the two-microphone recorder update before starting.')
    devices = audio_devices()
    if any(device['capture_status'] != 'closed' for device in devices.values()):
        raise RuntimeError('A required microphone is busy; preserve the existing recording.')
    gain = rode_gain(request['rode_gain_db']) if request.get('rode_gain_db') is not None else None
    run_id = 'rig_' + time.strftime('%Y%m%d_%H%M%S') + '_' + uuid.uuid4().hex[:8]
    path = CONTROL / 'runs' / run_id; path.mkdir(parents=True)
    command = [str(PYTHON), '-u', str(RECORDER), '--seconds', str(seconds), '--out_root', str(LOGS),
               '--enable_pms', '--pms_port', '/dev/ttyUSB0', '--pms_baud', '9600',
               '--enable_audio', '--enable_usb_audio', '--arecord_device', devices['audio']['device'], '--audio_channels', '2',
               '--audio_active_channel', '0', '--audio_rate', '48000', '--audio_fmt', 'S32_LE',
               '--enable_camera', '--snapshot_interval_s', str(interval), '--log_level', 'INFO']
    state = {'run_id': run_id, 'kind': request.get('kind', 'recording'), 'seconds': seconds,
             'snapshot_interval_s': interval, 'command': command, 'audio_devices': devices,
             'label': request.get('label'), 'notes': request.get('notes'), 'rode_gain_request': gain,
             'expected_streams': ['bme680.csv', 'scd4x.csv', 'pms5003.csv', 'thermal', 'camera', 'audio', 'audio_usb']}
    write_json(path / 'run.json', state)
    runner = r'''import json, subprocess, time, traceback
from pathlib import Path
path = Path(__file__).parent
state = json.loads((path / 'run.json').read_text())
code = 1
try:
    with (path / 'console.log').open('wb', buffering=0) as log:
        child = subprocess.Popen(state['command'], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        proc = Path('/proc') / str(child.pid)
        ticks = proc.joinpath('stat').read_text().split(') ', 1)[1].split()[19]
        (path / 'runtime.json').write_text(json.dumps({'pid': child.pid, 'start_ticks': ticks}))
        code = child.wait()
except Exception:
    with (path / 'console.log').open('a') as log:
        traceback.print_exc(file=log)
finally:
    temp = path / 'result.tmp'
    temp.write_text(json.dumps({'exit_code': code, 'finished_at': time.time()}))
    temp.replace(path / 'result.json')
'''
    (path / 'runner.py').write_text(runner)
    launched = subprocess.run(['tmux', 'new-session', '-d', '-s', run_id,
                              'exec /usr/bin/python3 ' + shlex.quote(str(path / 'runner.py'))], capture_output=True, text=True)
    if launched.returncode:
        raise RuntimeError('tmux launch failed: ' + launched.stderr)
    write_json(CONTROL / 'current.json', {'run_id': run_id})
    return state


def validate_recorder_process(proc, command, start_ticks):
    args = [x.decode() for x in proc.joinpath('cmdline').read_bytes().split(b'\0') if x]
    ticks = proc.joinpath('stat').read_text().split(') ', 1)[1].split()[19]
    if args != command or ticks != start_ticks:
        raise RuntimeError('Recorded PID no longer identifies this recorder; refusing to signal it.')


def stop(path):
    deadline = time.monotonic() + 15
    while not (path / 'result.json').exists():
        ready = path / 'runtime.json'
        log = path / 'console.log'
        if ready.exists() and log.exists() and '=== RECORDING LOOP START ===' in log.read_text(errors='replace'):
            break
        if time.monotonic() > deadline:
            raise RuntimeError('Recorder has not reached its safe stop point. Inspect watch/status and retry; no forced kill sent.')
        time.sleep(.25)
    if (path / 'result.json').exists():
        return {'status': 'already finished', 'session': str(completed(path))}
    runtime = json.loads((path / 'runtime.json').read_text())
    state = json.loads((path / 'run.json').read_text())
    proc = Path('/proc') / str(runtime['pid'])
    try:
        validate_recorder_process(proc, state['command'], runtime['start_ticks'])
        if not (path / 'stop_requested.json').exists():
            write_json(path / 'stop_requested.json', {'requested_at': time.time()})
            os.kill(runtime['pid'], signal.SIGINT)
    except FileNotFoundError:
        pass
    deadline = time.monotonic() + 45
    while not (path / 'result.json').exists():
        if time.monotonic() > deadline:
            raise RuntimeError('Clean stop still pending; raw data preserved. Inspect status; do not unplug power.')
        time.sleep(.25)
    return {'status': 'stopped and saved', 'session': str(completed(path))}


def main(request):
    action = request['action']
    if action == 'check':
        return check()
    if action in ('install', 'start', 'stop', 'gain'):
        CONTROL.mkdir(parents=True, exist_ok=True)
        with (CONTROL / 'operation.lock').open('w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if action == 'stop':
                return stop(run_dir(request))
            if action == 'gain':
                return rode_gain(request.get('rode_gain_db'))
            return install(request) if action == 'install' else start(request)
    path = run_dir(request)
    if action == 'status':
        result = path / 'result.json'
        return {'run': json.loads((path / 'run.json').read_text()),
                'finished': result.exists(), 'result': json.loads(result.read_text()) if result.exists() else None}
    if action == 'manifest':
        session = completed(path)
        return {'run_id': path.name, 'session_name': session.name, 'remote_path': str(session),
                'files': {str(f.relative_to(session)): {'bytes': f.stat().st_size, 'sha256': digest(f)}
                          for f in sorted(session.rglob('*')) if f.is_file()}}
    if action == 'watch':
        offset = 0
        while True:
            log = path / 'console.log'
            if log.exists():
                with log.open('rb') as f:
                    f.seek(offset); chunk = f.read(); offset = f.tell()
                sys.stdout.buffer.write(chunk); sys.stdout.buffer.flush()
            if (path / 'result.json').exists():
                # A final read on the next pass would be redundant: result is written after the log closes.
                if log.exists() and log.stat().st_size > offset:
                    continue
                return {'status': 'finished', 'result': json.loads((path / 'result.json').read_text())}
            time.sleep(.4)
    raise ValueError('Unknown operation')
