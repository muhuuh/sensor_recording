# Rig readiness and first robot recordings

Status: active
Updated: 2026-09-06
Scratchpad: [working notes and handoff](../docs/scratchpads/rig_readiness_scratchpad.md)

## Outcome and acceptance

Operate the seven-stream rig (original six plus RODE USB audio) from this Windows project, then demonstrate useful recordings at the company and on the robot. Preparation ends with a verified short test and a terminal for the human's manual experiment start. Field acceptance requires inspected data from stationary and human-operated movement tests, with run IDs and mounting context recorded.

## P0 - establish the new project (Codex)
- [x] Inspect the destination and identify unrelated copied instructions/memory; retain the supplied research DOCX.
- [x] Adapt the single operator guide and copy only its required recording helpers/tests.
- [x] Replace unrelated project instructions; establish durable memory, per-topic scratchpads and root plans.
- [x] Repoint the installed prepare-pi-recording skill to this project; keep the existing Pi installation/identity.
- [x] Verify standalone helpers, transfer validation, documentation links and skill format; record what was and was not checked live.
- [x] Initialize Git on main, configure the user-provided GitHub origin, and extend .gitignore for local recordings/output, environments, credentials and editor files. Initial commit 18c11c2 established the repository; subsequent foundation updates are authorized for commit/push.

P0 completed **2026-09-06**: 20 local tests, Python/PowerShell/guide-link checks and skill validation passed. New-project read-only Pi setup returned `issues: []`, with no capture active. [Evidence](../docs/evidence/2026-09-06-migration/README.md).

## P0 - repository structure foundation (Codex)
- [x] Map every maintained laptop/Pi script and local test in README; link all document groups, templates, supplied research and the installed personal preparation skill.
- [x] Verify caller/reference coverage and exact duplicate files; preserve the single operator guide and scenario command reference. No orphaned maintained script or redundant copy was found.
- [x] Correct stale migration/standalone handoffs; distinguish ignored local output from curated versioned evidence. Preserve raw sessions and the supplied DOCX.
- [x] Review Git exclusions, documentation links, local regression checks and publication contents for the user-authorized foundation commit/push. [Audit handoff](../docs/scratchpads/rig_readiness_scratchpad.md).

## P1 - confirm daily readiness in the new project
- [x] Human/Codex: fresh preparation here on 2026-09-06 passed all seven streams and verified ready PowerShell in sensor_recording. Run rig_20260906_171305_1b8cbe4f. [Evidence](../docs/evidence/2026-09-06-dual-audio/README.md). Repeat as normal at each new operating session.
- [ ] Human: review camera framing, thermal view and sound; observe sensor response to controlled environmental changes. Record limitations and test conditions.
- [ ] Human/Codex: verify laptop/Pi cold-start and hotspot reconnection; preserve access through existing network profiles.
- [ ] Human/Codex: at the company, verify laptop internet/hotspot sharing and Pi Tailscale/SSH using the same workflow. Company network has not yet been tested.

## P2 - first robot experiments
- [ ] Human: photograph/label the installed harness and camera socket; secure mounts, strain relief, power and clear sensor views/airflow.
- [ ] Human/Codex: record a stationary mounted baseline; retain session/run IDs and mounting/environment notes, inspect all seven streams.
- [ ] Human/Codex: record a short human-operated movement test; inspect vibration, data gaps, framing and sound. Robot movement remains the human's responsibility.
- [ ] Human/Codex: copy selected completed sessions by USB or requested network transfer, verify files and keep Pi originals until verification succeeds.
- [ ] Human/Codex: decide the next research scope from these results, including whether the observed ~1 Hz thermal rate meets the experiment's needs. Calibration and wider robot/inference integration remain separate work.

## Handoff

Migration is complete. Fresh seven-stream home preparation subsequently passed on 2026-09-06 with a ready terminal; see dual-audio evidence. Next are company/robot mounting and acoustic acceptance plus human camera/thermal review. Migration-era evidence remains historical; company-network and robot-mounted tests are still pending.
