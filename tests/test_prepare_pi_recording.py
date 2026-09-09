import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/ops'))
import prepare_pi_recording as prep
import check_rig_capture as checker


def good_streams():
    streams={key:dict(status='pass',max_gap_s=2) for key in ('bme680.csv','scd4x.csv','pms5003.csv','thermal','camera','audio','audio_usb')}
    streams['bme680.csv']['ranges']={'temp_c':[20,21],'rh_pct':[40,41],'pressure_hpa':[999,1000],'gas_res_ohm':[1000,2000]}
    streams['scd4x.csv']['ranges']={'temp_c':[20,21],'rh_pct':[40,41],'co2_ppm':[500,510]}
    streams['pms5003.csv']['ranges']={key:[0,0] for key in ('pm1_0_ugm3','pm2_5_ugm3','pm10_ugm3','pm1_0_cf1','pm2_5_cf1','pm10_cf1')}
    streams['thermal']['range_c']=[20,35]
    return streams


class ReadinessChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.raw=Path(self.temp.name)
        self.counts={key:20 for key in ('bme','scd','mlx','pms','cam')}
        self.errors={key:0 for key in self.counts}
        self.log()

    def tearDown(self):
        self.temp.cleanup()

    def log(self,extra=''):
        (self.raw/'record.log').write_text('LIVE SENSOR SNAPSHOT\nSUMMARY counts='+repr(self.counts)+' errs='+repr(self.errors)+'\n'+extra)

    def test_zero_particles_and_stable_values_are_valid(self):
        self.assertEqual(checker.preparation_checks(self.raw,good_streams(),30),[])

    def test_missing_nonfinite_and_impossible_values_are_rejected(self):
        for field,value in [('co2_ppm',[0,0]),('co2_ppm',[np.nan,510]),('rh_pct',[40,150]),('temp_c',None)]:
            with self.subTest(field=field,value=value):
                streams=good_streams();streams['scd4x.csv']['ranges'][field]=value
                self.assertTrue(checker.preparation_checks(self.raw,streams,30))

    def test_empty_errored_or_stale_stream_is_not_ready(self):
        for key,change in [('thermal',{'status':'fail'}),('scd4x.csv',{'max_gap_s':15})]:
            streams=good_streams();streams[key].update(change)
            self.assertTrue(checker.preparation_checks(self.raw,streams,30))
        self.counts['scd']=0;self.errors['pms']=1;self.log()
        problems=checker.preparation_checks(self.raw,good_streams(),30)
        self.assertIn('Empty recorded stream: scd',problems)
        self.assertIn('Sensor read errors: pms',problems)

    def test_log_completion_and_errors_are_checked(self):
        (self.raw/'record.log').write_text('started only')
        self.assertTrue(checker.preparation_checks(self.raw,good_streams(),30))
        self.log('2026 | ERROR | sensor failed')
        self.assertIn('Recorder error/traceback in log',checker.preparation_checks(self.raw,good_streams(),30))


