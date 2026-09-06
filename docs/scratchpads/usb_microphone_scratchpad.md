# Second USB microphone scratchpad

Updated: 2026-09-06
Status: home clarity verified; first-robot procedure/helper ready, onsite acceptance pending
Backlog: [priorities and checklist](../../plans/usb_microphone_backlog.md)

## Goal and scope
- Test the newly attached RODE VideoMic GO II through USB-C to USB on the Pi. It is an additional microphone; the already working GPIO/I2S microphone stays connected and configured.
- Establish independent connection and recording quality before any sensor-recorder integration.

## Current handoff
- Human listened to the +12 dB repeat and confirmed **very clear, loud voice at approximately 25 cm**. The mic must ultimately capture pot/cooking sounds inside a louder ventilated robot; we are still at home. The exact short clipped source was not confirmed and robot acceptance is not inferred from voice clarity.
- The new current entry point is [operator guide: first cooking-robot recordings](../descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone). It is the only human guide. Maintained CLI is `scripts/ops/usb_microphone_test.py inspect` / `record --seconds ... --label ... --notes ... [--gain-db 0..24] [--preview]`; its separate readable payload is rasp_pi/usb_microphone_probe.py. Do not use the earlier output-folder one-off probes as the operational entry point.
- Next onsite: inspect idle rig; human records permitted mount/distance/angle/fan/recipe settings. Try 0 dB initially on the robot (proposal, not applied at home), compare idle/ventilation/actuation/cooking at fixed gain/position, tune placement then gain/pad as evidence requires, listen, repeat and record 180-second candidate. Current actual home gain remains +12 dB. DSP pad/HPF/boost and reconnect persistence remain unverified.
- Preserve existing I2S/recorder. Raw stays on Pi, optional explicit --preview copies only derived audio and verifies hash. Exit 2 means failed file/signal check including clipping; exit 0 is basic integrity only. This foreground bounded diagnostic is not the tmux recorder; interruptions may leave partial files.

## Speech-test detail retained for context
- Latest: user confirmed repeat readiness; run `rode_20260906T142829Z_controlled` captured 45 seconds at verified +12 dB. Integrity passed, but three full-scale samples appeared in second 34. Main louder section 22-33 seconds peaked at -1.798 dBFS. Preview hash/format verified and displayed; final rig check issues=[], capture_pids=[], both microphones available. Strict no-clipping still fails.
- First speech test `rode_20260906T142226Z_controlled` at +24 dB captured 45 seconds. Integrity passed, but 40 full-scale samples appeared in seconds 42-43; main louder section 11-36 seconds peaked at -2.185 dBFS. The two performances are not a calibrated gain-only A/B comparison.
- RODE-only gain is now **+12 dB**, changed from +24 dB at 14:25:27 UTC. The guarded one-off set_rode_gain.py verified idle device/USB identity; gain_adjustment_verification.json confirms other exposed mixer values unchanged. Do not rerun that adjustment script; it requires the original +24 dB state. No recorder/I2S changes or integration.
- Human later confirmed very clear/loud voice at approximately 25 cm. The late-peak source was not specified. Continue robot-specific testing onsite; the earlier home listening/readiness requests are resolved.
- If a further human test is needed and readiness is confirmed, use `python -X utf8 -B output/microphone/2026-09-06/capture_probe.py --seconds 45 --label controlled` with ordinary SSH access, then announce recording after the started event. The 45-second duration accommodates the Windows tool's roughly 10-second initial yield. Capture reports actual mixer values. Preserve unique raw Pi run, fetch/hash-check only its derived preview, and obtain human listening acceptance.
- Latest artifacts: output/microphone/2026-09-06/rode_20260906T142829Z_controlled/{report.json,review.json,rode_listen_16bit.wav}; after_speech_tests_setup_check.json and both gain adjustment reports in the parent directory. Earlier controlled run retained. See [current evidence](../evidence/2026-09-06-usb-microphone/README.md).

## Earlier baseline checkpoint
- Independent live capture passed: `rode_20260906T141603Z_baseline`, 30.000 seconds, mono 48 kHz/24-bit, exit 0, nonzero signal, peak -28.4 dBFS, no clipping/logged overruns or long zero runs. [Evidence and artifacts](../evidence/2026-09-06-usb-microphone/README.md).
- Full-length original-amplitude 16-bit baseline preview was copied to Windows and SHA-256 verified. The human confirmed an empty, quiet room: low ambient levels are expected. The later speech test and listening verdict supersede the initial readiness request.
- Next, after human confirms readiness: announce a timed quiet/speech/clap/quiet sequence. From project cwd run `python -X utf8 -B output/microphone/2026-09-06/capture_probe.py --seconds 30 --label controlled` using ordinary SSH access. The standalone diagnostic selects/guards the RODE, creates a unique Pi directory, records/analyses there and returns JSON. Copy only its derived preview for listening, verify its reported SHA-256, and record human source/position and listening verdict. Do not run another uncontrolled baseline merely to repeat a passing test.
- Final setup check: issues=[], capture_pids=[]; both microphones idle and available. No integration/gain/network/dependency changes.

