# RODE VideoMic GO II: independent bench test

Date: 2026-09-06. **Historical standalone phase:** the later explicit integration request is complete; see [seven-stream verification](../../rig-readiness/2026-09-06-dual-audio/README.md). The results below retain their original standalone scope. **Current verdict: USB capture works; the human confirmed very clear, loud speech at about 25 cm in the +12 dB repeat. Three samples clipped near 34 seconds, so a blanket no-clipping claim is not supported. Robot cooking/ventilation acceptance remains pending. Current home RODE gain is +12 dB.** This is a second microphone alongside the existing working SPH0645 I2S microphone. No sensor-recorder integration was performed during this standalone phase.

## Later front/side speech trial - 2026-09-06

**Two recordings completed; directional rejection remains unquantified.** Human placed their mouth approximately 50 cm from the stationary microphone, first in front and then approximately 90 degrees to its side at the same height. Both 40-second captures used unchanged +12 dB gain, mono 48 kHz PCM24, passed basic file/capture checks with zero clipped samples, and returned hash-checked original-amplitude previews. Raw sessions remain on the Pi. [Compact trial record](directionality_trial.json).

- Front: `rode_20260906T155652441130Z_direction_front_0deg`.
- Side: `rode_20260906T155904508310Z_direction_side_90deg`.
- Human correction: front used different text, with the prescribed sentence only near the end; side used the prescribed sentence throughout. Preserve this correction alongside each acquisition report. The earlier broad speech comparison mixed different words and is not an accepted rejection measurement.
- Candidate final-phrase clips (front 28-34 s, side 28-36 s) were presented without normalization. Human reported that a clip was incomplete or contained different words, so those clips are **not** accepted as matching full phrases.
- Human listening: side sounded a little more distant but remained clearly intelligible; the user found this disappointing. Strong isolation was not demonstrated. This trial does not prove a defective microphone or establish robot suitability.
- Final read-only inspection: RODE capture closed, gain still +12 dB, power reports throttled=0x0. No recording remains active from these bounded tests.

