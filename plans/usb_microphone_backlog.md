# Second USB microphone validation

Status: standard seven-stream integration completed and verified at home; robot acoustic acceptance pending
Updated: 2026-09-06
Scratchpad: [working notes](../docs/scratchpads/usb_microphone_scratchpad.md)

## Outcome and acceptance
- Validate the newly connected RODE VideoMic GO II independently alongside the existing working I2S microphone. Require verified USB/ALSA identity, a clean bounded capture, file/signal checks and listening/controlled-sound review before considering integration.
- Preserve the existing microphone and raw sessions. **2026-09-06 update:** the user explicitly requests adding the RODE to the normal all-sensor command and live testing it; this supersedes the earlier integration deferral. Robot acoustic tuning remains an onsite step.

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

## P0 - standard seven-stream recording (authorized 2026-09-06)
- [x] Add independently identified RODE capture alongside I2S; separate WAV, metadata, error logs and stop state in one session.
- [x] Require both audio streams in setup/preparation; reject missing/failed USB capture instead of silently recording six streams.
- [x] Test device selection, failure/stop handling, missing/truncated/clipped USB files and timed/manual standard command construction locally. [Checks](../docs/evidence/2026-09-06-dual-audio/local_checks.json).
- [x] Compare/install the known recorder with backups and run normal preparation: rig_20260906_171305_1b8cbe4f, all seven streams pass, validator exit 0, no raw download, ready terminal verified. [Evidence](../docs/evidence/2026-09-06-dual-audio/README.md).
- [x] Consolidate command reference and robot handoff in one guide, add docs index and update the existing preparation skill. The helper checks/applies requested settings; Codex drives onsite tuning with human physical/listening input.

## Handoff
- Home USB/capture and human speech clarity are verified. Gain remains +12 dB; brief clipping in the controlled samples remains documented. Short concurrent seven-stream capture is now verified. Robot acoustic, full-cycle and synchronization acceptance remain pending.
- Human confirmed an empty, quiet room; the baseline's low level is expected and is not a failed check.
- Next onsite: the user need only say they are at the robot and ready to set up the mic. Follow AGENTS and the guide: inspect live state, coordinate mounting/source conditions, run labelled tests, adjust between runs, listen/save the chosen configuration, then run normal seven-stream preparation at that gain. Do not repeat completed home tests without a new reason.
- Integration and its required backed-up Pi recorder update are now explicitly requested. Do not commit/push; do not start an indefinite experiment or robot motion.
