# Robot cooking observability and burning feasibility

Status: proposed; analysis awaits user review
Updated: 2026-09-09
Scratchpad: [context and handoff](../docs/scratchpads/robot_feasibility_scratchpad.md)
Study: [robot background and cooking comparison](../studies/robot-baseline/README.md)

## Outcome and acceptance

Answer two questions using the recordings already collected:

1. **Cooking versus robot background:** can a person hear cooking, and can simple audio measurements distinguish it from the operating robot? Which microphone and recording conditions preserve useful cooking information?
2. **Burning versus ordinary cooking:** does the user-reported burning in September 9 session 4 have an audible or measurable signature different from comparable ordinary cooking? Do gas/particle measurements provide additional evidence?

This is a feasibility assessment. Deliver a separate verdict for each question: **promising evidence**, **inconclusive**, or **not observable under the tested conditions**, with linked intervals, measurements, counterexamples and limitations. Differences must survive basic checks for gain, robot activity, speech, geometry and capture faults to count as promising. A positive result justifies a larger labelled experiment; it does not prove that a robot burn detector will generalize. One reported burning session cannot establish sensitivity, false-alarm rate or predictive warning time.

The kitchen [source-of-truth document](<../docs/descriptions/Adaptive_Sensoric_Cooking_Source_of_Truth_v1.1 (2).docx>) motivates these questions. Its sections “Sensor and preprocessing lessons worth preserving” and “Audio as a dedicated research stream” support raw-first listening, per-session changes, fixed plot scales and cautious noise processing. Kitchen evidence is context, not robot validation.

## P0 - preserve inputs and agree the comparison

- [x] **Archive today's five USB folders.** Owner: Codex. September9:55files/1,091,640,048bytes verified by path/size/SHA-256 against USB and its recorded Pi transfer manifest; five catalog rows identify the non-vision subset. USB originals preserved and rechecked unchanged; baseline selection unchanged. [Import proof](../studies/robot-baseline/cooking_input_manifest.json). This is integrity verification, not signal analysis.
- [x] **Record the feasibility scope and proposed workflow.** Owner: Codex. This backlog and its scratchpad are the user-requested new task pair; the existing study remains the scientific owner. No model training or new study directory.
- [ ] **Review this plan.** Owner: Human. Analysis begins only after the user agrees how to proceed; importing and planning do not authorize starting the analysis in this turn.
- [ ] **Establish usable observations.** Owner: Human for recalled events/conditions; Codex for structured notes. Already recorded: sessions1/2/5 stayed free of burning; session4 burning began roughly60-120s into the recording, with early browning; session3 burning status unknown. Confirm the estimated time origin and obtain food/quantity, cooking onset, heat/stir/fan changes and speech/handling where available. Use the shared [event table](../docs/session_events.csv); retain unknowns and source/confidence. Do not label a whole session burnt or equate early browning with burning. Done when interval selection distinguishes observed states from uncertain ones; missing detail narrows conclusions without automatically blocking Q1.
- [ ] **Check data health and time references after approval.** Owner: Codex. Inventory the five imported modalities (two audio streams, BME680, SCD4x, PMS5003), file coverage, metadata, recorded gain, sample format/active channels, clipping, DC/startup behavior, logged errors, timestamp gaps and sensor validity. Reuse existing checks but distinguish intentional RGB/thermal omissions from capture faults; do not weaken normal seven-stream preparation. Pay particular attention to session 3/4 audio overruns: loss location and cross-stream alignment are uncertain. Done when every stream/interval has a usable, limited or unusable status with a reason; no faulty recording is silently discarded or treated as clean.

## P1 - answer the feasibility questions

Run these stages in order, recording progress in the scratchpad rather than creating a separate notebook/report for every stage.

### 1. Select comparable intervals

Owner: Codex with human event confirmation. Dependencies: P0 review, metadata and relevant stream checks.

- [ ] Use the two September 8 no-cooking references separately. Prefer verified pre-cooking portions of September 9 sessions 1, 3, 4 and 5 for a closer background comparison when long/stable enough. Session 2 started mid-cooking and used the farther pot; use it as a separately labelled distance case, not a matched reference.
- [ ] Select ordinary cooking and session 4 pre-burn/burn intervals using independent observations. Match food/stage, pot position, gain and machine activity where possible; document mismatches. Define inclusion/exclusion and window lengths before drawing conclusions. Start with several short listening excerpts, typically 10-20 seconds where available, plus full time context; do not select only the most striking peaks.
- [ ] Record source session/file, interval boundaries, time origin, condition, label source and quality status for each selected interval. Do not treat repeated windows from one run as independent cooking experiments. Do not force a precise audio-to-sensor alignment where loss/offsets are unresolved.
- [ ] Implement only the input/quality/interval support needed for this approved comparison in the existing study. The present two-session baseline runner assumes complete captures and is not ready for these subsets. Preserve the existing baseline configuration and outputs; use an explicit comparison configuration with recorded annotation hashes. Test admission of intentional non-vision subsets and retention of failed audio before calculating comparative findings.

Done when the comparison inputs are explicit and reproducible, with unmatched or uncertain cases identified.

### 2. Can we hear and measure cooking above robot noise?

Owner: Codex prepares excerpts/measurements; Human reviews audibility at a consistent playback level.

