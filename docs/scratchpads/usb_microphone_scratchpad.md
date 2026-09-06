# USB microphone and all-sensor recording scratchpad

Updated: 2026-09-06
Status: seven-stream integration verified at home; onsite robot acoustic acceptance pending
Backlog: [priorities](../../plans/usb_microphone_backlog.md)

## Current handoff
- Normal prepare/start/health now record **both microphones plus the other five streams**. The original I2S file remains audio.wav; RODE is audio_usb.wav in the same session. Standard start requires both by verified identities. Do not return to six-stream defaults or replace I2S with RODE.
- Latest live standard preparation: rig_20260906_171305_1b8cbe4f, session_20260906_171306, all seven streams pass, validator exit 0, ready terminal PID 19400 at creation. Raw stayed on Pi; no indefinite experiment was started. [Integration evidence](../evidence/2026-09-06-dual-audio/README.md).
- Actual home RODE gain remains **+12 dB**. Human approved clear/loud voice at about 25 cm in an earlier speech sample. That sample's three clipped samples near 34 seconds remain documented; this does not invalidate the newer zero-clipping background test or prove robot acoustic suitability.
- When the user says **we are at the robot and ready to set up the mic**, follow AGENTS and the [operator guide's first-robot procedure](../descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone). Inspect live connection/recording/device/gain state; human supplies mounting/operating/listening input; Codex runs labelled tests and explicitly adjusts settings between runs. Then validate the chosen robot setting with standard seven-stream preparation.
- Start onsite with a proposed 0 dB trial, not an automatic reset/preset. Compare mounted idle, ventilation, permitted actuation and cooking at fixed gain/position; improve pot audibility through placement and isolation, tune gain/pad for headroom, listen, repeat and test 180 seconds. Save actual accepted settings and limits in dated evidence and link here. No robot acoustics or long-run/clock alignment acceptance yet.

## Documentation and commands
- [docs index](../README.md) routes users to one operator guide and its scenario command reference. Do not create a second command manual.
- Normal full preparation: `python -X utf8 -B scripts/ops/prepare_pi_recording.py`. Uses the normal start path with 30 seconds / snapshots every 10 seconds, checks all seven streams on Pi and opens manual-start PowerShell.
- Manual experiment: `python scripts/ops/rig_control.py start --seconds 0 --snapshot-interval 10; if ($LASTEXITCODE -eq 0) { python scripts/ops/rig_control.py watch }`. User starts it; stop saves both mics. Ctrl+C closes the viewer only.
- Standalone tuning: scripts/ops/usb_microphone_test.py inspect / record with --seconds, --label, --notes and optional --gain-db / --preview. This measures signals and applies explicit settings; it does not identify the environment or optimize gain/placement itself. Codex drives the procedure. Unlike the tmux full recorder, standalone tests are foreground/bounded and interruption may leave partial files.
- Use maintained scripts, not the historical one-off probe scripts under output/microphone/2026-09-06. Raw remains on Pi; explicit --preview returns only a hash-checked derivative. Normal fetch copies complete raw sessions only when requested.

## Implementation and evidence
- Recorder: rasp_pi/record_session_pi.py resolves I2S named card and RODE USB 19f7:001c/model; AudioRecordings monitors/finalizes only its owned subprocesses, saves separate metadata/logs and preserves I2S stereo PCM32 plus RODE mono PCM24 at 48 kHz. New flag --enable_usb_audio is required by standard controller.
- Controller: rasp_pi/rig_remote_control.py checks dual-audio support/identities and refuses incomplete/busy microphones. Standard timed/manual start share the same seven-stream command. Installer preserves two recorder backups and accepts only known/equal inspected versions.
- Validation: scripts/ops/check_rig_capture.py streams USB PCM24 in chunks, checks identity/format/duration/completion/errors/signal/zero gaps/clipping and requires USB for preparation/new metadata. RODE preview retains original amplitude; legacy I2S preview is normalized, so do not directly compare their preview loudness.
- Both Pi copies initially matched local SHA-256 968faa9f54bcdb511cff01917c4161cabc8e238af473c190818ccb0357fc9ce8. Installed recorder SHA-256 9d577bce26e515ab4e655c1ba2b21a83874060cba2b59f05756bc16d9b533959; backups under /home/valle/Documents/cooking_arm/control/backups/install_20260906_171243_8567f142.
- Live run saved I2S 27.625 s and RODE 27.501 s; initialization consumes part of the 30-second requested session. RODE peak -23.81 dBFS, zero clipped samples, gain +12 dB. Camera/thermal 27 frames, BME 27, SCD 5, PMS 20; no sensor read errors. Thermal still about 0.97 Hz versus 4 Hz configured.
- Host audio launch bounds differ by about 0.84 ms in this run; **this is not sample synchronization**. Audio lengths differ and the independent device clocks have no measured alignment/drift correction.
- Existing personal prepare-pi-recording skill and project AGENTS now specify seven streams and the robot setup handoff. No packages/firmware/boot/network-profile/credential changes, commit or push in this task.

## Local versus live verification
- Local regression tests include device index changes, missing/duplicate RODE, child failure/stop cleanup, PCM24 signed extremes, clipped/zero-gap/truncated/missing files and both timed/manual command construction. [Final local checks](../evidence/2026-09-06-dual-audio/local_checks.json).
- Existing NumPy is visible with ordinary user Python access; sandbox-only full tests can fail to import it. Rerun the unchanged local suite with ordinary approved access; do not install packages for that false environment failure.
- Actual live seven-stream test and returned JSON are in [integration evidence](../evidence/2026-09-06-dual-audio/README.md). Full network/report output is ignored under output/rig_preparation/prepare_20260906_171300_b3a8d9.

## History and boundaries
- Initial standalone phase: home quiet baseline and two human speech tests, documented in [home microphone evidence](../evidence/2026-09-06-usb-microphone/README.md). Gain changed +24 to +12 dB; home listening accepted at about 25 cm. Raw session IDs and previews remain in that evidence/output.
- Earlier integration deferral was **superseded by the user's explicit integration request on 2026-09-06**. Integration and a short concurrent home test are now complete; onsite tuning, full-cycle recording and precise clock synchronization are still pending.
- Keep all raw sessions, preserve active recording before changes, never move the robot from software preparation. Human owns physical operation. Current gain/DSP/persistence must be inspected at the robot; internal pad/HPF/boost were not exposed by the Pi mixer inspection.
