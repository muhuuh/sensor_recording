# Session archives and baseline phase

Updated: 2026-09-09. Status: completed for baseline/archive scope; further analysis transferred.
[Handoff](../docs/scratchpads/session_baselines_scratchpad.md), [study](../studies/robot-baseline/README.md).

## Completed

- [x] Import both September8 USB sessions; verify all201 files/286,603,080bytes and Git exclusions; preserve originals.
- [x] Validate seven baseline streams and retain descriptive background findings and human context. Cooling/gas drift, humidity disagreement and excluded imaging remain explicit limitations.
- [x] Retain input hashes, one reproducible baseline implementation, explicit configuration and a selected result; retire duplicate companions and unneeded generated files.
- [x] Preserve all five September9 cooking originals on Pi; user-requested non-vision USB transfer verified with omissions, corrected context and capture-error flags.
- [x] Import all five supplied USB subsets to the laptop:55files/1,091,640,048bytes. Verify every included path/size/SHA-256 against USB and recorded Pi manifest; recheck USB unchanged; register exact IDs/scope. [Cooking import manifest](../studies/robot-baseline/cooking_input_manifest.json).
- [x] Record corrected onset/geometry and human burning observations in the [catalog](../docs/sessions.csv), study context and [shared events](../docs/session_events.csv).

## Remaining work transferred, not completed

The user requested a new planning pair for the feasibility phase. [Robot feasibility backlog](robot_feasibility_backlog.md) now owns cooking-versus-background comparison, uncertain event timing, session3/4 audio-loss handling, burning-case comparisons and conditional noise suppression. Analysis awaits user review; none of those tasks is marked scientifically complete here.

Hardware reliability, humidity calibration, imaging anomalies and physical acceptance remain with [rig readiness](rig_readiness_backlog.md). Imaging is outside the imported feasibility subset. A controlled directionality/replay test is a conditional follow-up only if existing recordings cannot answer the acoustic question.

Reuse the same scientific study and raw catalog. This completed phase remains indexed for retrieval and does not carry a competing active comparison checklist.
