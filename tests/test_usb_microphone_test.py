import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('usb_microphone_test', ROOT/'scripts/ops/usb_microphone_test.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
RUN = 'rode_20260906T150000123456Z_robot_idle'


class UsbMicrophoneTests(unittest.TestCase):
    def test_bounded_duration_and_gain(self):
        for bad in ('0', '-1', '181'):
            with self.assertRaises(Exception):
                probe.seconds_value(bad)
        for bad in ('-1', '25'):
            with self.assertRaises(Exception):
                probe.gain_value(bad)
        self.assertEqual(probe.gain_value('0'), 0)
        self.assertEqual(probe.seconds_value('180'), 180)

    def test_reject_path_and_shell_labels(self):
        for bad in ('../other', 'x;shutdown', 'x/y', ''):
            with self.assertRaises(Exception):
                probe.label_value(bad)
        with self.assertRaises(ValueError):
            probe.valid_run_id('../other')

    def test_notes_are_python_data_not_executable_source(self):
        notes = "Pot 25 cm; 'quotes'\n$(command) `literal` ; ventilation: on"
        args = probe.parser().parse_args(['record','--label','robot_idle','--notes',notes,'--gain-db','0'])
        captured = {}
        with patch.object(probe, 'PROBE_SOURCE', 'def capture(**kwargs):\n    received.update(kwargs)\n'):
            exec(probe.record_program(args), {'received':captured})
        self.assertEqual(captured['NOTES'], notes)
        self.assertEqual(captured['GAIN_DB'], 0)

    def test_preview_cannot_fetch_unrelated_remote_file(self):
        report = {'run_id':RUN, 'preview':{'path':'/etc/shadow'}}
        with tempfile.TemporaryDirectory() as folder, patch.object(probe.subprocess, 'run') as command:
            with self.assertRaises(ValueError):
                probe.fetch_preview(report, Path(folder))
            command.assert_not_called()

    def test_preview_hash_failure_preserves_partial(self):
        report = {'run_id':RUN, 'preview':{'path':'/home/valle/Documents/cooking_arm/logs/microphone_tests/'+RUN+'/rode_listen_16bit.wav','sha256':'wrong','bytes':3}}
        def copy(args, **kwargs):
            Path(args[-1]).write_bytes(b'bad')
        with tempfile.TemporaryDirectory() as folder, patch.object(probe.subprocess, 'run', side_effect=copy):
            with self.assertRaises(RuntimeError):
                probe.fetch_preview(report, Path(folder))
            self.assertTrue((Path(folder)/'rode_listen_16bit.wav.partial').exists())
            self.assertFalse((Path(folder)/'rode_listen_16bit.wav').exists())

    def test_preview_never_overwrites_existing_file(self):
        report = {'run_id':RUN, 'preview':{'path':'/home/valle/Documents/cooking_arm/logs/microphone_tests/'+RUN+'/rode_listen_16bit.wav'}}
        with tempfile.TemporaryDirectory() as folder, patch.object(probe.subprocess, 'run') as command:
            original = Path(folder)/'rode_listen_16bit.wav'
            original.write_bytes(b'original')
            with self.assertRaises(RuntimeError):
                probe.fetch_preview(report, Path(folder))
            command.assert_not_called()
            self.assertEqual(original.read_bytes(), b'original')

    def test_clipping_returns_attention_even_when_capture_exits_zero(self):
        report = {'run_id':RUN, 'checks':{'exit_zero':True,'no_near_full_scale_samples':False}}
        class Process:
            stdin = io.BytesIO()
            stdout = [json.dumps({'event':'report','report':report}).encode()]
            def wait(self, timeout):
                return 0
        with tempfile.TemporaryDirectory() as folder, patch.object(probe, 'ROOT', Path(folder)), patch.object(probe.subprocess, 'Popen', return_value=Process()), patch('sys.stdout', new_callable=io.StringIO):
            code = probe.main(['record','--label','robot_idle','--notes','fan baseline'])
            self.assertEqual(code, 2)
            self.assertTrue((Path(folder)/'output/operations/diagnostics'/RUN/'report.json').exists())


if __name__ == '__main__':
    unittest.main()