class PreparationGuards(unittest.TestCase):
    def test_boot_reconnect_after_old_one_minute_limit_is_accepted(self):
        state={'idle':True}
        with mock.patch.object(prep,'pi_prepare',side_effect=[RuntimeError('connect timed out'),state]), mock.patch.object(prep.time,'monotonic',side_effect=[0,75,75,75]), mock.patch.object(prep.time,'sleep'):
            self.assertEqual(prep.wait_network(),state)

    def test_boot_wait_still_times_out_and_preserves_active_capture(self):
        with mock.patch.object(prep,'pi_prepare',side_effect=RuntimeError('connect timed out')), mock.patch.object(prep.time,'monotonic',side_effect=[0,300]):
            with self.assertRaisesRegex(RuntimeError,'expired after 300'):
                prep.wait_network()
        with mock.patch.object(prep,'pi_prepare',return_value={'idle':False,'idle_error':'recorder active'}), mock.patch.object(prep.time,'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'EXISTING_CAPTURE'):
                prep.wait_network()
            sleep.assert_not_called()

    def test_authentication_failure_does_not_wait_for_boot(self):
        with mock.patch.object(prep,'pi_prepare',side_effect=RuntimeError('Permission denied (publickey)')), mock.patch.object(prep.time,'sleep') as sleep:
            with self.assertRaisesRegex(RuntimeError,'Permission denied'):
                prep.wait_network()
            sleep.assert_not_called()

    def test_hotspot_clients_are_refreshed_after_boot_before_switching(self):
        state=dict(idle=True,ssid='CookingRig',connection='CookingRig-laptop',mac='aa:bb',ipv4=['192.168.137.7'])
        empty=dict(Ssid='CookingRig',State='On',ClientDevices=[])
        joined=dict(Ssid='CookingRig',State='On',ClientDevices=[dict(Mac='aa:bb',Addresses=['192.168.137.7'])])
        with mock.patch.object(prep,'hotspot',side_effect=[empty,joined,joined]), mock.patch.object(prep.subprocess,'run',return_value=mock.Mock(returncode=0,stdout=b'{"BackendState":"Running"}')), mock.patch.object(prep,'wait_network',return_value=state), mock.patch.object(prep,'pi_prepare') as remote:
            self.assertEqual(prep.ensure_network()['pi'],state)
            remote.assert_not_called()

    def test_hotspot_requires_actual_pi_client_match(self):
        state=dict(ssid='CookingRig',connection='CookingRig-laptop',mac='aa:bb:cc:dd:ee:ff',ipv4=['192.168.137.7'])
        ap=dict(Ssid='CookingRig',State='On',ClientDevices=[dict(Mac='AA-BB-CC-DD-EE-FF',Addresses=['192.168.137.7'])])
        self.assertTrue(prep.on_laptop_hotspot(state,ap))
        ap['ClientDevices'][0]['Mac']='00:00:00:00:00:01'
        self.assertFalse(prep.on_laptop_hotspot(state,ap))
        ap['ClientDevices']=[]
        self.assertFalse(prep.on_laptop_hotspot(state,ap))

    def test_wrong_run_or_missing_stream_cannot_pass(self):
        value=dict(run_id='mine',validator_exit=0,report=dict(status='pass',streams=good_streams()))
        prep.validate_result(value,'mine')
        with self.assertRaises(RuntimeError):prep.validate_result(value,'other')
        del value['report']['streams']['audio']
        with self.assertRaises(RuntimeError):prep.validate_result(value,'mine')

    def test_existing_capture_prevents_test_and_terminal(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(prep,'ensure_network',side_effect=RuntimeError('EXISTING_CAPTURE')), mock.patch.object(prep.rig,'remote') as remote, mock.patch.object(prep,'open_terminal') as terminal:
            with self.assertRaises(RuntimeError):prep.prepare(Path(tmp)/'attempt')
            remote.assert_not_called();terminal.assert_not_called()

    def test_failed_validation_does_not_fetch_start_experiment_or_open_terminal(self):
        def remote(action,**kw):
            if action=='check':return dict(issues=[],capture_pids=[])
            if action=='start':
                self.assertEqual(kw['seconds'],30);self.assertEqual(kw['snapshot_interval_s'],10)
                return dict(run_id='mine')
            if action=='watch':return True
            if action=='status':return dict(finished=True,result={'exit_code':0})
            self.fail('Unexpected action: '+action)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(prep,'ensure_network',return_value={}), mock.patch.object(prep.rig,'remote',side_effect=remote), mock.patch.object(prep,'pi_prepare',return_value=dict(run_id='mine',validator_exit=1,report={'status':'fail'})), mock.patch.object(prep,'open_terminal') as terminal:
            out=Path(tmp)/'attempt'
            with self.assertRaises(RuntimeError):prep.prepare(out)
            terminal.assert_not_called()
            self.assertEqual(json.loads((out/'preparation.json').read_text())['status'],'failed')


if __name__=='__main__':unittest.main()