The RODE is supercardioid, with reduced side/rear pickup rather than a hard 45-degree exclusion cone ([manufacturer guide](https://rode.com/en-us/user-guides/videomic-go-ii)). The [same guide's maintained test procedure](../../../descriptions/sensor_rig_restart_guide.md#quick-frontside-microphone-comparison-at-home) describes acquisition and a more controlled optional follow-up using identical replayed sound. Actual cooking/ventilation separation still requires onsite tests. Full reports, rejected candidate clips and exploratory numbers stay local under `output/usb_microphone/directionality_2026-09-06/`; do not report those exploratory numbers as measured polar rejection.

## Latest human context and robot handoff

The human listened to `rode_20260906T142829Z_controlled` and reported a very clear, loud voice from approximately 25 cm. The exact source of the short 34-second peak was not confirmed. The target use is a louder cooking robot with ventilation, with the directional mic aimed at the pot to capture cooking sounds. Home speech clarity does not accept that environment.

The complete human/Codex procedure and commands are now in the **single [operator guide's first-robot section](../../../descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone)**. It covers mounting/airflow, idle/ventilation/actuation/cooking comparisons, gain/headroom, hidden DSP state, original-amplitude listening, repeatability and onsite acoustic acceptance. The later integration is linked above. It proposes an onsite 0 dB starting trial; **0 dB has not been selected or tested on the robot**. +12 dB remains the verified current home setting.

Maintained standalone helper: [Windows CLI](../../../../scripts/ops/usb_microphone_test.py), [separate Pi payload](../../../../rasp_pi/usb_microphone_probe.py). It identifies the RODE, rejects active sensor recording/busy capture, supports bounded 5-180 second tests with condition notes and optional explicit 0-24 dB gain, saves raw on the Pi, and optionally copies/hash-checks the derived preview. Clipping returns attention exit 2 even when arecord exited 0. This does not integrate a stream or change existing recorder code.

Live helper verification: `rode_20260906T143946215467Z_helper_check`, 5 seconds of uncontrolled home background at the unchanged +12 dB. All basic checks and preview verification passed. This validates the helper's recording/metadata/preview path, not robot sound. Report: `output/usb_microphone/rode_20260906T143946215467Z_helper_check/report.json`, preview verification: `output/usb_microphone/rode_20260906T143946215467Z_helper_check/preview_verification.json`.

## Speech test and current gain

- Human confirmed readiness to speak. Run `rode_20260906T142226Z_controlled` captured 45.000 seconds (30-second human sequence plus start/timing allowance), mono 48 kHz/24-bit. Capture exited 0, with no logged overruns, long zero runs or new audio/USB/power kernel messages; throttled=0x0. The RODE capture endpoint closed afterward.
- In the main louder section at 11-36 seconds, the highest peak was -2.185 dBFS with no full-scale samples. This is consistent with strong speech pickup, but the agent has not listened or verified the exact source sequence.
- There were 40 full-scale samples, all within the 42-second and 43-second bins. Late claps are a hypothesis awaiting human confirmation. This sample fails the no-clipping check; do not label its overall signal check a pass.
- At 14:25:27 UTC, with the RODE idle and identity verified, only `Mic Capture Volume` on ALSA card ID `II` changed from +24 dB to +12 dB for more headroom. Before/after comparison confirmed no other exposed mixer values changed. No persistence/reboot behavior was tested and no `alsactl store` was run. The existing I2S microphone and general recorder settings remain unchanged.
- The original-amplitude 16-bit speech preview was downloaded and its SHA-256/format verified. Raw audio and its original report remain on the Pi under `logs/microphone_tests/rode_20260906T142226Z_controlled/`.
- Human confirmed readiness for a repeat at +12 dB and later reported very clear/loud voice at approximately 25 cm. The late-transient source was not specified; repeat details follow.

Evidence: speech report: `output/microphone/2026-09-06/rode_20260906T142226Z_controlled/report.json`, preview and analysis verification: `output/microphone/2026-09-06/rode_20260906T142226Z_controlled/review.json`, speech listening preview: `output/microphone/2026-09-06/rode_20260906T142226Z_controlled/rode_listen_16bit.wav`, gain change: `output/microphone/2026-09-06/gain_adjustment_24_to_12.json`, gain-only comparison: `output/microphone/2026-09-06/gain_adjustment_verification.json`.

### Repeat at +12 dB

Run `rode_20260906T142829Z_controlled`: 45.000 seconds, mono 48 kHz/24-bit, 2,160,000 frames. Verified +12 dB before and after capture. Recorder exit 0, no logged overruns/errors, no long zero runs, no new audio/USB/power kernel messages. The endpoint closed and the final rig check returned issues=[] and capture_pids=[], with both microphones available.

The main louder section at 22-33 seconds peaked at -1.798 dBFS. Three samples reached full scale within the 34-second bin. The strict no-clipping check therefore **still fails**. The two performances were not calibrated gain-only comparisons; fewer clipped samples do not establish that the input sources were identical or that gain remediation is complete. The late transient may be a clap, pending human confirmation.

The 16-bit preview retained original amplitude and passed SHA-256/format verification on Windows. The human subsequently confirmed very clear/loud voice at about 25 cm. Whether the 33-35 second sounds were claps was not confirmed. The next gain/placement acceptance belongs at the real robot, using the procedure above rather than more uncontrolled home retests.

Evidence: repeat report: `output/microphone/2026-09-06/rode_20260906T142829Z_controlled/report.json`, preview verification and review: `output/microphone/2026-09-06/rode_20260906T142829Z_controlled/review.json`, repeat listening preview: `output/microphone/2026-09-06/rode_20260906T142829Z_controlled/rode_listen_16bit.wav`, final two-microphone idle check: `output/microphone/2026-09-06/after_speech_tests_setup_check.json`.

## Live findings during the standalone tests

- Windows reached `valle@cooking-pi` through the existing strict-host-checked SSH/Tailscale connection. Pi active Wi-Fi profile was `CookingRig-laptop`. No network change was needed. Windows hotspot client membership was not separately enumerated in this task.
- USB device `19f7:001c`, product `RODE VideoMic GO II`, uses the installed `snd-usb-audio` driver. It advertised mono 48 kHz capture in `S24_3LE` (24-bit packed) and `S16_LE`.
- Current ALSA cards: existing I2S `sndrpigooglevoi` on card 2; RODE `II` on card 3. The test selected `hw:CARD=II,DEV=0` after verifying USB product ID and model. Card numbers can change after reconnect/reboot.
- During the initial baseline, RODE capture gain was +24 dB (maximum) before and after. See the speech-test section above for the later change to +12 dB. No DSP/firmware/driver changes were made. USB playback/monitor settings do not describe whether the capture input is recording.

## Recording and checks

Run ID: `rode_20260906T141603Z_baseline`, started 2026-09-06 at 14:16:03 UTC / 16:16:03 Europe/Berlin. After the test, the human confirmed that the microphone is in an empty, quiet room, so a low ambient level is expected and is not treated as a fault. Exact mounting/position and a deliberate source sequence were not reported; treat this as an uncontrolled quiet-room baseline. The original machine report predates this human context.

| Check | Observed result |
| --- | --- |
| Capture | `arecord` exit 0; no overrun/xrun/error logged |
| WAV | Mono, 48,000 Hz, 24-bit PCM; 1,440,000 frames; exactly 30.000 seconds |
| Signal | Peak -28.429 dBFS; RMS -46.175 dBFS; varying one-second levels |
| Clipping | No samples at full scale or within the >=0.999 full-scale threshold |
| Zero samples | 20 isolated zeros; longest run 1 sample; no zero-filled gap over 10 ms |
| USB/power | Kernel log readable; no new audio/USB/power messages during capture; `throttled=0x0` before/after |
| Completion | Capture endpoint closed; mixer unchanged; final rig check issues=[] and capture_pids=[]; both microphones available |
| Windows preview | Full-length 16-bit conversion, original amplitude, no normalization/filtering; 2,880,044 bytes; SHA-256 matches Pi copy |

These checks support basic capture integrity. They cannot establish natural sound, background hum/hiss, speech intelligibility, signal-to-noise ratio, cooking-source pickup, calibration or long-run reliability. For this initial quiet baseline, no controlled sound sequence or human listening verdict had been confirmed. The later speech review is recorded above. The existing I2S stream was not re-recorded in this standalone phase; the subsequent concurrent seven-stream test is linked at the top.

Raw 24-bit WAV, arecord log, JSON report and derived preview remain on the Pi in:
`/home/valle/Documents/cooking_arm/logs/microphone_tests/rode_20260906T141603Z_baseline/`

Only the derived listening WAV and compact reports were returned to Windows. Original sensor sessions remain untouched.

## Evidence and next action

The `output/...` references below and above are local-only artifacts, intentionally excluded from Git. The dated results and run IDs in this document are the retained summary; a fresh clone does not contain listening previews or full probe logs.

- USB, ALSA, mixer and connection inspection: `output/microphone/2026-09-06/inspection.json`
- Complete capture report and one-second levels: `output/microphone/2026-09-06/rode_20260906T141603Z_baseline/report.json`
- Preview hash/format verification: `output/microphone/2026-09-06/rode_20260906T141603Z_baseline/preview_verification.json`
- Listening preview at original amplitude: `output/microphone/2026-09-06/rode_20260906T141603Z_baseline/rode_listen_16bit.wav`
- Final idle/both-microphones setup check: `output/microphone/2026-09-06/final_setup_check.json`
- [Task backlog](../../../../plans/usb_microphone_backlog.md), [scratchpad and exact resume action](../../../scratchpads/usb_microphone_scratchpad.md)
- [Manufacturer user guide](https://rode.com/en-us/user-guides/videomic-go-ii): USB operation is class compliant; advertised high-resolution recording is 24-bit/48 kHz, matching the observed native capture mode.

Next: at the real robot, follow the operator guide's labelled mounted baseline/ventilation/cooking tests. Choose gain and position from actual expected sounds, verify hidden DSP settings as needed and resolve clipping/headroom before accepting robot audio. Standard recording integration is already complete, as linked above. Do not repeat completed home tests without a new reason.

Software validation for this historical phase: [27 local regression checks and the five-second live helper check](local_checks.json). These establish the helper implementation, not robot acoustic acceptance.
