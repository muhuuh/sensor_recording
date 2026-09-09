# Recording project migration - 2026-09-06

This is the historical migration record. Fresh preparation was subsequently completed with both microphones: [seven-stream verification](../2026-09-06-dual-audio/README.md). Use the active backlog/scratchpad for the current handoff.

The operator guide was already present in sensor_recording/docs/descriptions when inspected. Its old laptop paths and missing helper references were updated in place. The copied unrelated Afileon AGENTS/MEMORY content was replaced with this project's scope and continuity rules. The supplied Adaptive Sensoric Cooking DOCX was preserved unchanged.

Twelve recording helper/test files were copied from the older cooking repository. Their initial byte hashes and the original destination file hashes are in [source_manifest.json](source_manifest.json). The new controller's fetch removes only its call to cooking's preprocessing CLI; complete-file hash checks, six-stream raw checks and preview generation remain. Focused regression tests cover transfer success and validation failure. No model/training code, historical bulk raw sessions or credentials were imported.

The personal [prepare-pi-recording skill](C:/Users/valen/.codex/skills/prepare-pi-recording/SKILL.md) now targets sensor_recording. Its implicit invocation remains enabled. The Codex project was already registered at this path. Pi installation, hostname, stored sessions and network configuration were not moved or changed by the migration.

## Historical bench evidence - not a fresh run here

- The cooking repository's September 5-6 bench work established timed/manual capture, viewer-disconnect survival, clean stop, completed-file transfer guards and file hash checks. The thermal startup checkerboard correction and measured-value snapshots were already deployed.
- CookingRig hotspot automatic rejoin after off/on passed at home. A 30-second capture produced 37 files / 35,285,679 bytes with matching hashes and all six raw streams passing. This was not a cold reboot or a company-network test.
- The most recent inherited preparation is [historical_preparation.json](historical_preparation.json), with [historical_validation.json](historical_validation.json): run rig_20260906_133158_1c967071, session_20260906_133159; BME29, SCD5, thermal29, PMS22, camera29, audio28.5s. All six passed, with zero reported read errors. Raw sessions stayed on the Pi.
- Those JSON files retain their original cooking paths and historical terminal details deliberately. They are evidence of the old run, not proof that a new ready terminal was opened by this migration. Combined thermal rate was about 1.05 Hz; calibration, framing and sound still need human review.

Original detailed records remain in the historical cooking repository under output/rig_restart_20260905, output/rig_windows_20260906, output/rig_hotspot_20260906 and output/rig_preparation. Routine operation from sensor_recording does not depend on those folders.

## Migration verification

- **20 local unit tests passed** from sensor_recording: controller recording/transfer guards, snapshots, preparation behavior, and the new fetch success/validation-failure regression cases. Mocked unit-test output mentioning captures is not live hardware work.
- Python syntax and preparation --help passed. PowerShell parsing passed all 3 helpers and 9 guide command blocks. Installed skill frontmatter validation passed; its canonical path is the new project and implicit invocation remains enabled.
- [Local checks and environment](local_checks.json): documentation links/anchors valid, one 1-7 operator sequence, and supplied DOCX hash unchanged. Existing dependencies were reused; none installed.
- **Live read-only check from sensor_recording passed:** rig_control.py check exited 0, issues=[], capture_pids=[]. It found the existing Pi recorder, snapshot support, microphone, camera and signed-in desktop service. This confirms the new project's SSH/controller path works, not a new six-stream recording result.
- [Verification summary and final helper hashes](verification.json) distinguish migrated files from the two deliberately adapted controller/test files.
- No capture, raw download, network change, Pi installation change, new ready terminal, robot operation, Git initialization, commit or push was performed for this migration. The supplied research DOCX and historical source repository code remain intact.

The migration's next step, fresh preparation in this project, was subsequently completed in the seven-stream test linked above. Human observation and company/robot tests remain in the [active backlog](../../../../plans/rig_readiness_backlog.md). Current handoff: [working scratchpad](../../../scratchpads/rig_readiness_scratchpad.md).
