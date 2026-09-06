from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import os
import re
import signal
import struct
import subprocess
import time
import traceback
from pathlib import Path
from typing import Optional, Tuple

import numpy as np

# Optional sensor libs (script still runs if some are missing)
try:
    import board
    import busio
except Exception:
    board = None
    busio = None

try:
    import adafruit_bme680
except Exception:
    adafruit_bme680 = None

try:
    import adafruit_scd4x
except Exception:
    adafruit_scd4x = None

try:
    import adafruit_mlx90640
except Exception:
    adafruit_mlx90640 = None

try:
    import serial  # pyserial
except Exception:
    serial = None

# Camera: prefer Picamera2 if installed
try:
    from picamera2 import Picamera2
except Exception:
    Picamera2 = None


def now_ns() -> int:
    return time.time_ns()


def setup_logger(session_dir: Path, level: str) -> logging.Logger:
    logger = logging.getLogger("record_session")
    logger.handlers.clear()
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.propagate = False

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    fh = logging.FileHandler(session_dir / "record.log", encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    return logger


def make_session_dir(out_root: Path) -> Path:
    session_name = time.strftime("session_%Y%m%d_%H%M%S")
    d = out_root / session_name
    d.mkdir(parents=True, exist_ok=False)
    (d / "camera_frames").mkdir(parents=True, exist_ok=True)
    return d


def open_csv(path: Path, header: list[str]) -> Tuple[csv.writer, object]:
    f = path.open("w", newline="", encoding="utf-8")
    w = csv.writer(f)
    w.writerow(header)
    return w, f


def open_jsonl(path: Path, mode: str = "a"):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path.open(mode, encoding="utf-8")


def _finite_or_none(v) -> Optional[float]:
    try:
        x = float(v)
    except Exception:
        return None
    if not math.isfinite(x):
        return None
    return x


def summarize_thermal(arr: np.ndarray) -> dict:
    """
    Lightweight thermal summary aligned with training-era feature names.
    """
    a = np.asarray(arr, dtype=np.float32)
    if a.size == 0:
        return {}
    mean_v = float(np.nanmean(a))
    std_v = float(np.nanstd(a))
    max_v = float(np.nanmax(a))
    p90_v = float(np.nanpercentile(a, 90.0))
    hot_idx = int(np.nanargmax(a))
    h, w = a.shape
    hot_y = float(hot_idx // w)
    hot_x = float(hot_idx % w)
    r0, r1, c0, c1 = 8, 16, 12, 20
    roi = a[r0:r1, c0:c1]
    roi_mean = float(np.nanmean(roi)) if roi.size else mean_v
    roi_std = float(np.nanstd(roi)) if roi.size else std_v
    roi_max = float(np.nanmax(roi)) if roi.size else max_v
    gy, gx = np.gradient(a)
    grad_energy = float(np.nanmean((gx * gx) + (gy * gy)))
    rel_thresh = mean_v + 0.5 * (max_v - mean_v)
    area_rel = float(np.mean(a >= rel_thresh))
    abs_thresh = mean_v + 10.0
    area_abs = float(np.mean(a >= abs_thresh))
    return {
        "thermal_mean": mean_v,
        "thermal_std": std_v,
        "thermal_max": max_v,
        "thermal_p90": p90_v,
        "thermal_hot_temp": max_v,
        "thermal_hot_x": hot_x,
        "thermal_hot_y": hot_y,
        "thermal_roi_mean": roi_mean,
        "thermal_roi_std": roi_std,
        "thermal_roi_max": roi_max,
        "thermal_grad_energy": grad_energy,
        "thermal_area_above_rel_frac": area_rel,
        "thermal_area_above_abs_frac": area_abs,
    }


def format_sensor_snapshot(latest_vals, last_seen_ns, stale_s, counts, snapshot_ns, audio_status):
    """Describe cached readings; never read hardware or treat missing data as zero."""
    def value(key, unit, digits=1):
        val = _finite_or_none(latest_vals.get(key))
        return "n/a" if val is None else f"{val:.{digits}f} {unit}"

    def age(mod):
        seen = last_seen_ns.get(mod)
        if seen is None:
            return "no sample yet (waiting, unavailable or disabled)"
        seconds = max(0.0, (snapshot_ns - seen) / 1e9)
        state = "STALE" if seconds > stale_s.get(mod, 3.0) else "fresh"
        return f"age={seconds:.1f}s [{state}]"

    return "\n".join([
        "LIVE SENSOR SNAPSHOT (latest readings; age is time since last sample)",
        "  BME680  | temp=" + value("bme680_temp_c", "C")
        + " | RH=" + value("bme680_rh_pct", "%")
        + " | pressure=" + value("bme680_pressure_hpa", "hPa")
        + " | gas=" + value("bme680_gas_res_ohm", "ohm", 0) + " | " + age("bme680"),
        "  SCD4x   | CO2=" + value("scd4x_co2_ppm", "ppm", 0)
        + " | temp=" + value("scd4x_temp_c", "C")
        + " | RH=" + value("scd4x_rh_pct", "%") + " | " + age("scd4x"),
        "  PMS5003 | PM1=" + value("pms5003_pm1_0_ugm3", "ug/m3")
        + " | PM2.5=" + value("pms5003_pm2_5_ugm3", "ug/m3")
        + " | PM10=" + value("pms5003_pm10_ugm3", "ug/m3") + " | " + age("pms5003"),
        "  Thermal | mean=" + value("thermal_mean", "C")
        + " | max=" + value("thermal_max", "C")
        + f" | frames={counts.get('mlx', 0)} | " + age("thermal"),
        f"  Camera  | saved JPEGs={counts.get('cam', 0)} | " + age("rgb"),
        "  Audio   | " + audio_status + " (process/file status, not sound level)",
    ])


def scan_i2c(i2c, logger: logging.Logger) -> list[int]:
    devices = []
    try:
        while not i2c.try_lock():
            time.sleep(0.01)
        devices = i2c.scan()
    except Exception as e:
        logger.error("I2C scan failed: %s", e)
    finally:
        try:
            i2c.unlock()
        except Exception:
            pass
    return devices


def init_bme680(i2c, logger: logging.Logger):
    if not (i2c and adafruit_bme680):
        logger.warning("BME680 libs not available (adafruit_bme680=%s)", bool(adafruit_bme680))
        return None, None
    for addr in (0x76, 0x77):
        try:
            s = adafruit_bme680.Adafruit_BME680_I2C(i2c, address=addr)
            logger.info("BME680 init OK at 0x%02X", addr)
            return s, addr
        except Exception as e:
            logger.warning("BME680 init failed at 0x%02X: %s", addr, e)
    return None, None


def init_scd4x(i2c, logger: logging.Logger):
    if not (i2c and adafruit_scd4x):
        logger.warning("SCD4x libs not available (adafruit_scd4x=%s)", bool(adafruit_scd4x))
        return None
    try:
        s = adafruit_scd4x.SCD4X(i2c)
        s.start_periodic_measurement()
        logger.info("SCD4x init OK (periodic measurement started)")
        return s
    except Exception as e:
        logger.error("SCD4x init failed: %s", e)
        return None


def init_mlx90640(i2c, logger: logging.Logger, refresh_hz: int = 4):
    if not (i2c and adafruit_mlx90640):
        logger.warning("MLX90640 libs not available (adafruit_mlx90640=%s)", bool(adafruit_mlx90640))
        return None
    try:
        mlx = adafruit_mlx90640.MLX90640(i2c)
        if refresh_hz <= 1:
            mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_1_HZ
        elif refresh_hz <= 2:
            mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_2_HZ
        elif refresh_hz <= 4:
            mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_4_HZ
        else:
            mlx.refresh_rate = adafruit_mlx90640.RefreshRate.REFRESH_8_HZ
        # The first read after configuring refresh rate can contain a stale
        # checkerboard subpage. Prime the sensor before saving any frames.
        warmup_frame = [0.0] * (24 * 32)
        for _ in range(2):
            mlx.getFrame(warmup_frame)
        logger.info("MLX90640 warm-up complete (2 frames discarded)")
        logger.info("MLX90640 init OK (refresh=%sHz)", refresh_hz)
        return mlx
    except Exception as e:
        logger.error("MLX90640 init failed: %s", e)
        return None


def init_pms(port: str, baud: int, logger: logging.Logger):
    if serial is None:
        logger.warning("pyserial not installed; PMS disabled")
        return None
    try:
        ser = serial.Serial(port, baud, timeout=0.2)
        logger.info("PMS init OK: %s @ %d", port, baud)
        return ser
    except Exception as e:
        logger.error("PMS init failed (%s @ %d): %s", port, baud, e)
        return None


def pms_read_frame(ser):
    header = ser.read(2)
    while header != b"BM":
        b = ser.read(1)
        if not b:
            return None
        header = header[1:] + b

    frame = header + ser.read(30)
    if len(frame) != 32:
        return None

    try:
        data = struct.unpack(">HHHHHHHHHHHHHH", frame[4:32])
        pm1_cf1, pm25_cf1, pm10_cf1 = data[0], data[1], data[2]
        pm1, pm25, pm10 = data[3], data[4], data[5]
        return pm1, pm25, pm10, pm1_cf1, pm25_cf1, pm10_cf1
    except Exception:
        return None


def resolve_audio_devices(asound_root=Path('/proc/asound')):
    """Identify both physical microphones, independent of ALSA card numbers."""
    found = {}
    for card in asound_root.glob('card[0-9]*'):
        ident = (card / 'id').read_text().strip()
        usb = (card / 'usbid').read_text().strip() if (card / 'usbid').exists() else None
        if ident == 'sndrpigooglevoi':
            key, model = 'audio', 'SPH0645 I2S / Google voiceHAT'
        elif usb == '19f7:001c':
            stream = (card / 'stream0').read_text()
            if 'VideoMic GO II' not in stream:
                raise RuntimeError('RODE USB product identity mismatch')
            key, model = 'audio_usb', 'RODE VideoMic GO II'
        else:
            continue
        if key in found:
            raise RuntimeError('Multiple devices match ' + key + '; select the physical setup explicitly')
        status_file = card / 'pcm0c/sub0/status'
        status = status_file.read_text().strip() if status_file.exists() else 'unavailable'
        found[key] = dict(device='hw:CARD=' + ident + ',DEV=0', card_id=ident,
                          model=model, usb_id=usb, capture_status=status)
    missing = {'audio', 'audio_usb'} - set(found)
    if missing:
        raise RuntimeError('Required microphone missing: ' + ', '.join(sorted(missing)))
    return found


def start_audio_arecord(out_wav: Path, seconds: int, device: str, rate: int, fmt: str, channels: int, logger: logging.Logger, stderr=None):
    cmd = ["arecord", "-D", device, f"-c{int(channels)}", "-r", str(rate), "-f", fmt, "-t", "wav"]
    if seconds > 0:
        cmd += ["-d", str(seconds)]
    cmd += [str(out_wav)]
    logger.info("Starting audio: %s", " ".join(cmd))
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=stderr or subprocess.DEVNULL)


class AudioRecordings:
    """Own and finalize only this session's independent audio subprocesses."""
    def __init__(self, session_dir, logger):
        self.session_dir, self.logger = session_dir, logger
        self.streams = {}

    def start(self, key, seconds, device, rate, fmt, channels, active_channel=0, identity=None):
        meta = dict(audio_start_t_ns=now_ns(), launch_monotonic_ns=time.monotonic_ns(),
                    sample_rate_hz=rate, channels=channels, active_channel=active_channel,
                    sample_format=fmt, device=device, identity=identity,
                    timing_basis='Host process-launch bounds, not hardware first-sample timestamps',
                    synchronization='Independent device clock; no sample alignment or drift correction applied')
        if key == 'audio_usb':
            result = subprocess.run(['amixer', '-c', identity['card_id'], 'contents'],
                                    capture_output=True, text=True, timeout=10)
            meta['mixer_before'] = dict(exit_code=result.returncode, output=result.stdout + result.stderr)
            meta['dsp_state'] = 'Internal pad/HPF/boost not exposed or verified; record commissioning context separately'
        handle = (self.session_dir / (key + '_arecord.log')).open('w')
        stream = dict(meta=meta, handle=handle, proc=None, finalized=False)
        self.streams[key] = stream
        self._save(key)
        try:
            stream['proc'] = start_audio_arecord(self.session_dir / (key + '.wav'), seconds,
                                                device, rate, fmt, channels, self.logger, stderr=handle)
            meta['launch_return_t_ns'] = now_ns()
            self._save(key)
        except BaseException:
            self.close()
            raise

    def _save(self, key):
        (self.session_dir / (key + '_meta.json')).write_text(
            json.dumps(self.streams[key]['meta'], indent=2), encoding='utf-8')

    def check_running(self):
        for key, stream in self.streams.items():
            if stream['proc'] is not None and stream['proc'].poll() is not None:
                raise RuntimeError(key + ' capture exited before session end; inspect its arecord log')

    def status(self):
        parts = []
        for key, stream in self.streams.items():
            proc = stream['proc']
            code = proc.poll() if proc else 'not started'
            state = 'running' if proc and code is None else 'exited (' + str(code) + ')'
            wav = self.session_dir / (key + '.wav')
            size = ('%.2f MiB' % (wav.stat().st_size / 1024**2)) if wav.exists() else 'unavailable'
            parts.append(('I2S' if key == 'audio' else 'RODE USB') + ': ' + state + ' | WAV=' + size)
        return '; '.join(parts) or 'disabled / not started'

    def close(self):
        failures = []
        for key, stream in self.streams.items():
            if stream['finalized']:
                continue
            proc, meta = stream['proc'], stream['meta']
            requested_stop = bool(proc and proc.poll() is None)
            meta['stop_requested_t_ns'] = now_ns() if requested_stop else None
            try:
                if requested_stop:
                    proc.send_signal(signal.SIGINT)
                    proc.wait(timeout=8)
                code = proc.poll() if proc else None
                meta['process_returncode'] = code
                meta['controller_requested_stop'] = requested_stop
                acceptable = code == 0 or (requested_stop and code in (1, -signal.SIGINT))
                if not acceptable:
                    failures.append(key + ': unclean audio exit ' + str(code))
            except Exception as exc:
                failures.append(key + ': audio stop failed: ' + str(exc))
                if proc and proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
            finally:
                stream['handle'].close()
                meta['finalized_t_ns'] = now_ns()
                stream['finalized'] = True
                log = (self.session_dir / (key + '_arecord.log')).read_text(errors='replace')
                meta['capture_errors_logged'] = bool(re.search(r'overrun|xrun|error|failed|suspend', log, re.I))
                if meta['capture_errors_logged']:
                    failures.append(key + ': errors in arecord log')
                self._save(key)
        return failures


class CameraCapture:
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.picam = None

        # Prefer Picamera2 (you already confirmed it imports)
        if Picamera2 is not None:
            try:
                self.picam = Picamera2()
                self.picam.configure(self.picam.create_still_configuration())
                self.picam.start()
                time.sleep(0.5)
                self.logger.info("Camera init OK via Picamera2")
                return
            except Exception as e:
                self.logger.warning("Picamera2 init failed: %s", e)
                self.picam = None

        # Fallback: rpicam-still or libcamera-still (if installed)
        self.logger.warning("Camera fallback will use CLI (rpicam-still/libcamera-still) if available")

    def capture(self, out_jpg: Path, timeout_ms: int = 250) -> bool:
        if self.picam is not None:
            try:
                self.picam.capture_file(str(out_jpg))
                return out_jpg.exists()
            except Exception as e:
                self.logger.warning("Picamera2 capture failed: %s", e)
                return False

        # CLI fallback
        for cmd0 in ("rpicam-still", "libcamera-still"):
            cmd = [cmd0, "-n", "-o", str(out_jpg), "--timeout", str(timeout_ms)]
            try:
                r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if r.returncode == 0 and out_jpg.exists():
                    return True
            except FileNotFoundError:
                continue
            except Exception:
                continue
        return False

    def close(self):
        if self.picam is not None:
            try:
                self.picam.stop()
            except Exception:
                pass
            try:
                self.picam.close()
            except Exception:
                pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out_root", default="~/Documents/cooking_arm/logs")
    p.add_argument("--seconds", type=int, default=60)
    p.add_argument("--log_level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    p.add_argument("--snapshot_interval_s", type=float, default=0.0,
                   help="Print latest sensor values every N seconds at INFO level; 0 disables snapshots.")

    # I2C
    p.add_argument("--i2c_freq", type=int, default=400000)
    p.add_argument("--bme680_hz", type=float, default=1.0)
    p.add_argument("--scd4x_hz", type=float, default=0.2)
    p.add_argument("--mlx_hz", type=float, default=4.0)

    # Camera
    p.add_argument("--enable_camera", action="store_true")
    p.add_argument("--camera_hz", type=float, default=1.0)
    p.add_argument("--camera_timeout_ms", type=int, default=250)

    # Audio
    p.add_argument("--enable_audio", action="store_true")
    # For SPH0645: use hw:2,0 with -c2 for the raw stereo stream (one channel will be silent by design)
    p.add_argument("--arecord_device", default="hw:CARD=sndrpigooglevoi,DEV=0")
    p.add_argument("--audio_rate", type=int, default=48000)
    p.add_argument("--audio_fmt", default="S32_LE")
    p.add_argument("--audio_channels", type=int, default=2)
    # SPH0645: SEL->GND => active_channel=0 ; SEL->3V3 => active_channel=1
    p.add_argument("--audio_active_channel", type=int, default=0)

    p.add_argument("--enable_usb_audio", action="store_true", help="Record the additional RODE USB microphone in audio_usb.wav")
    p.add_argument("--audio_devices_json", action="store_true", help="Inspect identities of both required microphones and exit")

    # PMS5003
    p.add_argument("--enable_pms", action="store_true")
    p.add_argument("--pms_port", default="/dev/ttyUSB0")
    p.add_argument("--pms_baud", type=int, default=9600)
    p.add_argument("--pms_hz", type=float, default=1.0)

    # Optional live stream (runtime bridge)
    p.add_argument(
        "--live_stream_jsonl",
        default="",
        help="Optional path to append live sample JSONL rows for runtime consumption.",
    )
    p.add_argument("--live_stream_hz", type=float, default=1.0)
    p.add_argument(
        "--live_stream_truncate",
        action="store_true",
        help="Truncate live stream file at start (default appends).",
    )

    args = p.parse_args()
    if not math.isfinite(args.snapshot_interval_s) or args.snapshot_interval_s < 0:
        p.error("--snapshot_interval_s must be a finite number >= 0")

    if args.audio_devices_json:
        print(json.dumps(resolve_audio_devices()))
        return
    audio_devices = resolve_audio_devices() if args.enable_usb_audio else {}
    if args.enable_usb_audio:
        for key, identity in audio_devices.items():
            if identity['capture_status'] != 'closed':
                raise RuntimeError(key + ' microphone is busy or unavailable; preserve existing recording')
        if args.enable_audio:
            args.arecord_device = audio_devices['audio']['device']

    out_root = Path(os.path.expanduser(args.out_root))
    out_root.mkdir(parents=True, exist_ok=True)
    session_dir = make_session_dir(out_root)

    logger = setup_logger(session_dir, args.log_level)
    logger.info("=== START SESSION === %s", session_dir)

    start_t = now_ns()
    end_t = None if args.seconds <= 0 else start_t + int(args.seconds * 1e9)

    live_stream_path = None
    live_stream_f = None
    live_stream_period_ns = int(1e9 / float(args.live_stream_hz)) if float(args.live_stream_hz) > 0 else int(1e9)
    next_live_emit_ns = start_t
    if str(args.live_stream_jsonl).strip():
        live_stream_path = Path(os.path.expanduser(str(args.live_stream_jsonl).strip()))
        live_mode = "w" if bool(args.live_stream_truncate) else "a"
        live_stream_f = open_jsonl(live_stream_path, mode=live_mode)
        logger.info(
            "Live stream enabled: %s (hz=%.3f, mode=%s)",
            live_stream_path,
            float(args.live_stream_hz),
            live_mode,
        )

    # Init I2C + scan
    i2c = None
    i2c_devices = []
    if board and busio:
        try:
            i2c = busio.I2C(board.SCL, board.SDA, frequency=args.i2c_freq)
            i2c_devices = scan_i2c(i2c, logger)
            logger.info("I2C scan: %s", [hex(d) for d in i2c_devices])
        except Exception as e:
            logger.error("I2C init failed: %s", e)
            i2c = None
    else:
        logger.warning("board/busio not available; I2C sensors disabled")

    bme, bme_addr = init_bme680(i2c, logger)
    scd = init_scd4x(i2c, logger)
    mlx = init_mlx90640(i2c, logger, refresh_hz=int(round(args.mlx_hz))) if args.mlx_hz else None
    pms = init_pms(args.pms_port, args.pms_baud, logger) if args.enable_pms else None
    cam = CameraCapture(logger) if args.enable_camera else None

    meta = {
        "stream_schema_version": 2,
        "session_start_t_ns": start_t,
        "seconds": args.seconds,
        "snapshot_interval_s": args.snapshot_interval_s,
        "i2c": {"freq": args.i2c_freq, "devices": [hex(d) for d in i2c_devices]},
        "sensors": {
            "bme680": bool(bme),
            "bme680_addr": hex(bme_addr) if bme_addr else None,
            "scd4x": bool(scd),
            "mlx90640": bool(mlx),
            "pms5003": bool(pms),
            "camera": bool(args.enable_camera),
            "audio": bool(args.enable_audio),
            "usb_audio": bool(args.enable_usb_audio),
        },
        "live_stream": {
            "enabled": bool(live_stream_f),
            "path": str(live_stream_path) if live_stream_path else None,
            "hz": float(args.live_stream_hz),
        },
    }
    (session_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    bme_w = bme_f = None
    scd_w = scd_f = None
    pms_w = pms_f = None

    if bme:
        bme_w, bme_f = open_csv(session_dir / "bme680.csv",
                                ["t_ns", "temp_c", "rh_pct", "pressure_hpa", "gas_res_ohm"])
        logger.info("bme680.csv opened")
    if scd:
        scd_w, scd_f = open_csv(session_dir / "scd4x.csv",
                                ["t_ns", "co2_ppm", "temp_c", "rh_pct"])
        logger.info("scd4x.csv opened")
    if pms:
        pms_w, pms_f = open_csv(session_dir / "pms5003.csv",
                                ["t_ns", "pm1_0_ugm3", "pm2_5_ugm3", "pm10_ugm3", "pm1_0_cf1", "pm2_5_cf1", "pm10_cf1"])
        logger.info("pms5003.csv opened")

    audio = AudioRecordings(session_dir, logger)
    try:
        if args.enable_audio:
            audio.start('audio', args.seconds, args.arecord_device, args.audio_rate,
                        args.audio_fmt, args.audio_channels, args.audio_active_channel,
                        audio_devices.get('audio'))
        if args.enable_usb_audio:
            audio.start('audio_usb', args.seconds, audio_devices['audio_usb']['device'],
                        48000, 'S24_3LE', 1, 0, audio_devices['audio_usb'])
    except BaseException:
        audio.close()
        raise

    def period_ns(hz: float):
        return int(1e9 / hz) if hz and hz > 0 else None

    bme_period = period_ns(args.bme680_hz)
    scd_period = period_ns(args.scd4x_hz)
    mlx_period = period_ns(args.mlx_hz)
    cam_period = period_ns(args.camera_hz)
    pms_period = period_ns(args.pms_hz)

    next_bme = next_scd = next_mlx = next_cam = next_pms = start_t
    counts = {"bme": 0, "scd": 0, "mlx": 0, "pms": 0, "cam": 0}
    errs = {"bme": 0, "scd": 0, "mlx": 0, "pms": 0, "cam": 0}
    last_hb = time.time()

    mlx_t, mlx_frames = [], []

    latest_vals: dict[str, float] = {}
    last_seen_ns: dict[str, Optional[int]] = {
        "bme680": None,
        "scd4x": None,
        "pms5003": None,
        "thermal": None,
        "rgb": None,
        "audio": int(start_t) if args.enable_audio else None,
    }
    stale_s = {"bme680": 3.0, "scd4x": 12.0, "pms5003": 3.0, "thermal": 2.0, "rgb": 3.0}

    next_snapshot_at = time.monotonic() + args.snapshot_interval_s
    logger.info("=== RECORDING LOOP START ===")
    try:
        while True:
            t = now_ns()
            if end_t is not None and t >= end_t:
                break

            audio.check_running()

            if bme and bme_w and bme_period and t >= next_bme:
                try:
                    temp_c = float(bme.temperature)
                    rh_pct = float(bme.humidity)
                    pressure_hpa = float(bme.pressure)
                    gas_res_ohm = float(bme.gas)
                    bme_w.writerow([t, temp_c, rh_pct, pressure_hpa, gas_res_ohm])
                    counts["bme"] += 1
                    last_seen_ns["bme680"] = int(t)
                    latest_vals["bme680_temp_c"] = temp_c
                    latest_vals["bme680_rh_pct"] = rh_pct
                    latest_vals["bme680_pressure_hpa"] = pressure_hpa
                    latest_vals["bme680_gas_res_ohm"] = gas_res_ohm
                    if gas_res_ohm > 0:
                        latest_vals["bme680_log_gas_res_ohm"] = float(np.log(gas_res_ohm))
                except Exception as e:
                    errs["bme"] += 1
                    logger.warning("BME read error: %s", e)
                    if logger.level <= logging.DEBUG:
                        logger.debug(traceback.format_exc())
                next_bme += bme_period

            # SCD4x: don't skip if not ready
            if scd and scd_w and scd_period and t >= next_scd:
                try:
                    if scd.data_ready:
                        co2_ppm = int(scd.CO2)
                        temp_c = float(scd.temperature)
                        rh_pct = float(scd.relative_humidity)
                        scd_w.writerow([t, co2_ppm, temp_c, rh_pct])
                        counts["scd"] += 1
                        last_seen_ns["scd4x"] = int(t)
                        latest_vals["scd4x_co2_ppm"] = float(co2_ppm)
                        latest_vals["scd4x_temp_c"] = temp_c
                        latest_vals["scd4x_rh_pct"] = rh_pct
                        next_scd += scd_period
                    else:
                        next_scd = t + int(0.2 * 1e9)
                except Exception as e:
                    errs["scd"] += 1
                    logger.warning("SCD read error: %s", e)
                    if logger.level <= logging.DEBUG:
                        logger.debug(traceback.format_exc())
                    next_scd = t + int(0.5 * 1e9)

            if mlx and mlx_period and t >= next_mlx:
                try:
                    frame = [0.0] * 768
                    mlx.getFrame(frame)
                    arr = np.array(frame, dtype=np.float32).reshape(24, 32)
                    mlx_t.append(t)
                    mlx_frames.append(arr)
                    counts["mlx"] += 1
                    last_seen_ns["thermal"] = int(t)
                    latest_vals.update(summarize_thermal(arr))
                    next_mlx += mlx_period
                except Exception as e:
                    errs["mlx"] += 1
                    if errs["mlx"] <= 3 or errs["mlx"] % 20 == 0:
                        logger.warning("MLX read error (%d): %s", errs["mlx"], e)
                        if logger.level <= logging.DEBUG:
                            logger.debug(traceback.format_exc())
                    next_mlx = t + int(0.25 * 1e9)

            if pms and pms_w and pms_period and t >= next_pms:
                try:
                    out = pms_read_frame(pms)
                    if out:
                        pm1, pm25, pm10, pm1_cf1, pm25_cf1, pm10_cf1 = out
                        pms_w.writerow([t, pm1, pm25, pm10, pm1_cf1, pm25_cf1, pm10_cf1])
                        counts["pms"] += 1
                        last_seen_ns["pms5003"] = int(t)
                        latest_vals["pms5003_pm1_0_ugm3"] = float(pm1)
                        latest_vals["pms5003_pm2_5_ugm3"] = float(pm25)
                        latest_vals["pms5003_pm10_ugm3"] = float(pm10)
                        latest_vals["pms5003_pm1_0_cf1"] = float(pm1_cf1)
                        latest_vals["pms5003_pm2_5_cf1"] = float(pm25_cf1)
                        latest_vals["pms5003_pm10_cf1"] = float(pm10_cf1)
                except Exception as e:
                    errs["pms"] += 1
                    logger.warning("PMS read error: %s", e)
                    if logger.level <= logging.DEBUG:
                        logger.debug(traceback.format_exc())
                next_pms += pms_period

            if cam and cam_period and t >= next_cam:
                try:
                    ts = now_ns()
                    out = session_dir / "camera_frames" / f"frame_{ts}.jpg"
                    ok = cam.capture(out, timeout_ms=args.camera_timeout_ms)
                    if ok:
                        counts["cam"] += 1
                        last_seen_ns["rgb"] = int(t)
                    else:
                        errs["cam"] += 1
                except Exception as e:
                    errs["cam"] += 1
                    logger.warning("Camera error: %s", e)
                    if logger.level <= logging.DEBUG:
                        logger.debug(traceback.format_exc())
                next_cam += cam_period

            if live_stream_f and t >= next_live_emit_ns:
                mono_ns = time.monotonic_ns()
                sample = {
                    "timestamp_ns_wall": int(t),
                    "timestamp_ns_mono": int(mono_ns),
                    "session_id": str(session_dir.name),
                    "source": "record_session_pi",
                }
                for k, v in latest_vals.items():
                    fv = _finite_or_none(v)
                    if fv is not None:
                        sample[k] = float(fv)

                for mod in ("bme680", "scd4x", "pms5003", "thermal", "rgb"):
                    last_t = last_seen_ns.get(mod)
                    if last_t is None:
                        sample[f"{mod}_is_missing"] = 1.0
                        sample[f"{mod}_is_stale"] = 1.0
                        sample[f"dt_since_last_{mod}_s"] = None
                    else:
                        dt_s = max(0.0, (int(t) - int(last_t)) / 1e9)
                        sample[f"{mod}_is_missing"] = 0.0
                        sample[f"{mod}_is_stale"] = 1.0 if dt_s > float(stale_s.get(mod, 3.0)) else 0.0
                        sample[f"dt_since_last_{mod}_s"] = float(dt_s)
                sample["audio_is_missing"] = 0.0 if bool(args.enable_audio) else 1.0

                live_stream_f.write(json.dumps(sample) + "\n")
                if (time.time() - last_hb) >= 5:
                    live_stream_f.flush()
                next_live_emit_ns += int(live_stream_period_ns)

            if time.time() - last_hb >= 5:
                last_hb = time.time()
                logger.info("heartbeat: %s | errs=%s", counts, errs)
                for f in (bme_f, scd_f, pms_f):
                    try:
                        if f:
                            f.flush()
                    except Exception:
                        pass

            if args.snapshot_interval_s > 0 and time.monotonic() >= next_snapshot_at:
                audio_status = audio.status()
                logger.info("%s", format_sensor_snapshot(
                    latest_vals, last_seen_ns, stale_s, counts, now_ns(), audio_status))
                next_snapshot_at = time.monotonic() + args.snapshot_interval_s

            time.sleep(0.002)
    except KeyboardInterrupt:
        logger.info("KeyboardInterrupt received -> stopping session...")
    except Exception:
        logger.exception("Recording failed; preserving the partial session")
        raise
    finally:
        logger.info("=== RECORDING LOOP END ===")
        audio_failures = audio.close()
        for failure in audio_failures:
            logger.error("%s", failure)

        for f in (bme_f, scd_f, pms_f):
            try:
                if f:
                    f.close()
            except Exception:
                pass
        try:
            if live_stream_f:
                live_stream_f.flush()
                live_stream_f.close()
        except Exception:
            pass

        if mlx_t and mlx_frames:
            np.savez_compressed(session_dir / "mlx90640.npz",
                                t_ns=np.array(mlx_t, dtype=np.int64),
                                frames=np.stack(mlx_frames).astype(np.float32))
            logger.info("mlx90640.npz written (frames=%d)", len(mlx_t))
        else:
            logger.warning("mlx90640.npz not written (no frames captured)")

        if cam:
            cam.close()

        if pms:
            try:
                pms.close()
            except Exception:
                pass

    logger.info("SUMMARY counts=%s errs=%s", counts, errs)
    if audio_failures:
        raise RuntimeError("Audio did not finalize cleanly: " + "; ".join(audio_failures))
    print(f"recorded raw session: {session_dir}")


if __name__ == "__main__":
    main()
