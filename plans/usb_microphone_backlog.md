# Second USB microphone validation

Status: home connection and speech clarity verified; robot commissioning procedure ready, onsite acceptance pending
Updated: 2026-09-06
Scratchpad: [working notes](../docs/scratchpads/usb_microphone_scratchpad.md)

## Outcome and acceptance
- Validate the newly connected RODE VideoMic GO II independently alongside the existing working I2S microphone. Require verified USB/ALSA identity, a clean bounded capture, file/signal checks and listening/controlled-sound review before considering integration.
- Preserve existing sensor recorder settings, microphone and raw sessions. Integration is a later, separately requested step.

## P0 - prerequisites
- [x] Read the project/operator documentation and inspect live Pi setup. SSH over Tailscale works with normal Windows credentials; setup reports issues=[] and capture_pids=[].
- [x] Distinguish both microphones: I2S card 2; RODE USB card 3 (current enumeration only).
- [x] Inspect RODE supported formats, mixer state and device ownership before capture. Native mono 48 kHz S24_3LE; endpoint idle; gain +24 dB. [Evidence](../docs/evidence/2026-09-06-usb-microphone/README.md).

## P1 - independent microphone checks
- [x] Record a bounded RODE-only sample using its ALSA card ID; preserve errors and raw WAV on the Pi. Run `rode_20260906T141603Z_baseline`, 30 seconds, exit 0.
- [x] Check format, duration, signal levels, clipping, zero runs and capture/USB errors. All basic checks passed; peak -28.4 dBFS, no logged overruns or long zero-filled gaps. Windows listening preview hash verified.
- [x] Perform the first human speech test. Run `rode_20260906T142226Z_controlled`: capture integrity passed, but 40 full-scale samples at 42-43 seconds mean no-clipping failed.
- [x] Reduce only RODE input gain from +24 dB to +12 dB and verify other exposed mixer values unchanged. Existing I2S and recorder unaffected.
- [x] Capture the repeat at verified +12 dB. Run `rode_20260906T142829Z_controlled`: 45 seconds, capture integrity passes, preview hash verified, both microphones idle afterward.
- [x] Human home listening review: very clear, loud voice at about 25 cm in the +12 dB repeat. Preserve three full-scale samples near 34 seconds as an unresolved transient; do not mark no-clipping passed.
- [x] Document the target use: directional pickup of cooking sounds in the pot inside a robot with ventilation; home speech does not establish robot gain or pot-to-machine separation.
- [x] Add the first-robot procedure to the single operator guide, including human/Codex responsibilities, labelled comparisons, gain/DSP/placement adjustments, metadata and stop/acceptance conditions.
- [x] Provide a maintained standalone helper with source notes, gain selection, preview hash checking and attention exit on clipping. Live five-second helper check at unchanged +12 dB passed; this is home software verification only.
- [x] Validate locally: 27 regression tests passed with existing Python dependencies; helper Python syntax, documentation links and all 13 PowerShell guide blocks passed. [Validation record](../docs/evidence/2026-09-06-usb-microphone/local_checks.json). No robot commands were executed by document checks.
- [x] Record verdict, limitations and exact next action with [evidence](../docs/evidence/2026-09-06-usb-microphone/README.md). Home clarity accepted; robot acceptance pending.

## P1 - first robot session (onsite; Human + Codex)
- [ ] Inspect idle rig, record permitted P1 mount/distance/angle/photo and current device gain/DSP state. Follow the [operator procedure](../docs/descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone).
- [ ] Start a 0 dB trial under actual machine conditions; compare labelled idle, ventilation, permitted actuation and cooking stages at fixed gain/position. This starting value is a proposal, not a verified robot setting.
- [ ] Tune placement/airflow/mechanical isolation for pot audibility and gain/pad for headroom. Preserve each candidate; repeat matched conditions after a change.
- [ ] Accept only after normal-ventilation cooking changes are identifiable, loud expected events have headroom and zero clipping, file checks pass, and repeat plus 180-second test pass. Save chosen config, notes and listening verdict.

## P2 - deferred
- [ ] Deferred: integrate a second audio stream only after quality acceptance and a later user request. Existing I2S stream remains in use.

## Handoff
- Home USB/capture and human speech clarity are verified. Gain remains +12 dB; brief clipping in the controlled samples remains documented. No real cooking robot, ventilation, mounting, full-cycle or synchronization test has occurred.
- Human confirmed an empty, quiet room; the baseline's low level is expected and is not a failed check.
- Next onsite: resume the operator guide's first-robot section with the maintained `scripts/ops/usb_microphone_test.py` helper. Start from live identity/current gain, then labelled machine conditions. No more home speech tests are required without a new reason.
- No integration or existing recorder changes are authorized in this task.
