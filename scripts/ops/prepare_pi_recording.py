"""Prepare the existing CookingRig network and 30s sensor test; leave manual start to the user."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid
import rig_control as rig

ROOT = rig.ROOT
POWERSHELL = Path(os.environ.get('SystemRoot', r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
TAILSCALE = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))/'Tailscale/tailscale.exe'
MANUAL_COMMAND = 'python scripts/ops/rig_control.py start --seconds 0 --snapshot-interval 10; if ($LASTEXITCODE -eq 0) { python scripts/ops/rig_control.py watch }'


def pi_prepare(action, **fields):
    source=(ROOT/'rasp_pi/rig_remote_control.py').read_text(encoding='utf-8')+'\n'+(ROOT/'rasp_pi/rig_prepare_remote.py').read_text(encoding='utf-8')
    source += '\ntry:\n    print(json.dumps(prepare_operation('+repr({'action':action,**fields})+')))\nexcept Exception as e:\n    print(str(e),file=sys.stderr)\n    sys.exit(1)\n'
    p=subprocess.run(['ssh',*rig.SSH_OPTIONS,rig.TARGET,'/usr/bin/python3 -'],input=source.encode('utf-8'),capture_output=True,timeout=115 if action=='validate' else 65)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace').strip() or 'Pi preparation operation failed')
    return json.loads(p.stdout)


def hotspot(action='Status'):
    p=subprocess.run([str(POWERSHELL),'-NoProfile','-NonInteractive','-File',str(ROOT/'scripts/ops/rig_hotspot.ps1'),'-Action',action],capture_output=True,timeout=45)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors='replace').strip() or 'Hotspot check failed')
    return json.loads(p.stdout.decode('utf-8-sig'))


def on_laptop_hotspot(state, access_point):
    if state.get('ssid')!='CookingRig' or state.get('connection')!='CookingRig-laptop' or access_point.get('Ssid')!='CookingRig' or access_point.get('State')!='On':
        return False
    normalize=lambda s: s.lower().replace(':','').replace('-','')
    for client in access_point.get('ClientDevices',[]):
        if normalize(client.get('Mac',''))==normalize(state.get('mac','')) and state.get('mac'):
            if set(state.get('ipv4',[])) & set(client.get('Addresses',[])):
                return True
    return False


def wait_network(seconds=300, require_hotspot=False):
    started=time.monotonic()
    deadline=started+seconds
    error='Pi is unreachable'
    while True:
        try:
            state=pi_prepare('network')
            if not state['idle']:
                raise RuntimeError('EXISTING_CAPTURE: '+state['idle_error'])
            if not require_hotspot or on_laptop_hotspot(state,hotspot()):
                return state
            error='Pi has not joined the laptop CookingRig hotspot yet'
        except (RuntimeError,subprocess.TimeoutExpired) as e:
            if str(e).startswith('EXISTING_CAPTURE:') or any(message in str(e).lower() for message in ('permission denied','host key verification failed','remote host identification has changed')):
                raise
            error=str(e)
        if time.monotonic()>=deadline:
            raise RuntimeError('Pi connection wait expired after '+str(seconds)+' seconds: '+error+'; inspect hotspot clients/Tailscale and ask for a physical check only if still needed.')
        elapsed=int(time.monotonic()-started)
        print(f'Waiting for Pi boot/Wi-Fi/SSH ({elapsed}/{seconds}s); retrying automatically...',flush=True)
        time.sleep(min(2,max(0,deadline-time.monotonic())))


def ensure_network():
    ap=hotspot('On')
    p=subprocess.run([str(TAILSCALE),'status','--json'],capture_output=True,timeout=15)
    if p.returncode or json.loads(p.stdout).get('BackendState')!='Running':
        raise RuntimeError('Laptop Tailscale needs attention/login; finish the existing account login first.')
    state=wait_network()
    # Clients may have joined while SSH was becoming ready; discard the initial snapshot.
    ap=hotspot()
    if not on_laptop_hotspot(state,ap):
        print('Connecting Pi to its already saved CookingRig profile...',flush=True)
        switch=pi_prepare('join-hotspot')
        state=wait_network(seconds=60,require_hotspot=True)
        state=pi_prepare('confirm-hotspot',rollback_unit=switch.get('rollback_unit'))
    ap=hotspot()
    if not on_laptop_hotspot(state,ap):
        raise RuntimeError('Pi Wi-Fi and Windows hotspot client identity do not match')
    return {'windows':ap,'pi':state}


def validate_result(value, expected_run):
    if value.get('run_id')!=expected_run or value.get('validator_exit')!=0 or value.get('report',{}).get('status')!='pass':
        raise RuntimeError('Sensor preparation did not pass; inspect validation.json. No ready terminal opened.')
    streams=value['report'].get('streams',{})
    if set(streams)!={'bme680.csv','scd4x.csv','pms5003.csv','thermal','camera','audio','audio_usb'} or any(v.get('status')!='pass' for v in streams.values()):
        raise RuntimeError('Not all seven sensor streams passed (both microphones are required)')


def open_terminal(report_path):
    marker=report_path.parent/'terminal_ready.json'
    proc=subprocess.Popen([str(POWERSHELL),'-NoLogo','-NoProfile','-NoExit','-File',str(ROOT/'scripts/ops/rig_recording_terminal.ps1'),'-ReportPath',str(report_path)],cwd=str(ROOT),creationflags=subprocess.CREATE_NEW_CONSOLE)
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        if marker.exists():
            value=json.loads(marker.read_text(encoding='utf-8-sig'))
            if value.get('pid')==proc.pid and Path(value.get('cwd','')).resolve()==ROOT.resolve():
                return value
            raise RuntimeError('Terminal did not confirm the expected project directory')
        if proc.poll() is not None:
            break
        time.sleep(.2)
    raise RuntimeError('Preparation passed, but the visible PowerShell did not confirm startup')


def prepare(output, launch_terminal=True):
    output.mkdir(parents=True,exist_ok=False)
    report={'status':'preparing','started_at_utc':datetime.now(timezone.utc).isoformat(),'manual_command':MANUAL_COMMAND}
    report_path=output/'preparation.json'
    save=lambda: report_path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    own_run=None
    try:
        print('Enabling/checking CookingRig and verifying Pi membership...',flush=True)
        report['network']=ensure_network();save()
        checked=rig.remote('check');report['setup']=checked;save()
        if checked['issues'] or checked['capture_pids']:
            raise RuntimeError('Rig setup is not ready: '+str(checked['issues'] or checked['capture_pids']))
        print('Starting the 30-second test with 10-second measured-value snapshots...',flush=True)
        state=rig.remote('start',seconds=30,snapshot_interval_s=10,kind='preparation')
        own_run=state['run_id'];report['test_run_id']=own_run;save()
        if not rig.remote('watch',stream=True,run_id=own_run):
            raise RuntimeError('Preparation viewer interrupted; inspect the test before continuing')
        status=rig.remote('status',run_id=own_run)
        if not status['finished'] or status['result']['exit_code']!=0:
            raise RuntimeError('Preparation recording did not finish successfully')
        print('Checking saved sensor files on the Pi; returning only the results...',flush=True)
        validation=pi_prepare('validate',run_id=own_run,checker_source=(ROOT/'scripts/ops/check_rig_capture.py').read_text(encoding='utf-8'))
        (output/'validation.json').write_text(json.dumps(validation,indent=2)+'\n',encoding='utf-8')
        validate_result(validation,own_run)
        final_network=pi_prepare('network')
        if not final_network['idle'] or not on_laptop_hotspot(final_network,hotspot()):
            raise RuntimeError('Final Pi connection/idle check failed')
        latest=rig.remote('status')
        if latest['run']['run_id']!=own_run or not latest['finished']:
            raise RuntimeError('Another recording became current; inspect before handing over')
        report.update(status='ready_for_manual_start',session=validation['session'],validation_path=str(output/'validation.json'),finished_at_utc=datetime.now(timezone.utc).isoformat(),raw_files_downloaded=False,experiment_started=False)
        save()
        if launch_terminal:
            report['terminal']=open_terminal(report_path);save()
        print('READY FOR MANUAL RECORDING. All seven basic stream checks passed, including I2S and RODE USB.',flush=True)
        print('Test session on Pi: '+report['session'])
        print('Report: '+str(report_path))
        print(MANUAL_COMMAND)
        return report
    except BaseException as e:
        report.update(status='failed',error=str(e) or type(e).__name__)
        if own_run:
            try:
                state=rig.remote('status',run_id=own_run)
                if not state['finished']:
                    report['test_cleanup']=rig.remote('stop',run_id=own_run)
            except Exception as cleanup_error:
                report['cleanup_note']='Could not confirm stop of the bounded 30s test: '+str(cleanup_error)
        save()
        raise


@contextmanager
def preparation_lock():
    import msvcrt
    base=ROOT/'output/operations/preparation';base.mkdir(parents=True,exist_ok=True)
    with (base/'prepare.lock').open('a+b') as f:
        if f.tell()==0:
            f.write(b'0');f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            raise RuntimeError('Another preparation is already running')
        try:
            yield
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--no-terminal',action='store_true',help='Validate preparation without opening a user window (testing only)')
    args=ap.parse_args()
    if os.name!='nt':
        ap.error('Run this helper on the Windows laptop')
    output=ROOT/'output/operations/preparation'/('prepare_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:6])
    with preparation_lock():
        prepare(output,launch_terminal=not args.no_terminal)


if __name__=='__main__':
    try:
        main()
    except (Exception,KeyboardInterrupt) as e:
        print('PREPARATION NEEDS ATTENTION: '+str(e),file=sys.stderr)
        sys.exit(1)
