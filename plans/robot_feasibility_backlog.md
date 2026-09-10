# Robot cooking observability and burning feasibility

Status: RF-A6.1 timing context recorded; event identification/comparison pending; analysis remains paused at user request
Updated: 2026-09-10
Scratchpad: [current handoff](../docs/scratchpads/robot_feasibility_scratchpad.md)
Study: [research, findings and run evidence](../studies/robot-baseline/README.md)

## Current position

**One first-pass run was executed on September9. Its computations are complete; the scientific questions are still open.** Completed calculations now have their own checked tasks instead of being buried inside unchecked interpretation tasks. A checked box means the named deliverable exists, not that a preprocessing method or feasibility claim has been validated.

| Stage | Completed work | Still required |
| --- | --- | --- |
| A: inputs, research and quality | Archive, initial research review, data-health assessment, software checks | Focused environmental-sensor research gaps and incomplete event context |
| B: cooking audio and comparable intervals | Shared implementation, audio features/plots and convenience excerpts | Interval selection, original-audio listening and source attribution |
| C: burning and other sensors | Environmental features/plots and preliminary case comparisons | Interpret comparable intervals, check confounders/counterexamples and combine evidence |
| D: optional processing | One suppression trial and a synchronization screen, generated too early | Establish need, validate references and evaluate preservation of cooking cues; possibly skip this branch |
| E: decision | No final feasibility report | Separate Q1/Q2 verdicts and next investment |

**Next when authorized:** RF-B4 -> RF-B5 -> RF-B6, using existing material to establish credible intervals and hear what caused the measured changes. RF-A7's focused method review is required before RF-C3's environmental interpretation. Then RF-C3/RF-C4 decide whether D is useful. Do not automatically rerun the first pipeline or continue its noise-reduction branch. No analysis, preprocessing or listening investigation is authorized by this documentation update.

**September10 timing clarification:** RF-A6.1 records variable delays between capture, notification and human initiation of the robot process. Begin RF-B4.1 with candidate-event review, then RF-B4.2/RF-B5 confirmation and RF-B4.3's comparison choice. Equal recording seconds are not equal cooking progress; C2 missed onset. See the [timing method and effects on existing findings](../studies/robot-baseline/README.md#recording-time-and-cooking-progress).

## Outcome and acceptance

Q1: can cooking be heard and measured above the operating robot, and under which microphone/recording conditions?

Q2: does the user-reported burning in C4 differ from comparable ordinary cooking in audio and/or environmental sensors?

