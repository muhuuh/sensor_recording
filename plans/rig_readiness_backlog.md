# Rig readiness and first robot recordings

Status: active
Updated: 2026-09-06
Scratchpad: [working notes and handoff](../docs/scratchpads/rig_readiness_scratchpad.md)

## Outcome and acceptance

Operate the inherited six-stream rig from this clean Windows project, then demonstrate useful recordings at the company and on the robot. Preparation ends with a verified short test and a terminal for the human's manual experiment start. Field acceptance requires inspected data from stationary and human-operated movement tests, with run IDs and mounting context recorded.

## P0 - establish the new project (Codex)
- [x] Inspect the destination and identify unrelated copied instructions/memory; retain the supplied research DOCX.
- [x] Adapt the single operator guide and copy only its required recording helpers/tests.
- [x] Replace unrelated project instructions; establish durable memory, per-topic scratchpads and root plans.
- [x] Repoint the installed prepare-pi-recording skill to this project; keep the existing Pi installation/identity.
- [x] Verify standalone helpers, transfer validation, documentation links and skill format; record what was and was not checked live.
- [x] Initialize Git on main, configure the user-provided GitHub origin, and extend .gitignore for local recordings/output, environments, credentials and editor files. Initial commit/push requested; verify the remote commit after publication.

P0 completed **2026-09-06**: 20 local tests, Python/PowerShell/guide-link checks and skill validation passed. New-project read-only Pi setup returned `issues: []`, with no capture active. [Evidence](../docs/evidence/2026-09-06-migration/README.md).

## P1 - confirm daily readiness in the new project
- [ ] Human/Codex: run the preparation skill here at the next recording session and verify a fresh all-stream pass plus ready PowerShell in sensor_recording. Reuse current sensor/power setup.
- [ ] Human: review camera framing, thermal view and sound; observe sensor response to controlled environmental changes. Record limitations and test conditions.
- [ ] Human/Codex: verify laptop/Pi cold-start and hotspot reconnection; preserve access through existing network profiles.
- [ ] Human/Codex: at the company, verify laptop internet/hotspot sharing and Pi Tailscale/SSH using the same workflow. Company network has not yet been tested.

## P2 - first robot experiments
- [ ] Human: photograph/label the installed harness and camera socket; secure mounts, strain relief, power and clear sensor views/airflow.
- [ ] Human/Codex: record a stationary mounted baseline; retain session/run IDs and mounting/environment notes, inspect all six streams.
- [ ] Human/Codex: record a short human-operated movement test; inspect vibration, data gaps, framing and sound. Robot movement remains the human's responsibility.
- [ ] Human/Codex: copy selected completed sessions by USB or requested network transfer, verify files and keep Pi originals until verification succeeds.
- [ ] Human/Codex: decide the next research scope from these results, including whether the observed ~1 Hz thermal rate meets the experiment's needs. Calibration and wider robot/inference integration remain separate work.

## Handoff

Migration is complete. The next operating-session action is a fresh preparation run from sensor_recording, followed by the human visual/audio checks. No capture, new ready terminal, company-network test or robot-mounted test was performed during the migration.