## Findings and evidence
- 2026-09-06: Read AGENTS, project MEMORY, plans index, rig readiness pair, canonical operator guide, current recorder audio defaults and installed preparation skill. Used the skill's preservation/connection rules, not its full six-stream preparation (this task is USB-only).
- Initial sandbox SSH attempts could not see the saved host key. The unchanged controller check succeeded with ordinary approved access; host checking stayed strict and credentials were not changed.
- Current recorder uses hw:2,0, 48 kHz S32_LE stereo for the SPH0645 (active channel 0). No changes made.
- Manufacturer guide describes class-compliant USB audio and 24-bit/48 kHz operation: https://rode.com/en-us/user-guides/videomic-go-ii . Live USB descriptors and successful capture confirmed native mono 48 kHz S24_3LE (also supports S16_LE).
- Inspection: Pi uses CookingRig-laptop on wlan0; USB 19f7:001c on snd-usb-audio; RODE gain +24 dB max, unchanged. Both endpoints available. No host/credential/profile changes were required.
- Live kernel log was readable and had no new audio/USB/power messages during the test; throttled=0x0 before/after. Full report includes ten-second file-size/status snapshots and one-second audio levels. These are bounded-test observations, not a long-run reliability claim.

## Decisions and rationale
- Select the RODE explicitly by verified ALSA card ID, never default audio or an assumed index. Save separate test files outside normal sensor sessions.
- Keep raw audio on the Pi; a small derived listening preview may be returned for this requested quality test.

## Validation and commands
- Windows: python -X utf8 -B scripts/ops/rig_control.py check -> exit 0 with ordinary SSH credentials, no active capture, both capture cards present.
- No full sensor test, network switch, gain change, dependency install or integration performed.
- `capture_probe.py --seconds 30 --label baseline` completed successfully on the existing Pi venv. Raw 24-bit WAV remains under logs/microphone_tests/<run_id>/; only the derived 16-bit listening copy was downloaded by strict SSH/SCP.
- Local preview WAV decoded with stdlib wave, matched 48 kHz/mono/16-bit/1,440,000 frames and the Pi SHA-256. Local reports are under output/microphone/2026-09-06/.

## Unknowns and gotchas
- Basic digital capture and human home speech clarity are verified. Pot-sound audibility under ventilation, actual robot gain/placement, hidden DSP state, gain persistence, full-cycle/concurrent recording and robot acceptance remain pending. Home speech acceptance does not resolve these.
- USB card indices may change on reboot/reconnect. Preserve the existing mic's identity when integration is later considered.

## Recent checkpoints
- 2026-09-06: User clarified the RODE is a second microphone, not a replacement. Initial live detection succeeded.
- 2026-09-06: Standalone 30-second test and derived-preview verification passed; evidence saved, final idle/two-card setup verified. Integration explicitly deferred.
- 2026-09-06: Human clarified that the mic is in an empty, quiet room. Interpret this sample as quiet-room baseline; do not raise gain or diagnose weak pickup from these levels alone.
- 2026-09-06: First announced human speech test recorded strong levels; late clipping found. RODE gain reduced to +12 dB and verified as the only mixer change. Repeat readiness and distance/source information requested; remediation and listening acceptance are not yet verified.
- 2026-09-06: Human-ready repeat at +12 dB completed. Three full-scale samples remain near 34 seconds; no capture errors/long zero gaps, preview verified, Pi idle with both mics. Requested human listening, distance and clap/source confirmation. Leave gain at +12 dB pending this context; no integration.
- 2026-09-06: Human confirmed clear/loud voice at 25 cm and clarified ventilated cooking-robot use. Wrote the onsite procedure in the sole operator guide and maintained standalone helpers; retained +12 dB home setting and proposed 0 dB only as onsite trial.
- 2026-09-06: New helper read-only inspect passed on Pi; its five-second background test `rode_20260906T143946215467Z_helper_check` passed at explicit unchanged +12 dB, including notes/gain/preview hashes. Seven focused local tests passed (input bounds, notes-as-data, path/overwrite/hash safeguards, clipping attention). No robot or concurrent I2S capture performed.
- 2026-09-06: Full local suite passed 27 tests with existing user packages (sandbox initially lacked NumPy visibility; unchanged suite passed with ordinary access, no install). Python syntax, doc links and 13 PowerShell blocks validated without executing robot examples. Detailed record: docs/evidence/2026-09-06-usb-microphone/local_checks.json; human listening review saved beside repeat report. No robot acceptance or integration claimed.
