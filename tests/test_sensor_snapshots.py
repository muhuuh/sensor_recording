import math
import subprocess
import sys
import unittest
from pathlib import Path

from rasp_pi.record_session_pi import format_sensor_snapshot


class SnapshotTests(unittest.TestCase):
    def snapshot(self, values=None, seen=None):
        return format_sensor_snapshot(values or {}, seen or {}, {"scd4x": 12, "bme680": 3},
                                      {"cam": 7, "mlx": 8}, 20_000_000_000, "exited (1) | WAV unavailable")

    def test_values_units_and_zero_are_distinct_from_missing(self):
        s = self.snapshot({"bme680_temp_c": 25.25, "scd4x_co2_ppm": 612,
                           "pms5003_pm2_5_ugm3": 0}, {"bme680": 19_000_000_000})
        self.assertIn("temp=25.2 C", s)
        self.assertIn("CO2=612 ppm", s)
        self.assertIn("PM2.5=0.0 ug/m3", s)
        self.assertIn("PM1=n/a", s)
        self.assertIn("age=1.0s [fresh]", s)

    def test_stopped_sensor_is_marked_stale(self):
        s = self.snapshot({"scd4x_co2_ppm": 612}, {"scd4x": 1_000_000_000})
        self.assertIn("CO2=612 ppm", s)
        self.assertIn("age=19.0s [STALE]", s)
        s = self.snapshot({"scd4x_co2_ppm": 612}, {"scd4x": 15_000_000_000})
        self.assertIn("age=5.0s [fresh]", s)

    def test_missing_nonfinite_and_failed_audio_are_not_success(self):
        s = self.snapshot({"thermal_mean": math.nan, "thermal_max": math.inf})
        self.assertIn("mean=n/a | max=n/a", s)
        self.assertIn("no sample yet", s)
        self.assertIn("exited (1) | WAV unavailable", s)
        self.assertIn("not sound level", s)

    def test_invalid_interval_fails_before_capture(self):
        recorder = Path(__file__).resolve().parents[1] / "rasp_pi/record_session_pi.py"
        for interval in ("-1", "nan", "inf"):
            with self.subTest(interval=interval):
                r = subprocess.run([sys.executable, str(recorder), "--snapshot_interval_s", interval],
                                   capture_output=True, text=True, timeout=15)
                self.assertEqual(r.returncode, 2)
                self.assertIn("must be a finite number >= 0", r.stderr)


if __name__ == "__main__":
    unittest.main()
