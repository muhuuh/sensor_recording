# Rig readiness

Updated: 2026-09-10. Status: active. [Current handoff](../docs/scratchpads/rig_readiness_scratchpad.md#current-handoff).

## Outcome

Reliable seven-stream recording with the human controlling the real cooking session. Software/file checks are separate from power, calibration, framing/listening and full-cycle acceptance.

## P0 - next real cooking session

- Current handoff (September9): all five Pi originals preserved; non-vision USB copies verified (55files/1.09GB), safely ejected. Requested shutdown sent after live idle/USB checks and disk sync; SSH closed before acknowledgment and Pi is now unreachable. Await human physical confirmation before hotspot Off; do not equate timeout with confirmed shutdown. Startup retries documented;55 local tests passed, fresh-boot behavior untested. Canonical context/receipts in study.json.
- [ ] Human/Codex: correct/recheck power-bank undervoltage; require stable power through the diagnostic. Preserve any existing capture before changes.
- [x] Codex: verify actual hotspot/SSH membership, idle state, UTC/NTP and selected RODE gain/processing evidence after startup. September9 clock corrected,12dB reapplied, diagnostic passed and manual-test terminal opened; repeat checks after any reboot/reconnection.
- [x] Codex: start real recording on explicit user request; proposed additional human30s test superseded by that instruction. Existing diagnostic supplied basic seven-stream validation.
- [x] Human/Codex: cooking finished; recording stopped/saved on request and all seven saved streams validated on Pi.
- [x] Codex: second cooking recording stopped/saved on request; generic validation passed and isolated thermal outlier separately flagged.
- [x] Codex: third stopped and files preserved/synced; saved validation completed with audio-overrun failure and thermal anomaly explicitly retained, not marked clean.
- [x] Codex: fourth stopped on request, files preserved/synced and validated; both audio overruns explicitly flagged, not marked clean.
- [x] Codex: fifth stopped/saved/synced, seven streams validated; no logged audio errors/clipping.
- [ ] Finish current pack-away: obtain physical shutdown confirmation after lost SSH acknowledgment, then turn CookingRig Off and verify. Transfer is already complete and USB safely ejected.
- [ ] Human: provide cooking stages/recipe and mounting/settings changes for interpretation.
- [x] Codex: requested laptop import completed and catalogued; five non-vision subsets verified. Comparison now belongs to the [proposed robot feasibility backlog](robot_feasibility_backlog.md); analysis awaits user review.

## P1 - reliability and acceptance

- [x] Improve premature connection failure:300s boot/Wi-Fi/SSH retry and fresh hotspot membership; immediate capture/auth/host-key guards and60s switch/90s rollback preserved.55 tests pass; physical fresh-boot verification pending.
- [ ] Investigate both-microphone overruns and episodic thermal anomalies; bring I2S log/metadata and thermal temporal plausibility into saved-data validation. Generic I2S/thermal passes missed issues found in manual review; preserve failed captures and do not infer power causation without evidence.
- [ ] Resolve automatic clock/gain persistence or retain explicit startup checks as the operating requirement.
- [ ] Establish full-cycle endurance and physical/listening suitability; camera setup was outside the first baseline, so evaluate only when actually mounted/used.
- [ ] Review humidity disagreement/calibration and thermal1Hz vs4Hz target when the research question needs them.
- [ ] RR-CODEX: repair the recurring Codex Git target, authorized September10. Prerequisite: compare Git under the sandbox and actual desktop account, inspect project roots/task assignments and preserve backups. Deliverable: only sensor_recording/main/muhuuh/sensor_recording appears for this project, with persistent configuration and visible Environment confirmation. Both ownership rejection and the old attachment require repair. [Investigation](../docs/scratchpads/rig_readiness_scratchpad.md#codex-repository-association-diagnosis---2026-09-08).
  - [x] September10: local checkout clean on main with canonical fetch/push origin; saved global JSON again contains cooking as the second project root. User reports recurrence after full restarts; earlier repair is not accepted as complete.
  - [x] September10: reproduce Git's dubious-ownership rejection as valen; .git is owned by CodexSandboxOffline. Back up user Git configuration and app state, then add only this checkout to valen's global safe.directory. Git recognizes main and canonical fetch/push remote; the running app now lists Sensor_recording as a Git project. No app-state rewrite/restart, branch change or commit/push was needed.
  - [x] September10: canonical GitHub main is readable through normal Windows Git. Eight task assignments are preserved. User screenshot confirms sensor_recording now appears, alongside stale cooking; UI acceptance has not passed.
  - [x] Prepare and dry-run guarded one-time removal while Codex is stopped: remove cooking only from this project's roots and one inherited task's writable roots, preserve every other JSON value and all task assignments, assert existing SQLite root is correct, back up latest state and update both primary/fallback JSON atomically. Self-tests pass under sandbox and desktop user; helper itself lives with the local app-recovery backup, not as a maintained rig command.
  - [x] Rearm helper on user request September10 at09:35 Europe/Berlin: first attempt expired without changes; no duplicate process; unchanged helper preflight passed and fresh WAITING_FOR_CODEX_EXIT confirmed. Current30-minute window ends about10:05. No attachment mutation yet.
  - [ ] User explicitly delegated app closure September10; Codex prepares guarded delayed stop of the exact desktop writer, preserving the waiting helper. Helper then applies repair, reopens and checks persistence. Verify closure/repair markers and visible Environment shows only sensor_recording/main/canonical origin. Do not mark complete from a launched helper alone.
  - [x] September10 completion review of work performed:64 local regression checks, helper dry-runs, exact Git-config diff and git diff --check pass; navigation and affected footprint reviewed. Actual attachment installation/post-restart/UI acceptance remain pending. No commit/push test is authorized.

## Completed foundation

- [x] Standalone sensor_recording project and preserved research context; Windows/Pi installation boundary unchanged. [Migration](../docs/evidence/rig-readiness/2026-09-06-migration/README.md).
- [x] Seven-stream capture with both microphones, protected stop/save/transfer, mounted handoff and symmetric hotspot shutdown. [Integration](../docs/evidence/rig-readiness/2026-09-06-dual-audio/README.md), [onsite evidence index](../docs/evidence/README.md#rig-readiness).
- [x] Two no-cooking robot sessions archived/validated; user conditions captured. [Study](../studies/robot-baseline/README.md).
- [x] Operator guide recovered from Git plus later edits and reconciled against September8 findings; source of disappearance unknown.
- [x] Whole-repository necessity/lifecycle review: code/docs/results/output inventoried; duplicate histories/exports retired, closed artifacts archived with verified hashes; generation paths and rules simplified. [Repair record](../docs/scratchpads/rig_readiness_scratchpad.md#repository-structure-review---2026-09-08).
- [x] Final lean-run values identical;201 raw files/guide/research preserved;51 regression and structure tests pass. Output retains17 selected artifacts plus one recovery ZIP and its retention record.

No commit/push, hardware capture, Pi deployment or app-state mutation is part of the cleanup. Detailed completed checklists remain in the verified recovery archive; do not duplicate them here.
