# Operational evidence index

Start here to find retained hardware/software verification by topic. Scientific questions and their results live in the [study index](../../studies/README.md); full recordings are listed in the [session catalog](../sessions.csv). Daily instructions belong only in the [operator guide](../descriptions/sensor_rig_restart_guide.md).

## Creation and retention rules

- Reuse an existing topic below. Add a topic only for a distinct maintained subsystem or operational decision; add its row here and update the repository structure checks in the same change.
- Create a dated package only when a completed validation or incident provides evidence needed to support a decision. Routine diagnostics remain in ignored `output/operations/`. A single new observation usually belongs in the existing package or task notes.
- Every package needs an entry below naming the question, conclusion, limitations and source runs. A package README explains several related assets; it is a report, not another agent or operator instruction file. A single JSON needs an index description, not an extra README.
- Preserve original evidence and mark its date/scope. A later result supersedes a conclusion through this index/current handoff; never quietly reinterpret an old experiment. Keep compact measurements and provenance; raw media, complete logs, dependencies and installers stay outside versioned evidence.
- Retain evidence while a decision/result cites it. Remove or merge only after checking incoming references and preserving any unique provenance. Git-ignore status is not permission to delete local results.

## Rig readiness

Current: seven-stream short captures pass; power-bank undervoltage and automatic clock synchronization remain unresolved. Latest operating state and routine preparation reports belong to the [current handoff](../scratchpads/rig_readiness_scratchpad.md#current-handoff).

The separate [Codex repository connection incident](../scratchpads/rig_readiness_scratchpad.md#codex-repository-association-diagnosis---2026-09-08), task RR-CODEX, records the desktop-account Git ownership failure, exact-path trust fix and pending guarded removal of the historical cooking attachment. App-recovery backups/helpers stay outside this repository; its handoff identifies their location and verification status.

| Package | Question and result | Scope / next source |
| --- | --- | --- |
| [September 6 migration](rig-readiness/2026-09-06-migration/README.md) | Does the new project preserve the operating workflow? Local/read-only migration checks passed | Inherited six-stream data is historical; later integration below supersedes stream count |
| [September 6 dual audio](rig-readiness/2026-09-06-dual-audio/README.md) | Can both microphones record with the other sensors? Seven-stream preparation passed | Short home test; no robot acoustic acceptance |
| [September 8 onsite checks](rig-readiness/2026-09-08-onsite-checks) | Company connection, wiring, microphone controls, reconnections and two saved robot sessions | Eight records below; later user context and interpretation belong to the baseline study |

September 8 records, in order: [first connection](rig-readiness/2026-09-08-onsite-checks/preplacement_check.json), [PMS/wiring follow-up](rig-readiness/2026-09-08-onsite-checks/repeat_after_pms_connection.json), [preparation handoff](rig-readiness/2026-09-08-onsite-checks/ready_handoff.json), [RODE controls](rig-readiness/2026-09-08-onsite-checks/rode_controls_ready.json), [connection changes](rig-readiness/2026-09-08-onsite-checks/after_connection_changes.json), [relocation/power](rig-readiness/2026-09-08-onsite-checks/after_robot_reconnection.json), [two-minute session](rig-readiness/2026-09-08-onsite-checks/powerbank_two_minute.json), [one-minute session](rig-readiness/2026-09-08-onsite-checks/powerbank_one_minute_repeat.json).

The older records' unknown robot condition was later clarified: robot running, no cooking, unchanged settings/positions, different cooling history, cameras not set up. [Retained interpretation](../../studies/robot-baseline/results/2026-09-08-no-cooking/README.md). Old powered-on handoffs are historical; use the current handoff above.

## Microphone

Current: both saved robot references used +12 dB and had no clipping. Background profiles are provisional; cooking separation and listening acceptance remain untested. [Current microphone handoff](../scratchpads/usb_microphone_scratchpad.md#current-handoff).

| Package | Question and result | Limitations |
| --- | --- | --- |
| [September 6 standalone tests](microphone/2026-09-06-usb-microphone/README.md) | USB format, gain and listening validation before integration; later front/side trial | Speech samples differed, so no measured directional rejection. Robot controls are in the September 8 rig package above |

## Historical local path lookup

Current knowledge is in the guide, study reports and indexed evidence above. Closed troubleshooting files, old run reports/previews, source-recovery copies and full former handoffs are preserved in one ignored local file: `output/tmp/recovery-20260908.zip`. This is a one-time recovery snapshot after the guide incident, not the normal output layout or a daily archiving rule. `_inventory.json` inside lists every member's original repository-relative path, size and SHA-256; extract only the needed member into OS temp for investigation. The archive also contains the complete pre-simplification guide/notes. Raw session originals and the installed environment were not included or modified.

Historical JSON evidence retains paths used at capture time. For older sensor_recording paths, translate the prefix below, then look up that member inside the archive. For paths already beginning `output/operations/` or `output/tmp/`, use the path directly. Historical cooking-repository paths are unaffected.

| Original prefix | Archive member prefix |
| --- | --- |
| `output/rig_control/` | `output/operations/control/` |
| `output/rig_preparation/` | `output/operations/preparation/` |
| `output/usb_microphone/` | `output/operations/microphone/` |
| `output/microphone/` | `output/operations/microphone/history/` |
| `output/onsite_checks/` | `output/operations/onsite-checks/` |
| `output/baseline/2026-09-08/` | `output/studies/robot-baseline/legacy-2026-09-08/` |
| `output/repo_structure/` | `output/tmp/repo-structure/` |
| `output/codex_project_repair/` | `output/tmp/codex-project-repair/` |
| `output/software/` | `output/tmp/software/` |

Archive retention is explicit in local `output/tmp/retention.json`: keep it until cleanup is accepted and unique history/previews are safely backed up. It is not required for normal recording or reproducing the retained baseline. Essential conclusions remain in versionable docs/results; this local ZIP is neither committed nor uploaded. Future standalone tests use generic `output/operations/diagnostics/<test-id>/`; the old day/sensor-specific output folders are retired.
