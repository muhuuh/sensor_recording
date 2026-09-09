# Rig readiness

Updated: 2026-09-09. Status: active. [Current handoff](../docs/scratchpads/rig_readiness_scratchpad.md#current-handoff).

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
- [ ] Verify the earlier Codex project-root repair after app restart; exact continuation is in the scratchpad.

## Completed foundation

- [x] Standalone sensor_recording project and preserved research context; Windows/Pi installation boundary unchanged. [Migration](../docs/evidence/rig-readiness/2026-09-06-migration/README.md).
- [x] Seven-stream capture with both microphones, protected stop/save/transfer, mounted handoff and symmetric hotspot shutdown. [Integration](../docs/evidence/rig-readiness/2026-09-06-dual-audio/README.md), [onsite evidence index](../docs/evidence/README.md#rig-readiness).
- [x] Two no-cooking robot sessions archived/validated; user conditions captured. [Study](../studies/robot-baseline/README.md).
- [x] Operator guide recovered from Git plus later edits and reconciled against September8 findings; source of disappearance unknown.
- [x] Whole-repository necessity/lifecycle review: code/docs/results/output inventoried; duplicate histories/exports retired, closed artifacts archived with verified hashes; generation paths and rules simplified. [Repair record](../docs/scratchpads/rig_readiness_scratchpad.md#repository-structure-review---2026-09-08).
- [x] Final lean-run values identical;201 raw files/guide/research preserved;51 regression and structure tests pass. Output retains17 selected artifacts plus one recovery ZIP and its retention record.

No commit/push, hardware capture, Pi deployment or app-state mutation is part of the cleanup. Detailed completed checklists remain in the verified recovery archive; do not duplicate them here.