For each, deliver **promising evidence**, **inconclusive**, or **not observable under the tested conditions**, with source intervals, measurements, contrary examples and limits. Account for gain, machine activity, speech, geometry and capture faults. One burning session cannot establish generalization, false-alarm rate or predictive warning time. The [earlier kitchen findings](../studies/robot-baseline/README.md#research-and-preprocessing-decisions) motivate the study; they do not validate a robot detector.

## A. Inputs, research and quality

Priority P0. Owner: Codex, with Human for physical observations and scope. These tasks establish what the data and proposed methods can support.

- [x] **RF-A1 - Import and catalogue the five cooking subsets.** September9:55 files /1,091,640,048 bytes verified against USB and recorded transfer hashes; originals preserved. [Import manifest](../studies/robot-baseline/cooking_input_manifest.json), [catalog](../docs/sessions.csv). Baseline selection unchanged; RGB/thermal exclusions intentional.
- [x] **RF-A2 - Record scope and available observations.** This backlog and [event table](../docs/session_events.csv): C1/C2/C5 non-burning, C4 onset estimated60-120s with early browning, C3 unknown; C2 alone farther away and starting mid-cooking. Available context is recorded; labels remain incomplete.
- [x] **RF-A3 - Review historical preprocessing and initial current sources.** [Research register](../studies/robot-baseline/README.md#research-and-preprocessing-decisions): historical code/hash and DOCX lessons, seven primary sources, reusable choices, cautions and deferred methods. Completed bounded review; no claim that all research or best-method selection is complete.
- [x] **RF-A4 - Assess capture quality and timing.** [Run quality](../output/studies/robot-baseline/feasibility-20260909/quality.json) with [F1 qualifications](../studies/robot-baseline/README.md#working-findings-and-decisions): all14 WAVs decoded, channel/DC/gain/clipping and three environmental streams checked. C3/C4 audio loss retained; C1 I2S audio second390 needs exclusion. Broad plausibility is not calibration.
- [x] **RF-A5 - Check calculation and repository contracts.** September9:64 local tests passed. Eight numerical/format/quality tests plus existing guide/link/catalog/output checks. Review fixes exclude startup/full-scale frames from future summaries and disable optional suppression by default. [Tests](../tests/test_feasibility.py), [validation record](../docs/scratchpads/robot_feasibility_scratchpad.md#validation-and-handoff-limits). The original full run predates these fixes; unit checks do not certify scientific usefulness.
- [ ] **RF-A6 - Resolve or bound missing event context.** Human supplies what is remembered; Codex records uncertainty. Cooking-start offsets, food/quantity, heat/stir/fan changes, speech/handling and the origin of recalled burn timing remain incomplete. Do not relabel C3 as normal or early browning as burning. Completion: RF-B4 identifies what is known and cannot be matched; unrecoverable detail narrows claims rather than blocking all work indefinitely.
  - [x] **RF-A6.1 - Record the September10 start-delay clarification and revise affected comparisons.** September10: variable SSH-notification/human/robot-start delays and C2's missed onset saved in existing event/catalog/study owners; [timing decision and B-D effects](../studies/robot-baseline/README.md#recording-time-and-cooking-progress) specify candidate versus confirmed anchors. [Completion review](../docs/scratchpads/robot_feasibility_scratchpad.md#current-completion-review): metadata/provenance, navigation and 64 local tests passed. Actual onset identification and listening remain pending; no new analysis.
- [ ] **RF-A7 - Complete the targeted environmental-method review.** Gaps from F3/F4: manufacturer guidance for PMS5003 response/range/humidity limits, BME680 heater/stabilization and gas interpretation, and SCD4x cadence/temperature-humidity offset/response. Relate guidance to recorded configuration before proposing corrections. Save sources, applicability and uncertainty in the existing research register. Required before RF-C3's physical interpretation; no new captures or processing implied.

## B. Cooking audio and comparable intervals

Priority P1. Owner: Codex for code/measurements and Human for audible-source/physical-context review. Dependency: RF-A2/RF-A4 for screening; RF-A6 must be resolved or explicitly bounded before accepting a scientific comparison.

- [x] **RF-B1 - Implement a reproducible seven-session screening path.** [Configuration](../studies/robot-baseline/feasibility.json), [methods](../studies/robot-baseline/feasibility.py), shared [entry point](../studies/robot-baseline/analyze.py). Explicit input/config/annotation/code provenance; retain non-vision scope and failed audio without weakening normal Pi checks. Current code and original-run snapshots remain distinct.
- [x] **RF-B2 - Generate first-pass audio descriptors and fixed-scale plots.** September9: RMS/DC/peak, power bands, spectral shape/flux and exploratory PCEN for both microphones. [Artifact mapping](../studies/robot-baseline/README.md#run-evidence-and-backlog-mapping), F2/F5. Computation complete; PCEN benefit and sound-source interpretation are unaccepted.
- [x] **RF-B3 - Prepare and index initial listening excerpts.** Two existing packs with original/DC-removed and experimental processed variants. Source/playback times and fixed gain are in the [listening index](../studies/robot-baseline/README.md#listening-review-and-next-experiment). Convenience excerpts, not a blind or stage-matched experiment; no listening judgment is complete.
- [ ] **RF-B4 - Select credible comparison intervals.** Use RF-B1-RF-B3/RF-A4 and available RF-A6 context. Keep background sessions B1/B2 separate; identify any verified same-day pre-cooking lead-in without assuming one exists. Separate C2's distance/onset. Include C4's onset uncertainty and later non-burning C1 activity, not only quiet controls. Record session/file/time origin, bounds, label source, quality and mismatch reasons before assessing separation. Reuse existing material first; any new excerpt needs a stated purpose.
  - [ ] **RF-B4.1 - Locate candidate event intervals in existing material.** Review the existing full-session audio descriptors/plots and originals as needed for C1/C3/C4/C5. Record candidate robot-cycle, food-contact or cooking-sound events separately; a signal change alone does not identify cooking onset. No automatic new feature pipeline.
  - [ ] **RF-B4.2 - Confirm or bound the anchor with RF-B5.** Use short listening intervals and human recognition where useful. Deliver one compact per-session timeline in the existing study: event meaning, original file/time origin, estimated interval, evidence, uncertainty and usable background/cooking intervals with microphone timing limitations. C2 has no captured cooking onset. Keep unconfirmed candidates separate from observed event labels; retain C4's burn-time origin as unresolved until clarified.
  - [ ] **RF-B4.3 - Choose and document the comparison basis.** Use time since the same verified event only where supported; a robot-cycle start is not automatically food contact. Preserve original time and use a derived event-relative axis without shifting raw files. If onset is unclear, compare justified within-session/stage intervals with explicit mismatch limits. Check plausible anchor bounds before accepting timing-dependent conclusions. No peak matching or time warping to manufacture normal/burning agreement or separation.
- [ ] **RF-B5 - Review original audio and identify sources.** Human listens at consistent levels to each microphone; Codex records observations and uncertainty. Identify cooking, robot cycles, speech and handling; use neutral ordering where practical and record negative examples. Use originals first. Loudness-matched copies cannot establish physical level differences.
- [ ] **RF-B6 - Assess Q1 with the selected intervals.** Reuse RF-B2 measurements; show overlap/spread and within-/cross-session limitations. Check whether differences reflect cooking rather than gain, geometry, robot activity or faults. Record a provisional verdict per microphone/condition. Add finer transient features only for a gap identified in RF-B5; no calibrated SPL or source-SNR claim without a reference.

RF-B6 uses RF-B4.3's comparison basis: credible background versus cooking intervals can answer observability without an exact shared onset. Any event-relative overlay must name the event and its uncertainty; equal recording time alone is insufficient.

Gate to C/D interpretation: source attribution and comparability are established, or their absence is explicitly recorded as an inference limit. An overview may suggest candidate intervals; it cannot validate its own labels. RF-B4/RF-B5 may refine each other before RF-B6 is accepted.

## C. Burning and environmental sensors

Priority P1. Owner: Codex, with Human for independent event context. RF-C1/RF-C2 are exploratory work already done; acceptance of RF-C3/RF-C4 depends on RF-A7 and RF-B4-RF-B6, or a documented reason an audio limitation does not affect a particular sensor comparison.

- [x] **RF-C1 - Generate environmental trajectories and temporal features.** September9: BME680/PMS5003/SCD4x raw values, log gas, opening-reference deltas, trailing medians/slopes and source-age/stale flags. [Artifact mapping](../studies/robot-baseline/README.md#run-evidence-and-backlog-mapping), F3/F4. Spikes/timestamps preserved; the opening reference is not verified cooking-free.
- [x] **RF-C2 - Record the preliminary case screen and counterexamples.** Existing [F1-F5 findings](../studies/robot-baseline/README.md#working-findings-and-decisions) and elapsed-window summaries document C4's measured contrasts, later C1 audio activity, possible C5 particle carry-over and environmental confounding. Numeric/visual screen complete; burning causation, exact onset and warning time remain unestablished.
- [ ] **RF-C3 - Reassess Q2 using credible intervals and sensor limits.** Review C4's early browning/onset range and later usable portions against C1/C5; C2 is secondary and C3 has unknown truth. Test particle rise/duration, PM1/PM2.5/PM10 consistency, prior-session context and humidity. Examine gas reference/startup sensitivity and temperature/RH/CO2/pressure context. Reuse existing features first; change processing only for an identified defect/question. Do not infer burn truth from a peak or precise delays from faulty audio.
- [ ] **RF-C4 - Assess what each modality adds.** Decide whether environmental changes support audio, reveal something when audio is masked or add no usable distinction. Preserve overlaps and contrary examples. Record a bounded Q2 assessment; a post-burn change is not an early warning. Multiple windows from the burning session are one case, not repeated experiments.

RF-C3/RF-C4 must account for variable cooking-start delays and different progress after any anchor. Keep physical sensor-response delays; do not align each modality to its own peak. C4's recalled burn-time origin remains uncertain. Reuse measurements for supported stage/within-session comparisons, retain unmatched-stage limits otherwise, and do not claim precise cross-sensor lead time from the existing faulty audio.

## D. Optional processing, only for a demonstrated need

Priority P1 conditional. Owner: Codex with Human listening. Dependency: B/C identify a masking problem or representation gap and a way to evaluate it. It is valid to close this branch as unnecessary.

- [x] **RF-D1 - Record the already-executed suppression trial and alignment screen.** September9: soft spectral mask, controlled-gain A/B packs and short correlation/coherence blocks generated. [Trial evidence](../output/studies/robot-baseline/feasibility-20260909/noise_trial.json), F5. **Executed out of order; not an accepted method.** Background intervals are unverified and delay peaks approach the search boundary. No two-microphone cancellation was performed.
- [ ] **RF-D2 - Decide whether processing is needed and evaluable.** Use RF-B5/RF-B6/RF-C4 to specify what is masked, which candidate could help, a valid reference and a success criterion. Review recorded research before searching again. Candidate: one simple mask; PCEN/EEMD/finer features only for a named representation gap. Do not choose by how attractive a processed plot looks.
- [ ] **RF-D3 - Evaluate or revise one justified candidate.** Examine the existing trial first if its inputs are suitable; otherwise explain the changed reference/method before a new run. Judge wanted-cue preservation, masking improvement and artifacts against originals and negative examples. Lower total RMS is not success. Reject removal of cooking cues or invented burn differences. No subtraction of separate-day waveforms.
- [ ] **RF-D4 - Resolve the two-microphone option or defer it.** Only if RF-D2 identifies need: assess wider delay bounds, drift, common noise and cooking leakage; unknown capture losses may prevent use. Existing correlation is a preliminary screen, not synchronization proof. Stop before complex separation if preservation cannot be evaluated.

RF-D2/RF-D3 require a verified suitable noise interval, not a fixed opening minute. RF-D4 concerns microphone clocks/losses within a recording; locating a common event across separate cooking sessions does not establish that synchronization.

## E. Consolidated feasibility decision

Priority P1. Owner: Codex for report; Human for next investment. Dependency: RF-B6/RF-C4 and either evaluated D results or an explicit decision to skip/defer D.

- [ ] **RF-E1 - Retain one reviewed feasibility result.** Separate Q1/Q2 verdicts, strongest/contrary examples, sensor/microphone usefulness, accepted/excluded data, methods and exact provenance. Promote a compact result under this study's `results/` and update the study index; preserve September8's baseline. Current F1-F5 are working findings, not this deliverable.
- [ ] **RF-E2 - Agree the next investment.** Propose the smallest useful follow-up based on RF-E1: repeated labelled captures if promising, or targeted timing/placement/acoustic checks if inconclusive. No automatically started experiments. Model training, neural separation, hyperparameter search, deployment and new hardware remain P2/deferred until justified.

## Repository maintenance for this phase

Priority P0 for the September10 instruction update; analysis stays paused. Owner: Codex. This related maintenance reuses the existing task pair and does not add a scientific experiment.

- [x] **RF-M1 - Require and apply a completion review without user reminders.** September10: updated [AGENTS](../AGENTS.md#mandatory-completion-review), aligned the existing backlog/scratchpad templates and discovery links, and clarified working-history versus durable-memory ownership. [Working checkpoint](../docs/scratchpads/robot_feasibility_scratchpad.md#working-checkpoints): manual task/placement/retrieval reconciliation, 64 local tests, template/task references, recorded run provenance and Git exclusions checked. Scientific evaluation tasks remain pending; no analysis run or new file/folder.

## Execution checkpoints and plan changes

Before each future experiment, record **task ID, question, input/interval selection, method/reference, prerequisite status and acceptance criterion** in the existing study. Afterward link run/evidence and finding IDs, qualify the result and review impact on A-E before selecting dependent work. If prerequisites are missing, resolve them or label a narrowly justified exploratory exception; never silently mark the downstream question complete. Normal calculation tests cannot certify source identity or field validity.

**September9 exception:** one run combined RF-A4/RF-B2/RF-C1/RF-C2 and RF-D1 before RF-B4/RF-B5. The task mapping was made explicit retrospectively on September10; it does not claim the original sequence was followed correctly. Raw preservation and recorded calculations remain useful. Raw-listening/source attribution and suppression validation were skipped and remain open. On September10 only documentation/provenance was audited; no recording-data processing was performed.

**Repeat or revise only for a recorded reason:** new labels/conditions, a calculation defect, a justified changed method, or new recordings. Name the prior run/finding, what changed, affected tasks and acceptance criterion. Change one meaningful factor at a time where possible. New interval labels usually call for existing-feature summaries, not full raw reprocessing. If interpretation changes without changed measurements, update the finding rather than create another run. Keep stable task/finding IDs and short dated revisions for material decisions; mark replaced conclusions superseded and link replacements instead of erasing history. Preserve negative results. A new chat or idea alone is not a rerun reason.

## Artifact ownership and handoff

Task IDs use the RF- prefix; recording labels B1/B2/C1-C5 are separate. The [repository map](../README.md#repository-map) remains authoritative. Raw sessions/catalog and shared events are inputs. The existing study README owns research, working findings, method decisions and the [artifact-to-task map](../studies/robot-baseline/README.md#run-evidence-and-backlog-mapping); its code owns calculations; ignored runs hold exact configurations, source snapshots and derivatives. This backlog owns task status/order; the scratchpad owns meaningful working attempts, reasoning and the current handoff. Selected reviewed reports go under the same study's `results/`. No new study, folder, notebook or per-run README is needed for this correction.

**Stop point:** planning/documentation only until the user asks to resume. Next planned work is RF-B4/RF-B5, with RF-A7 before RF-C3; it is not another automatic preprocessing run.
