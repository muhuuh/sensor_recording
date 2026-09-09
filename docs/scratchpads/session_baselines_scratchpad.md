# Session archive and baseline handoff

Updated: 2026-09-09. Status: baseline/archive phase complete; scientific follow-up transferred.
[Completed backlog](../../plans/session_baselines_backlog.md), [study](../../studies/robot-baseline/README.md).

## Current handoff

The user-requested new [robot feasibility scratchpad](robot_feasibility_scratchpad.md) and [backlog](../../plans/robot_feasibility_backlog.md) now own cooking observability and burning comparisons. The existing study remains the scientific owner. Analysis has not started and awaits the user's plan review.

September8 baseline archive:201files/286,603,080bytes, every USB-to-laptop SHA-256 verified; Pi-to-USB identity was not independently verified for those two sessions. Full raw folders, selected result and original two-input configuration remain unchanged. Conditions: running robot without cooking, same settings/positions, cooled enclosure open for a long time before the first run and closed before the second; exact timings/fan cycles unknown. Imaging excluded; gas drift and humidity disagreement limit interpretation.

September9 cooking archive: all five supplied non-vision USB subsets imported and registered,55files/1,091,640,048bytes. Included paths/sizes/hashes match USB and the recorded Pi source manifest; USB rechecked unchanged. Complete originals were recorded as preserved on Pi. Raw files, metadata/logs and capture failures are preserved; no live Pi check was needed. [Cooking manifest](../../studies/robot-baseline/cooking_input_manifest.json) indexes retained proof. Exact conditions and prior checks are in [study context](../../studies/robot-baseline/README.md#september-9-cooking-sessions-awaiting-comparison)/study.json; event observations are in [the shared table](../session_events.csv).

Current hardware/shutdown state remains in the [rig handoff](rig_readiness_scratchpad.md#current-handoff); this import does not update or imply a live Pi state.

## Reproduction and limits

The [retained report](../../studies/robot-baseline/results/2026-09-08-no-cooking/README.md) owns numerical findings; do not copy those tables into handoffs. [study.json](../../studies/robot-baseline/study.json) names inputs, hash manifest, current result and selected local run. [analyze.py](../../studies/robot-baseline/analyze.py) is the single implementation. It runs saved-capture validation itself and verifies raw hashes before/after. Useful output: report JSON, two figures, per-mic level timelines/noise spectra and exact code/config/environment provenance. No notebook, duplicated whole-statistics CSV, persistent plotting cache or success-log mirror is needed.

All prior baseline JSON values were reproduced exactly in two fresh runs before this final pruning; the selected lean run baseline-20260908 now matches that same retained JSON exactly and all raw hashes still match. Camera/thermal data still pass integrity checks, but no camera contact sheet/thermal chart is generated for this study. Existing excluded derivatives and prior source versions are preserved only in the one-time recovery ZIP.

Retain separate full-run, after30s and late30s sensor windows; after5s audio excludes the observed I2S transient. Empirical quantiles are not confidence intervals; gas is resistance, dBFS is not SPL, device clocks are not sample-synchronized. Profiles may include speech/handling; denoising remains a later derivative/listening experiment. For Git-ignore audits on Windows use binary NUL-delimited git check-ignore input; text-mode CRLF once produced false unmatched paths.
