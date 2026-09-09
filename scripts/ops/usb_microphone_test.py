"""Standalone RODE commissioning tests; use rig_control.py for all-sensor recording."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TARGET = "valle@cooking-pi"
SSH = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "StrictHostKeyChecking=yes"]
REMOTE_PYTHON = "/home/valle/Documents/cooking_arm/.venv/bin/python -"

PROBE_SOURCE = (ROOT / "rasp_pi/usb_microphone_probe.py").read_text(encoding="utf-8")
INSPECT_PROGRAM = PROBE_SOURCE + "\ninspect_device()\n"

def seconds_value(value):
    number = int(value)
    if not 5 <= number <= 180:
        raise argparse.ArgumentTypeError("Use a bounded test of 5 to 180 seconds")
    return number

def gain_value(value):
    number = int(value)
    if not 0 <= number <= 24:
        raise argparse.ArgumentTypeError("RODE capture gain must be 0 to 24 dB")
    return number

def label_value(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,39}", value):
        raise argparse.ArgumentTypeError("Label: 1-40 lowercase letters, digits, underscores or hyphens")
    return value

def valid_run_id(value):
    if not re.fullmatch(r"rode_\d{8}T\d{12}Z_[a-z0-9][a-z0-9_-]{0,39}", value):
        raise ValueError("Unexpected remote test ID")
    return value

def record_program(args):
    # repr produces Python source passed through stdin, never a shell expression.
    settings = {"SECONDS":args.seconds,"LABEL":args.label,"NOTES":args.notes,"GAIN_DB":args.gain_db}
    return PROBE_SOURCE+'\ncapture(**'+repr(settings)+')\n'

def fetch_preview(report, folder):
    run_id = valid_run_id(report['run_id'])
    expected = '/home/valle/Documents/cooking_arm/logs/microphone_tests/'+run_id+'/rode_listen_16bit.wav'
    if report['preview']['path'] != expected:
        raise ValueError('Unexpected preview path; refusing copy')
    destination = folder/'rode_listen_16bit.wav'
    partial = folder/'rode_listen_16bit.wav.partial'
    if destination.exists() or partial.exists():
        raise RuntimeError('Local preview already exists; inspect instead of overwriting')
    subprocess.run(['scp',*SSH,TARGET+':'+expected,str(partial)],check=True,timeout=120)
    actual = hashlib.sha256(partial.read_bytes()).hexdigest()
    if actual != report['preview']['sha256'] or partial.stat().st_size != report['preview']['bytes']:
        raise RuntimeError('Preview size/hash mismatch; partial file and Pi source preserved')
    partial.rename(destination)
    (folder/'preview_verification.json').write_text(json.dumps({'sha256_matches':True,'bytes':destination.stat().st_size,'sha256':actual},indent=2),encoding='utf-8')
    print('Listening preview (original amplitude): '+str(destination))

def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action',required=True)
    sub.add_parser('inspect',help='Read RODE identity, formats and current controls; no recording or changes')
    record = sub.add_parser('record',help='Bounded RODE-only capture; raw stays on Pi')
    record.add_argument('--seconds',type=seconds_value,default=45)
    record.add_argument('--label',type=label_value,required=True)
    record.add_argument('--notes',required=True,help='Actual mounting, distance, ventilation/cooking state and device DSP information; no secrets')
    record.add_argument('--gain-db',type=gain_value,help='Explicitly set only RODE capture gain before test; omitted preserves its setting')
    record.add_argument('--preview',action='store_true',help='Copy and hash-check the derived 16-bit listening WAV; raw 24-bit stays on Pi')
    return p

def main(argv=None):
    args = parser().parse_args(argv)
    if args.action == 'record' and not args.notes.strip():
        raise ValueError('Record actual conditions in --notes')
    program = INSPECT_PROGRAM if args.action == 'inspect' else record_program(args)
    # A temporary stderr file avoids a full pipe blocking a long diagnostic.
    with tempfile.TemporaryFile() as errors:
        proc = subprocess.Popen(['ssh',*SSH,TARGET,REMOTE_PYTHON],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=errors)
        proc.stdin.write(program.encode('utf-8'))
        proc.stdin.close()
        report = None
        folder = None
        try:
            for line in proc.stdout:
                event = json.loads(line)
                if event['event'] == 'inspection':
                    print(json.dumps(event['report'],indent=2,ensure_ascii=False))
                elif event['event'] == 'report':
                    report = event['report']
                    folder = ROOT/'output/operations/diagnostics'/valid_run_id(report['run_id'])
                    folder.mkdir(parents=True,exist_ok=False)
                    (folder/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
                    print(json.dumps({key:report.get(key) for key in ('run_id','source_context','wav','signal','checks','gain_change_before_capture','remote_directory')},indent=2,ensure_ascii=False))
                    print('Report: '+str(folder/'report.json'))
                else:
                    print(json.dumps(event),flush=True)
            code = proc.wait(timeout=20)
        except KeyboardInterrupt:
            proc.terminate()
            proc.wait(timeout=15)
            print('USB test interrupted: it is not the tmux sensor recorder. A partial Pi WAV may remain; inspect before retrying.',file=sys.stderr)
            return 130
        errors.seek(0)
        stderr = errors.read().decode(errors='replace')
        if stderr:
            print(stderr,file=sys.stderr)
    if code:
        return code
    if args.action == 'inspect':
        return 0
    if not report:
        raise RuntimeError('No report returned; inspect Pi test directory before retrying')
    if args.preview and 'preview' in report:
        fetch_preview(report,folder)
    checks = report.get('checks',{})
    if not checks or not all(checks.values()):
        print('ATTENTION: one or more file/signal checks failed. Preserve this run and inspect the report.')
        return 2
    print('Basic file/signal checks passed. Listen and review cooking-sound pickup before acceptance.')
    return 0

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print('USB microphone test failed: '+str(exc),file=sys.stderr)
        raise SystemExit(1)
