# Microphone integration

Updated: 2026-09-08. Status: integration complete; follow-up owned by rig readiness and baseline analysis. [Handoff](../docs/scratchpads/usb_microphone_scratchpad.md).

## Completed

- [x] Identify USB RODE, validate format/gain/capture and preserve human listening/correction evidence. [Bench results](../docs/evidence/microphone/2026-09-06-usb-microphone/README.md).
- [x] Integrate RODE alongside I2S into the normal seven-stream workflow, with capture guards and local/live checks. [Integration](../docs/evidence/rig-readiness/2026-09-06-dual-audio/README.md).
- [x] Install/review Central controls and document gain persistence limitations; one mounted diagnostic -> human test -> real recording procedure. [Controls](../docs/evidence/rig-readiness/2026-09-08-onsite-checks/rode_controls_ready.json).
- [x] Record two no-cooking robot references at12dB without clipping. Their baseline analysis is [complete](session_baselines_backlog.md); cooking comparison belongs to the [feasibility backlog](robot_feasibility_backlog.md).

## Remaining work has one owner

Startup gain/power/clock checks: [rig readiness](rig_readiness_backlog.md). Cooking audibility, noise-profile evaluation and optional identical-replay directionality: [robot feasibility](robot_feasibility_backlog.md). Do not duplicate those tasks or restart home commissioning automatically. The optional microphone-only helper produces generic diagnostic test runs; normal cooking recordings keep both mics in their full session.
