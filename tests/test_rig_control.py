import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/ops'))
import rig_control

# fcntl is Linux-only; the tests below exercise filesystem guards without locking.
spec = importlib.util.spec_from_file_location('remote_control_test', ROOT / 'rasp_pi/rig_remote_control.py')
backend = importlib.util.module_from_spec(spec)
with mock.patch.dict(sys.modules, {'fcntl': types.SimpleNamespace()}):
    spec.loader.exec_module(backend)


class ControllerGuards(unittest.TestCase):
    def test_rode_gain_rejects_active_capture_before_mixer_access(self):
        with mock.patch.object(backend, 'require_idle', side_effect=RuntimeError('capture active')), mock.patch.object(backend.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'capture active'):
                backend.rode_gain(0)
            run.assert_not_called()

    def test_rode_gain_range_and_readback(self):
        def control(value):
            return types.SimpleNamespace(returncode=0, stdout='min=0,max=24\n: values='+str(value)+'\n| dBminmax-min=0.00dB,max=24.00dB\n', stderr='')
        for value in (-20, 25, True, 1.5):
            with self.assertRaises(ValueError):
                backend.rode_gain(value)
        device={'audio_usb': {'card_id':'II','capture_status':'closed'}}
        with mock.patch.object(backend, 'require_idle'), mock.patch.object(backend, 'audio_devices', return_value=device), mock.patch.object(backend.subprocess, 'run', side_effect=[control(12),control(0),control(0)]) as run:
            self.assertEqual(backend.rode_gain(0)['actual_db'], 0)
            self.assertIn('0', run.call_args_list[1].args[0])
        with mock.patch.object(backend, 'require_idle'), mock.patch.object(backend, 'audio_devices', return_value=device), mock.patch.object(backend.subprocess, 'run', side_effect=[control(12),control(0),control(24)]):
            with self.assertRaisesRegex(RuntimeError, 'readback'):
                backend.rode_gain(0)

    def test_start_refuses_to_launch_when_requested_gain_cannot_be_verified(self):
        device={key:{'device':key,'capture_status':'closed'} for key in ('audio','audio_usb')}
        help_result=types.SimpleNamespace(returncode=0,stdout='--enable_usb_audio',stderr='')
        with mock.patch.object(backend,'require_idle'), mock.patch.object(backend.shutil,'which',return_value='tmux'), mock.patch.object(backend,'audio_devices',return_value=device), mock.patch.object(backend.subprocess,'run',return_value=help_result) as run, mock.patch.object(backend,'rode_gain',side_effect=RuntimeError('readback mismatch')):
            with self.assertRaisesRegex(RuntimeError,'readback'):
                backend.start(dict(seconds=30,snapshot_interval_s=10,rode_gain_db=0))
            self.assertEqual(run.call_count,1)

    def test_validation_is_pinned_and_does_not_fetch_or_start(self):
        import prepare_pi_recording as prep
        value=dict(run_id='rig_test',validator_exit=0,report={'streams':{'audio_usb':{'peak_dbfs':-2}}})
        state=dict(run={'run_id':'rig_test'},finished=True,result={'exit_code':0})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(rig_control,'ROOT',Path(tmp)), mock.patch.object(rig_control,'remote',return_value=state) as remote, mock.patch.object(prep,'pi_prepare',return_value=value) as validate, mock.patch.object(prep,'validate_result'), mock.patch('builtins.print'):
            (Path(tmp)/'scripts/ops').mkdir(parents=True)
            (Path(tmp)/'scripts/ops/check_rig_capture.py').write_text('# checker')
            self.assertEqual(rig_control.validate_on_pi('rig_test'),2)
            remote.assert_called_once_with('status',run_id='rig_test')
            self.assertEqual(validate.call_args.kwargs['run_id'],'rig_test')
            self.assertTrue((Path(tmp)/'output/operations/control/rig_test/validation_on_pi.json').exists())

    def test_standard_timed_and_manual_starts_include_both_microphones(self):
        devices = {key:dict(device=device, capture_status='closed') for key, device in (
            ('audio', 'hw:CARD=sndrpigooglevoi,DEV=0'), ('audio_usb', 'hw:CARD=II,DEV=0'))}
        result = types.SimpleNamespace(returncode=0, stdout='--enable_usb_audio --snapshot_interval_s', stderr='')
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(backend, 'CONTROL', Path(tmp)), \
             mock.patch.object(backend, 'require_idle'), mock.patch.object(backend, 'audio_devices', return_value=devices), \
             mock.patch.object(backend.shutil, 'which', return_value='/usr/bin/tmux'), \
             mock.patch.object(backend.subprocess, 'run', return_value=result):
            for seconds in (0, 30):
                state = backend.start(dict(seconds=seconds, snapshot_interval_s=10))
                self.assertIn('--enable_audio', state['command'])
                self.assertIn('--enable_usb_audio', state['command'])
                self.assertIn('hw:CARD=sndrpigooglevoi,DEV=0', state['command'])
                self.assertEqual(len(state['expected_streams']), 7)

    def test_download_requires_successful_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, 'unfinished'):
                backend.completed(p)
            (p / 'result.json').write_text(json.dumps({'exit_code': 1}))
            with self.assertRaisesRegex(RuntimeError, 'failed'):
                backend.completed(p)

    def test_completed_session_must_stay_in_expected_log_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'result.json').write_text(json.dumps({'exit_code': 0}))
            (p / 'console.log').write_text('recorded raw session: /unexpected/session_20260906_000000')
            with self.assertRaisesRegex(RuntimeError, 'Unexpected recording path'):
                backend.completed(p)

    def test_run_id_cannot_escape_control_directory(self):
        with self.assertRaisesRegex(ValueError, 'Invalid run ID'):
            backend.run_dir({'run_id': '../another-recording'})

    def test_pid_reuse_or_different_command_cannot_be_signalled(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = Path(tmp)
            command = ['/venv/python', '-u', '/rig/record_session_pi.py']
            (proc / 'cmdline').write_bytes(('\0'.join(command) + '\0').encode())
            (proc / 'stat').write_text('123 (python) ' + ' '.join(['S'] + ['0'] * 18 + ['777']))
            backend.validate_recorder_process(proc, command, '777')
            with self.assertRaisesRegex(RuntimeError, 'refusing to signal'):
                backend.validate_recorder_process(proc, command, '778')
            with self.assertRaisesRegex(RuntimeError, 'refusing to signal'):
                backend.validate_recorder_process(proc, ['/different/program'], '777')

    def test_full_copy_check_detects_changed_and_extra_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); (p / 'a.csv').write_bytes(b'a,b\n1,2\n')
            manifest = {'a.csv': {'bytes': 8, 'sha256': backend.digest(p / 'a.csv')}}
            self.assertEqual(rig_control.verify_copy(p, manifest)['file_count'], 1)
            (p / 'extra').write_text('extra')
            with self.assertRaisesRegex(RuntimeError, 'verification failed'):
                rig_control.verify_copy(p, manifest)

    def test_fetch_checks_raw_data_without_old_preprocessing_dependency(self):
        self._fetch_check(0)

    def test_fetch_reports_raw_validation_failure_after_preserving_copy(self):
        self._fetch_check(2)

    def _fetch_check(self, validation_exit):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = 'session_20260906_000000'
            run_id = 'rig_20260906_000000_abcdef12'
            dest = root / 'raw_logs/pi_sessions' / name
            dest.mkdir(parents=True)
            (dest / 'bme680.csv').write_bytes(b'a,b\n1,2\n')
            manifest = {'session_name': name, 'run_id': run_id,
                        'files': {'bme680.csv': {'bytes': 8, 'sha256': backend.digest(dest / 'bme680.csv')}}}
            validation = types.SimpleNamespace(returncode=validation_exit, stderr=b'',
                stdout=json.dumps({'status': 'pass' if validation_exit == 0 else 'needs_review', 'streams': {}}).encode())
            with mock.patch.object(rig_control, 'ROOT', root), \
                 mock.patch.object(rig_control, 'remote', return_value=manifest), \
                 mock.patch.object(rig_control.subprocess, 'run', return_value=validation) as runner:
                if validation_exit:
                    with self.assertRaisesRegex(RuntimeError, 'validation requires attention'):
                        rig_control.fetch(run_id)
                else:
                    self.assertEqual(rig_control.fetch(run_id), dest)
            # The existing copy is hash checked; exactly one local raw checker runs.
            runner.assert_called_once()
            self.assertEqual(Path(runner.call_args.args[0][1]), root / 'scripts/ops/check_rig_capture.py')
            self.assertTrue((dest / 'bme680.csv').exists())
            result = json.loads((root / 'output/operations/control' / run_id / 'controller_result.json').read_text())
            self.assertEqual(result['transfer']['status'], 'pass')
            self.assertEqual(result['raw_check_exit'], validation_exit)

    def test_watcher_interrupt_only_terminates_viewer(self):
        proc = mock.Mock()
        proc.wait.side_effect = [KeyboardInterrupt, 0]
        proc.poll.return_value = None
        with mock.patch.object(rig_control.subprocess, 'Popen', return_value=proc):
            self.assertFalse(rig_control.remote('watch', stream=True))
        proc.terminate.assert_called_once()
        program = proc.stdin.write.call_args.args[0].decode()
        self.assertIn("'action': 'watch'", program)


if __name__ == '__main__':
    unittest.main()