- [ ] Listen to original I2S and RODE excerpts separately across background and cooking. Describe recognisable cooking sounds, masking, robot cycles, speech and handling. Use neutral excerpt labels/order where practical, then reveal conditions; record uncertain judgments and negative examples. Keep original playback levels for amplitude comparison. Any loudness-matched listening copy must be clearly labelled and cannot demonstrate a physical level increase.
- [ ] Compare per-microphone level timelines, fixed-scale spectrograms and averaged spectra against relevant background variability. Start with a small descriptive set: RMS/peak dBFS, band energy, spectral centroid/flatness and transient rate if justified. Keep the same settings/scales across comparisons and show spread and overlap, not only averages. No calibrated SPL or true cooking-source SNR claim without a source reference.
- [ ] Check whether differences track cooking activity more plausibly than fan/motor changes, gain, distance, speech or microphone faults. Assess which microphone is useful; the ambient microphone may contain cooking too and is not automatically a pure noise reference.

Done when Q1 has original-audio examples, quantitative support or a clear limit, and a verdict per microphone/condition.

### 3. Does burning differ from ordinary cooking?

Owner: Codex for comparison; Human for independent burning context and listening.

- [ ] Prioritize session4's opening minutes: inspect the early browning period and the uncertain60-120s burning-onset region in full context, then any usable later burning. Compare with its earlier cooking where independently defensible and confirmed non-burning sessions1/5. Session2 is a secondary non-burning case because geometry/onset differ. Session3 is not a non-burning control unless its status is confirmed. The estimated onset bounds are not a precise boundary or the full burn duration.
- [ ] Apply the same audio descriptors and plot scales as Q1; investigate whether a difference is sustained or event-related rather than an isolated artifact. Evaluate the role of speech, stirring, robot activity and overruns. Without defensible burn timing, report only a session-level case contrast; do not invent onset or lead time.
- [ ] Compare particles, gas resistance, CO2, humidity and temperature around the selected intervals, showing raw units plus changes from the relevant local baseline, slopes, variability and plausible delays. Keep gas resistance distinct from calibrated VOC concentration; cooling, gas startup/drift, humidity disagreement, ventilation and slow environmental response can confound comparisons. Do not treat an isolated sensor spike as proof of burning. Imaging is excluded from this feasibility dataset.
- [ ] Identify whether another sensor supports an audio observation, supplies evidence when audio is masked, or adds no usable distinction. Keep same-session evolution separate from cross-session contrasts, and document overlaps/counterexamples. A cooking-state difference after burning and a warning before burning are different outcomes.

Done when Q2 has a bounded case assessment with independent label provenance and explicit capture/timing limitations. It may remain inconclusive even if Q1 is promising.

### 4. Try limited noise reduction only if it addresses a demonstrated problem

Owner: Codex with human listening review. Dependency: raw Q1/Q2 assessment; optional, not a prerequisite to an informative result.

- [ ] If robot masking prevents a useful answer, test one simple background-spectrum suppression method on derived copies using verified background intervals; document settings and compare with unprocessed audio at controlled playback levels. Reject processing that removes cooking cues or creates apparent burn differences. Do not subtract yesterday's waveform from today's recording.
- [ ] Consider a two-microphone reference method only if delay/drift, common robot noise and cooking leakage into the reference can be assessed. Existing independent clocks and overruns may rule it out for some data. Stop before complex source separation or method search when current inputs cannot validate the result.

Done when the trial answers whether limited processing helps preserve observable cooking information, or records why it is unnecessary/unjustified. No clean-source reconstruction claim without a clean reference.

### 5. Consolidate the decision

- [ ] **One retained feasibility result.** Owner: Codex. Report Q1 and Q2 separately, strongest and contrary examples, usable/excluded data, raw versus processed outcomes if tried, and what the current evidence cannot establish. Include a compact sensor/microphone usefulness table and exact provenance. Update the study index/current result after review; preserve the September 8 baseline result.
- [ ] **Agree the next investment.** Owner: Human with Codex recommendation. If promising, propose the smallest repeated, labelled capture set needed before modelling. If inconclusive, identify the missing timing, data quality, placement or acoustic control that would resolve it. If masked in the tested setup, identify a targeted placement/reference test. New recordings are proposals, not automatic prerequisites or automatically started experiments.

## P2 - deferred unless the feasibility outcome justifies it

- Model training, classifiers, neural source separation, hyperparameter searches and deployment.
- Claims of reliable burning detection or predictive lead time; these require independent events and broader evaluation.
- Additional sensor hardware, imaging restoration, controlled cooking-only/robot-off captures or microphone placement trials. Propose only when the existing-data review identifies the need.

## Artifact ownership and handoff

Raw sessions and [catalog](../docs/sessions.csv) remain the shared inputs. [Study configuration](../studies/robot-baseline/study.json) keeps the two-session baseline selected until a separately specified comparison is approved. Research/method choices and any later analysis code remain inside the existing study; runs write `output/studies/robot-baseline/<run-id>/` with selected intervals, annotation/config hashes, code/environment provenance and useful derivatives. Promote one reviewed report under the study's `results/`. No stage-specific study, notebook, sensor folder or evidence package is required.

Next action: review this backlog and the missing event context. **No cooking-data signal analysis or model work has been started.**
