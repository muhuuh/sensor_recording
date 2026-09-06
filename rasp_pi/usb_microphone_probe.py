"""Standalone RODE diagnostic payload, sent over SSH by usb_microphone_test.py."""

def capture(SECONDS, LABEL, NOTES, GAIN_DB):

    import datetime, hashlib, json, pathlib, re, subprocess, time, wave
    import numpy as np
    def command(args):
        p = subprocess.run(args, capture_output=True, text=True, timeout=20)
        return {"args": args, "exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    def read(path):
        return pathlib.Path(path).read_text()
    cards = read("/proc/asound/cards")
    matches = []
    for p in pathlib.Path("/proc/asound").glob("card[0-9]*"):
        if (p / "usbid").exists() and (p / "usbid").read_text().strip() == "19f7:001c":
            matches.append(p)
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one RODE USB microphone")
    card = matches[0]
    card_id = read(card / "id").strip()
    stream = read(card / "stream0")
    if "VideoMic GO II" not in stream or "closed" not in read(card / "pcm0c/sub0/status"):
        raise RuntimeError("RODE identity not confirmed or capture already open")
    for p in pathlib.Path("/proc").glob("[0-9]*/cmdline"):
        try:
            raw = p.read_bytes().replace(b"\x00", b" ").decode(errors="replace")
            if "record_session_pi.py" in raw:
                raise RuntimeError("Sensor recording active; standalone capture deferred")
        except (OSError, PermissionError):
            pass
    gain_before = command(["amixer", "-c", card_id, "cget", "name=Mic Capture Volume"])
    gain_change = None
    if GAIN_DB is not None:
        if gain_before["exit_code"] != 0 or "min=0,max=24" not in gain_before["stdout"]:
            raise RuntimeError("Unexpected RODE capture gain control; inspect before changing")
        gain_change = command(["amixer", "-c", card_id, "cset", "name=Mic Capture Volume", str(GAIN_DB)])
        if gain_change["exit_code"] != 0 or (": values=" + str(GAIN_DB) + "\n") not in gain_change["stdout"]:
            raise RuntimeError("RODE gain change did not verify")
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run_id = "rode_" + stamp + "_" + LABEL
    folder = pathlib.Path("/home/valle/Documents/cooking_arm/logs/microphone_tests") / run_id
    folder.mkdir(parents=True, exist_ok=False)
    wav_path = folder / "rode_raw_24bit.wav"
    report = {"run_id": run_id, "label": LABEL, "source_context": NOTES, "requested_seconds": SECONDS, "device": "hw:CARD=" + card_id + ",DEV=0", "usb_id": "19f7:001c", "cards_before": cards, "stream_before": stream, "mixer_before": command(["amixer", "-c", card_id, "contents"]), "power_before": command(["vcgencmd", "get_throttled"]), "remote_directory": str(folder)}
    kernel_before = command(["dmesg", "--time-format", "iso"])
    cmd = ["arecord", "-D", report["device"], "-c", "1", "-r", "48000", "-f", "S24_3LE", "-t", "wav", "-d", str(SECONDS), "--dump-hw-params", str(wav_path)]
    report["gain_before_request"] = gain_before
    report["gain_change_before_capture"] = gain_change
    report["device_dsp_state"] = "Pad, HPF and HF boost not exposed/verified by this helper; record human app inspection in notes"
    report["capture_command"] = cmd
    report["started_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    print(json.dumps({"event": "recording_started", "run_id": run_id, "seconds": SECONDS, "device": report["device"]}), flush=True)
    start = time.monotonic()
    snapshots = []
    with (folder / "arecord.stderr.log").open("w") as err:
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=err)
        next_snapshot = 10
        while proc.poll() is None:
            time.sleep(0.25)
            elapsed = time.monotonic() - start
            if elapsed >= next_snapshot:
                snapshot = {"elapsed_seconds": round(elapsed, 3), "file_bytes": wav_path.stat().st_size if wav_path.exists() else 0, "capture_status": read(card / "pcm0c/sub0/status")}
                snapshots.append(snapshot)
                print(json.dumps({"event": "recording_progress", "elapsed_seconds": snapshot["elapsed_seconds"], "file_bytes": snapshot["file_bytes"]}), flush=True)
                next_snapshot += 10
            if elapsed > SECONDS + 15:
                proc.terminate()
                proc.wait(timeout=10)
                raise RuntimeError("Bounded RODE capture exceeded timeout")
    report["capture_exit_code"] = proc.returncode
    report["wall_seconds"] = time.monotonic() - start
    report["snapshots"] = snapshots
    report["capture_stderr"] = read(folder / "arecord.stderr.log")
    report["stream_after"] = read(card / "stream0")
    report["capture_status_after"] = read(card / "pcm0c/sub0/status")
    report["mixer_after"] = command(["amixer", "-c", card_id, "contents"])
    report["power_after"] = command(["vcgencmd", "get_throttled"])
    kernel_after = command(["dmesg", "--time-format", "iso"])
    old_lines = set(kernel_before["stdout"].splitlines())
    new_lines = [line for line in kernel_after["stdout"].splitlines() if line not in old_lines]
    report["kernel_log_access"] = {"before_exit": kernel_before["exit_code"], "after_exit": kernel_after["exit_code"], "stderr": kernel_after["stderr"]}
    report["new_audio_usb_power_kernel_lines"] = [line for line in new_lines if re.search(r"usb|snd|audio|under.?voltage|throttl|xrun", line, re.I)]
    if proc.returncode != 0:
        (folder / "report.json").write_text(json.dumps(report, indent=2))
        print(json.dumps({"event": "report", "report": report}), flush=True)
        raise SystemExit(1)
    with wave.open(str(wav_path), "rb") as w:
        report["wav"] = {"channels": w.getnchannels(), "sample_width_bytes": w.getsampwidth(), "sample_rate_hz": w.getframerate(), "frames": w.getnframes(), "duration_seconds": w.getnframes() / w.getframerate(), "compression": w.getcomptype()}
        raw = w.readframes(w.getnframes())
    if report["wav"]["sample_width_bytes"] != 3 or report["wav"]["channels"] != 1:
        raise RuntimeError("Unexpected WAV format")
    b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
    samples = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    samples = (samples ^ 0x800000) - 0x800000
    x = samples.astype(np.float64) / 8388608.0
    def db(value):
        return float(20 * np.log10(value)) if value > 0 else None
    def metrics(v):
        return {"peak_dbfs": db(np.max(np.abs(v))), "rms_dbfs": db(np.sqrt(np.mean(v * v))), "dc_offset": float(np.mean(v)), "near_full_scale_samples": int(np.count_nonzero(np.abs(v) >= 0.999)), "zero_samples": int(np.count_nonzero(v == 0))}
    report["signal"] = metrics(x)
    mask = np.r_[False, samples == 0, False]
    edges = np.flatnonzero(mask[1:] != mask[:-1])
    report["signal"]["longest_exact_zero_run_samples"] = int(np.max(edges[1::2] - edges[::2])) if len(edges) else 0
    report["signal"]["positive_full_scale_samples"] = int(np.count_nonzero(samples == 8388607))
    report["signal"]["negative_full_scale_samples"] = int(np.count_nonzero(samples == -8388608))
    report["one_second_levels"] = [{"start_seconds": i / 48000, **metrics(x[i:i + 48000])} for i in range(0, len(x), 48000)]
    preview = folder / "rode_listen_16bit.wav"
    pcm16 = np.clip(np.rint(x * 32768), -32768, 32767).astype("<i2")
    with wave.open(str(preview), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(pcm16.tobytes())
    report["preview"] = {"path": str(preview), "description": "Full length 16-bit mono listening conversion; original amplitude retained, no normalization or filtering", "bytes": preview.stat().st_size, "sha256": hashlib.sha256(preview.read_bytes()).hexdigest()}
    report["raw"] = {"path": str(wav_path), "bytes": wav_path.stat().st_size, "sha256": hashlib.sha256(wav_path.read_bytes()).hexdigest()}
    errors = bool(re.search(r"overrun|xrun|error|suspend|failed", report["capture_stderr"], re.I))
    report["checks"] = {"exit_zero": proc.returncode == 0, "expected_format": report["wav"]["sample_rate_hz"] == 48000 and report["wav"]["sample_width_bytes"] == 3 and report["wav"]["channels"] == 1, "exact_requested_frames": report["wav"]["frames"] == SECONDS * 48000, "no_capture_errors_logged": not errors, "nonzero_signal": bool(np.any(samples != 0)), "no_near_full_scale_samples": report["signal"]["near_full_scale_samples"] == 0, "no_zero_run_over_10ms": report["signal"]["longest_exact_zero_run_samples"] < 480, "capture_closed_after": "closed" in report["capture_status_after"], "mixer_unchanged": report["mixer_before"] == report["mixer_after"]}
    report["limitations"] = ["Signal metrics do not establish acoustic quality, calibration or reliable cooking-source pickup.", "Source context is operator supplied; exact event timing is not automatically verified.", "No simultaneous I2S/full-rig load test and no integration performed.", "An explicit gain request changes only RODE input gain before capture; DSP/persistence are not controlled or verified."]
    (folder / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({"event": "report", "report": report}), flush=True)


def inspect_device():

    import json, pathlib, subprocess
    def command(args):
        p = subprocess.run(args, capture_output=True, text=True, timeout=20)
        return {"exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    matches = [p for p in pathlib.Path('/proc/asound').glob('card[0-9]*') if (p/'usbid').exists() and (p/'usbid').read_text().strip() == '19f7:001c']
    if len(matches) != 1:
        raise RuntimeError('Expected exactly one RODE USB microphone')
    card = matches[0]
    stream = (card/'stream0').read_text()
    if 'VideoMic GO II' not in stream:
        raise RuntimeError('USB model not confirmed')
    card_id = (card/'id').read_text().strip()
    print(json.dumps({"event":"inspection", "report":{"usb_id":"19f7:001c","device":"hw:CARD="+card_id+",DEV=0","stream":stream,"capture_status":(card/'pcm0c/sub0/status').read_text(),"cards":(pathlib.Path('/proc/asound/cards')).read_text(),"mixer":command(['amixer','-c',card_id,'contents']),"power":command(['vcgencmd','get_throttled']),"dsp_state":"Pad/HPF/HF boost not exposed or verified; inspect with RODE app if needed"}}))
