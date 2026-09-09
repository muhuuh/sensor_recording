# Robot feasibility handoff

Updated: 2026-09-09
Status: proposed; analysis awaits user review
Backlog: [priorities and acceptance](../../plans/robot_feasibility_backlog.md)
Study: [robot background and cooking comparison](../../studies/robot-baseline/README.md)

## Goal and scope

Use the robot recordings to assess whether cooking audio survives robot noise and whether user-reported burning in session 4 is distinguishable from ordinary cooking using audio and supporting environmental sensors. This is evidence gathering for a later modelling decision, not model building. The user explicitly requested a new scratchpad/backlog for this feasibility phase; scientific inputs/code/results stay in the existing study. The earlier [baseline handoff](session_baselines_scratchpad.md) preserves completed baseline work.

## Current handoff

The USB import and plan preparation are authorized. Analysis must wait for the user's review of the proposed plan. No listening, signal-statistic calculation, sensor comparison, denoising or training is authorized in this turn. Reading source documents, transfer metadata and previous capture checks supports planning only.

Import complete:55files/1,091,640,048bytes from all five supplied folders match USB and recorded Pi transfer hashes; USB rechecked unchanged. All seven background/cooking sessions are catalogued with archive scope. [Cooking input manifest](../../studies/robot-baseline/cooking_input_manifest.json) links the original transfer manifest and receipt. No new scientific output was generated. Next: user reviews the prioritized plan. After review, begin with event/time context and stream validity, then select comparison intervals.

## Findings and evidence

- **Latest user intent:** feasibility first; determine whether cooking information is recoverable in the robot and whether burning differs before considering a model. No new algorithm or training project now.
- **Burning labels, latest user reply:** September9 **session4**, `session_20260909_145805`, started burning after approximately1-2minutes in the user's recollection and browned quite early. Store60-120s as an uncertain onset range, not the full burning interval; confirm time origin before precise alignment. The user expects early audible/measurable differences, which is a hypothesis, not our finding. Sessions1/2/5 are confirmed free of burning; session3 burning status remains unknown. Food/heat/stir details and exact duration/first observation are still unspecified. [Event table](../session_events.csv).
- **Inputs:** two September 8 background sessions plus five September 9 cooking sessions. Source IDs, corrected conditions and prior checks are in [study.json](../../studies/robot-baseline/study.json); imported files are indexed in the [catalog](../sessions.csv). The existing baseline result and its selected inputs must stay unchanged.
- **September 9 geometry/timing correction:** sessions 1/3/4/5 started shortly before cooking and used the same nearby pot; only session 2 started mid-cooking with a farther pot. This supersedes older both-farther/later-onset-unknown notes. Exact seconds/metres remain unknown. A start-before-cooking statement does not establish a usable stationary background interval.
- **Archive scope:** the laptop now contains the intentionally selected non-vision USB subset,11files per session: both WAVs and microphone metadata/logs, BME680/PMS5003/SCD4x CSVs, session metadata and recorder log. RGB/thermal were omitted because cameras were not placed. Complete originals were recorded as preserved on Pi; no live Pi claim is made during this laptop import. Do not call this a complete seven-stream laptop archive or a missing-camera capture failure.
- **Inherited capture checks, not newly analysed findings:** sessions 1/2/5 passed Pi file/basic-signal checks; sessions 3/4 logged overruns on both microphones despite readable unclipped WAVs. Reported minimum losses: session 3 I2S925ms/RODE855ms, session 4 I2S643ms/RODE648ms. Exact missing-sample positions/total loss are unresolved. All five used reported/read-back RODE12dB. Power-bank limitations remain. The thermal anomalies in sessions 2/3 belong to historical capture context; thermal is not an imported feasibility modality.
- **Baseline limits:** robot running without cooking, unchanged settings/positions between the two background runs, differing cooling history, cameras excluded. Gas drift, humidity disagreement and I2S startup transient matter. Cross-day background is informative but not guaranteed acoustically matched to today's robot activity.

## Earlier kitchen research and what transfers

Read the preserved [Adaptive Sensoric Cooking source of truth](<../descriptions/Adaptive_Sensoric_Cooking_Source_of_Truth_v1.1 (2).docx>) as historical research context, without modifying it or the cooking repository. Document SHA-256: `5aa57122d43ef5397b8cec740fd967178ec8e3af966115ab10f310f269af4356`.

The document reports a 19-session onion prototype and inference-time modality ablations: removing audio reduced state-model macro-F1 by12.05 percentage points; RGB had a larger effect and air/environment a smaller one. This supports investigating audio but does not establish audio-only burn detection or transfer to the robot. Its claim register C06 explicitly describes warning before visible burning as a working hypothesis.

Sections “Sensor and preprocessing lessons worth preserving” and “Audio as a dedicated research stream” motivate these planned choices: active-channel/DC checks; independently timestamped streams with health flags; fixed spectrogram scales; local changes/slopes rather than room-dependent absolute thresholds; original-versus-processed listening; and checking synchronization/reference leakage before noise cancellation. The proposed wet-to-dry spectral change is a hypothesis to test, not an established robot signature. The historical four-condition acoustic protocol may help a later controlled follow-up; it is not a requirement to repeat today's recordings before examining them.

## Decisions and rationale

- Keep Q1 observability and Q2 burning distinction as separate verdicts. Audible cooking does not guarantee a separable burn signal or a successful trained detector.
- Start with raw audio and a small descriptive feature set. Sensor comparisons support the interpretation. Optional simple suppression follows evidence of masking; no automatic preprocessing of originals.
- Use independently reported burning observations for comparison; algorithm candidates remain predictions. Preserve unknown event times, healthy/faulty intervals and contradictory examples. Do not infer burn truth from a spike and then use that spike as evidence of detection.
- Retain a single implementation in the existing study when approved. Its current runner accepts only one/two sessions, stops on failed capture validation and expects complete captures; do not run it unmodified on today's subset or bypass its errors. Later changes need explicit modality/quality/interval selection without weakening normal Pi checks.
- One burning session is a case study. Multiple windows are not independent burn events; this phase cannot estimate generalization, false alarms or predictive lead time.

## Validation and handoff limits

Import acceptance is complete path/size/SHA-256 identity and preservation, with imaging exclusions explicit. It is separate from future signal validity or physical interpretation. The source transfer manifest already has a recorded SHA-256 in study.json and full-Pi versus copied-file inventories; pin and check that manifest before accepting laptop copies.

Import used the maintained `rig_control.verify_copy` path/size/SHA-256 checker before and after copying, with no saved-capture signal analysis. The original USB manifest SHA-256 matched the preexisting study record (`9a1cb2b37821d2e2766d2895d90add99c09ffa122bf483a59a9779dbf6d23948`). One control output directory, keyed by that manifest hash, retains the exact source manifest and import receipt; this is transfer provenance, not a scientific result or a daily archive.

No raw-session analysis or live Pi operation has been performed for this planning phase. The backlog owns all future tasks.

Final local validation:56 regression tests passed, including catalog archive scope and event-source/time-basis checks. All256 files across the seven local sessions match their retained manifests (1,378,243,128bytes) and are individually Git-ignored. Baseline selection/result, existing scientific run count and supplied research DOCX are unchanged; no new scientific run, commit or push. `git diff --check` passed.
