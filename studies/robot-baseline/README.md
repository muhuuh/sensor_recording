# Robot background and cooking comparison

Question: how do gas, particles and each microphone change from a running robot without cooking to actual cooking?

**Selected result:** [September8 no-cooking reference](results/2026-09-08-no-cooking/README.md). The cooking comparison has [working findings and decisions](#working-findings-and-decisions), not a final feasibility verdict. Cameras were not set up and are excluded. [Catalog](../../docs/sessions.csv), [feasibility backlog](../../plans/robot_feasibility_backlog.md), [current handoff](../../docs/scratchpads/robot_feasibility_scratchpad.md).

Start with the [backlog status](../../plans/robot_feasibility_backlog.md#current-position), then [research coverage](#research-coverage-and-open-choices), [run-to-task mapping](#run-evidence-and-backlog-mapping) and findings below. `RF-` IDs identify backlog tasks; B1/B2/C1-C5 identify recordings. Analysis remains paused; September10 changes are documentation/provenance review only.

| File | Why it exists |
| --- | --- |
| [study.json](study.json) | Exact input IDs/conditions, methods, retained input hashes and pointers to the selected result/local run |
| [analyze.py](analyze.py) | Entry point, shared PCM/statistics helpers and original baseline calculations |
| [Result report](results/2026-09-08-no-cooking/README.md) | Interpretation, limitations, JSON measurements and two relevant figures |
| [Input manifest](results/2026-09-08-no-cooking/input_manifest.json) and [receipt](results/2026-09-08-no-cooking/import_receipt.json) | Complete201-file baseline import hashes and what the original verification established |
| [Cooking input manifest](cooking_input_manifest.json) |55 included-file hashes, archive scope and provenance for the five cooking subsets; import evidence, not an analysis result |
| [Observed events](../../docs/session_events.csv) | Human cooking/burning observations, source and timing uncertainty; shared across studies |
| [feasibility.json](feasibility.json) | Explicit seven-session comparison, time windows, filtering/normalization parameters and historical source provenance |
| [feasibility.py](feasibility.py) | Audio/sensor quality, features, cautious suppression and plots; invoked through analyze.py, with shared PCM/statistics helpers |

From repository root, `.venv/Scripts/python.exe -B studies/robot-baseline/analyze.py` creates a unique local run. It requires only the catalogued raw copies and [laptop dependencies](../../requirements-laptop.txt), not the USB/Pi, old output or recovery archive. Existing run destinations are refused. There is no separate notebook to maintain.

`output/studies/robot-baseline/<run-id>/run.json` records exact inputs/configuration, code hashes/source snapshots, package versions, artifacts and execution completion/failure. Execution completion does not mean scientific acceptance. Baseline runs retain per-session validation/audio measurements and two figures. Feasibility runs keep shared audio/sensor feature tables, cached spectra, quality and window summaries, and four overview figures. Optional listening trials retain two indexed WAV packs and their parameters. These have distinct purposes; no per-sensor/day study or duplicate notebook is needed. Raw data, large derivatives and runs remain ignored by Git.

The selected local background profiles are in run `baseline-20260908`, also named by study.json. They are useful derivatives, not a certified speech-free noise model. Reproduce a new run with `--run-id NAME`; review before selecting/promoting another result. Retained results are never overwritten by the runner. Previous equivalent runs are in the one-time recovery ZIP, not three competing active baselines.

The baseline mode compares one or two complete sessions. Feasibility mode explicitly selects all seven recordings and the five imported non-vision modalities; faulty audio is retained with quality limits. Normal seven-stream Pi validation is unchanged. A catalog row alone does not select a baseline. A verified no-cooking lead-in would be useful, but is not a required new experiment.

## Cooking comparison scope

The September9 request includes historical preprocessing lessons, current-method research, additional audio representations and all environmental sensors. Codex prematurely combined initial screening and an optional suppression trial before the planned raw-listening checkpoint. The user subsequently authorized finishing that first pass and explicitly required findings to drive the remaining plan. The backlog owns that sequence; a generated trial is not an accepted method.

The comparison entry point is `.venv/Scripts/python.exe -B studies/robot-baseline/analyze.py --config studies/robot-baseline/feasibility.json --run-id NAME`. It preserves the original two-input baseline configuration. Optional noise trials are now **off by default**; enable them only for a justified backlog experiment after the raw-audio review. No model training is included.

Research citations, evolving findings and method decisions live here; maintained calculations stay in this study's code; features/audio and exact run evidence stay in its ignored output. Promote one compact report under `results/` when the feasibility assessment is reviewed. This page provides the route to working evidence without asking readers to search output folders.

Use the shared [event-label rules](../../README.md#session-metadata-and-event-labels): human observations and algorithm candidates are different evidence. Keep gain, geometry, cooling, timing and capture-loss limits visible. Different traces alone do not establish a reliable detector or clean separation.

## September 9 cooking sessions awaiting comparison

All five USB subsets are imported in `raw_logs/pi_sessions/`: **55 files, 1,091,640,048 bytes**. Every included path/size/SHA-256 matched the USB and recorded Pi transfer hashes; the USB was rechecked unchanged. The pinned original transfer manifest and laptop receipt are retained in `output/operations/control/usb_import_9a1cb2b37821/`, indexed by the cooking input manifest. The September8 baseline selection/result is unchanged. The subsequent first analysis pass is recorded below.

These are **non-vision subsets**, not complete seven-stream laptop archives. Both microphones, environmental CSVs, metadata and logs are preserved. The user excluded `camera_frames/` and `mlx90640.npz` because cameras were not placed; complete originals were recorded as retained on Pi. No live Pi verification was performed for this import. The [catalog](../../docs/sessions.csv) records each archive's scope.

| September 9 session | ID | Human context | Previous Pi capture checks, not new analysis |
| --- | --- | --- | --- |
| 1 | `session_20260909_142638` | Same nearby pot; recording shortly before cooking; confirmed non-burning | About8m30s; file checks passed |
| 2 | `session_20260909_143744` | Farther pot; recording started mid-cooking; confirmed non-burning | About3m34s; file checks passed; historical thermal pixel anomaly |
| 3 | `session_20260909_144641` | Same nearby pot; recording shortly before cooking; burning status unknown | About8m12s readable audio; both microphones overran; historical whole thermal-frame anomaly |
| 4 | `session_20260909_145805` | Same nearby pot; recording shortly before cooking; burning estimated after60-120s, early browning | About7m02s readable audio; both microphones overran |
| 5 | `session_20260909_151314` | Same nearby pot; recording shortly before cooking; confirmed non-burning | About7m10s; file checks passed |

All five had reported/read-back RODE12dB; power limitations remain. Timing/geometry correction supersedes earlier both-farther and later-onset-unknown notes: only session2 had the farther pot and missed cooking onset. Exact cooking-start offsets and distances remain unknown. Session4 burning timing is approximate human recollection, not a measured boundary; early browning does not itself establish burning. User expectations of early audible/measurable differences are hypotheses for the feasibility assessment.

Exact run IDs, raw Pi paths, prior validation/transfer reports, audio-loss details and historical thermal anomalies remain in `study.json` under `pending_cooking_comparison`. Sessions3/4 cannot be treated as uninterrupted synchronized audio; retain uncertainty about loss location/duration. Thermal is excluded from this feasibility dataset, so its historical outliers are not evidence of burning. The [feasibility backlog](../../plans/robot_feasibility_backlog.md) owns task status; [baseline/archive handoff](../../docs/scratchpads/session_baselines_scratchpad.md) owns completed baseline work.

### Recording time and cooking progress

**September10 human context / RF-A6.1:** for C1/C3/C4/C5, Codex started capture through SSH, the user later read the recording-ready message, then told the robot owner to initiate the cooking process. Notification, reading and operator delays varied; their lengths are unknown. C2 was already cooking when capture began. The first minute and equal elapsed-time windows therefore do not identify equivalent cooking stages. The [event table](../../docs/session_events.csv) preserves the report with unknown offsets; it does not invent onset seconds.

**Planned method / RF-B4.1-RF-B4.3 and RF-B5:** inspect existing full-session descriptors/plots to locate candidate intervals, then use short original-audio listening checks and human recognition to identify the event. Robot-cycle start, food contact and audible cooking onset are different labels. Candidate signal changes stay separate from confirmed observations. Record source file, time origin, anchor interval and confidence. A verified common event can define a derived axis `event-relative time = recording time - event time`; preserve original timestamps and do not shift the raw recordings. This aligns that event only, not necessarily the subsequent cooking rate or food stage. Audio-file time must first be related to session time with known offsets/limits; C3/C4 capture losses prevent assuming precise continuous synchronization with other sensors. Never shift each sensor to its own peak, which would erase real response delays.

Exact common onset is not required to answer Q1 using credible background/cooking intervals. For Q2, compare comparable observed stages or within-session changes where possible; otherwise report unmatched-stage limits. Treat C2 as a separate, secondary case with missed onset and different pot distance; a later recognizable event may be labelled but cannot recover unrecorded cooking. Do not use the putative burning cue itself to align traces or infer burn truth. Test whether any timing-dependent interpretation survives plausible anchor bounds; decline precise lead-time claims if it does not. The recalled C4 60-120s burn timing still has an unconfirmed recording-versus-cooking origin and must not be silently shifted.

**Effect on existing work:** F2-F4 and the fixed elapsed windows remain descriptive measurements, not stage-matched evidence. No numeric result is changed by this context update. RF-B6/RF-C3 must use RF-B4's chosen comparison basis and limits; RF-D2/RF-D3 cannot use an opening segment as a noise reference until it is independently shown to be suitable. Cross-session event alignment is separate from RF-D4's within-recording microphone synchronization. Existing run/source/annotation snapshots stay unchanged; any later execution must record the updated annotation version. No alignment or new processing has been performed.

## Research and preprocessing decisions

Initial review completed September9, 2026 (RF-A3); coverage/status clarified September10 without a new literature search. Historical source: `C:/Users/valen/Documents/Code/cooking/scripts/data/cookprep.py`, SHA-256 `de70d7f2a60c24c0b797814348f3b3678e762a004cc7329f3edf355d7832bbdb`, with `instructions/plans/phase3/phase3_preprocessing_backlog.md` in that historical repository. It was read, not modified or executed. The following notes preserve the applicable lessons so subsequent work starts here rather than repeating the search.

The preserved [Adaptive Sensoric Cooking source of truth](<../../docs/descriptions/Adaptive_Sensoric_Cooking_Source_of_Truth_v1.1 (2).docx>), SHA-256 `5aa57122d43ef5397b8cec740fd967178ec8e3af966115ab10f310f269af4356`, reports a19-session onion prototype. Removing audio at inference reduced state-model macro-F1 by12.05 percentage points; RGB had a larger effect and air/environment a smaller one. That supports investigating audio, not audio-only burn detection or transfer to this robot. Claim C06 describes warning before visible burning as a working hypothesis.

Its sections “Sensor and preprocessing lessons worth preserving” and “Audio as a dedicated research stream” motivate channel/DC checks, timestamp/health flags, fixed plot scales, local deltas/slopes, raw-versus-processed listening and reference-leakage checks. The wet-to-dry spectral change remains a hypothesis. Its four-condition acoustic protocol is an option if the present data cannot resolve a question, not a requirement to repeat the captures before reviewing them.

| Historical lesson | Decision for these robot recordings |
| --- | --- |
| Select the live audio channel and remove DC before features | Reuse; I2S has a silent second channel and substantial DC. Add packed 24-bit decoding for RODE, unsupported by the historical reader. Keep 48kHz originals and native-band analysis. |
| High-pass rumble and compare time/frequency structure | Use a stateful first-order 20Hz high-pass as a transparent starting point. Preserve raw AC levels alongside it. Do not assume all low frequencies are unwanted robot noise. |
| Mel/PCEN and amplitude normalization | Keep physical full-scale levels and fixed plot scales. Historical per-window maximum dB normalization erases level differences; it is unsuitable for absolute comparisons. PCEN is an exploratory representation, not denoised audio. |
| Scalar deltas, rolling summaries and slopes | Retain raw units, opening-reference deltas, trailing 15s medians and 30s slopes on native timestamps. The opening 5-30s reference is explicitly not proven cooking-free. |
| Hampel spike replacement and centered smoothing | Do not copy as a default: a real particle burst could be removed, and centered filters use future values. Flag jumps, preserve raw spikes, and distinguish exploratory offline normalization from any future live pipeline. |
| Alignment and quality masks | Use source timestamps and explicit age/stale flags; a 1Hz held table does not increase the SCD4x sampling rate. Preserve capture-loss warnings and do not fabricate sample-accurate alignment. |

Primary sources reviewed September9 and how they affect the plan. Official function documentation was inspected; Noisereduce was reviewed as a methods paper; the frying study is based on its publisher abstract, SAM Audio on its abstract/project description, and the oven paper on its publisher abstract/available sections. These are not a systematic or exhaustive literature review, independent reproductions or proof of the best method for this rig:

| Source | Relevance and disposition |
| --- | --- |
| [SciPy Welch documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html) | Averaged spectral power is a simple auditable baseline. Use Hann2048/hop512 at48kHz, averaged per second; integrate density over frequency for band power. Power-weighted centroid/rolloff definitions are explicit, unlike mixed magnitude/power definitions in the historical code. |
| [librosa PCEN documentation, v0.11.0](https://librosa.org/doc/0.11.0/generated/librosa.pcen.html) | Automatic gain control plus compression can emphasize changes. Input magnitude, scale, temporal state and smoothing matter. The first pass uses a frequency-bin adaptation on square-root Welch density at1Hz, scale2^31 and10s smoothing; this is not the standard short-frame mel front end. No benefit has been accepted; evaluate only if raw descriptors leave a defined gap. |
| [Noisereduce paper, December2024](https://arxiv.org/abs/2412.17851) | Training-free stationary/nonstationary spectral gating is relevant to a limited suppression experiment. Our initial code uses a conservative Wiener-style mask, not that library. Require original-versus-processed listening and preservation of cooking transients; a lower total level alone is not success. |
| [SciPy coherence documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.coherence.html) | Coherence can screen shared frequency content. It cannot establish a pure noise reference or correct device drift by itself. Delay search, band selection and reference leakage must be resolved before two-microphone cancellation. |
| [Acoustic frying-endpoint study, April2025](https://www.sciencedirect.com/science/article/pii/S0023643825003688) | Publisher abstract describes EEMD and time/frequency features for chicken-steak doneness. It motivates a possible later representation comparison; it does not validate burning detection inside this robot. EEMD remains deferred until simpler features fail a specific criterion. |
| [SAM Audio, December2025](https://arxiv.org/abs/2512.18099) | General separation with text, visual or span prompts is a later candidate, not evidence of faithful cooking extraction here. No model downloaded or run. Require a reason to use it and an evaluation of target-sound preservation before any trial. |
| [Smart-oven electronic-nose study, 2026](https://www.sciencedirect.com/science/article/abs/pii/S0925400526007392) | Publisher page was available at review; its issue date is October15,2026. It uses four custom MOS sensors and a conditioned gas path, with window features. It supports inspecting gas dynamics and humidity context, not transferring its performance to our single BME680. No new hardware or classifier is proposed from this source alone. |

The useful version of the “similar wavelength” hypothesis is **repeatable frequency and temporal structure**. The background may have persistent tones while cooking changes broadband energy or transients. Frequency overlap means removing a band can remove cooking as well. Separate-day recordings are not phase-matched waveforms and cannot simply cancel each other by subtraction. Background-spectrum attenuation, descriptive features and source separation answer different questions and need different acceptance tests.

### Research coverage and open choices

**Enough is documented to design a cautious raw-audio review; the best preprocessing or extraction method has not been established.** Computational correctness, suitability for these signals, perceptual improvement and burn discrimination are separate checks.

| Method area | What is documented/decided | Open question and task |
| --- | --- | --- |
| Units, channels, DC, timestamps and validity | Engineering safeguards and tests; preserve originals and flags. Do not average the dead I2S channel into the live one or interpolate long sensor gaps. | Interval-specific exclusions are RF-B4; calibration remains unproven. |
| Basic audio descriptors | 48kHz, first-order20Hz high-pass, Welch2048/hop512, explicit power bands and fixed scales form a provisional reference method. These parameter choices were not optimized. | RF-B5/RF-B6 determine whether these descriptors capture audible cooking or nuisance events; only a defined gap justifies higher-resolution transient work. |
| Environmental features | Native timestamps, raw units/log gas, trailing summaries and source-age flags are implemented. Opening5-30s is a numerical reference, not a verified clean baseline; chosen smoothing/stale-age settings are provisional. | RF-A7 still needs sensor-specific manufacturer evidence about response, stabilization, humidity and range. RF-C3 then reviews reference/window sensitivity and carry-over. No established humidity correction is claimed. |
| PCEN | Formula/source, scale and one frequency-bin adaptation are documented; an exploratory plot exists. It is distinct from standard short-frame mel PCEN. | RF-D2/RF-D3 only if simpler views leave a useful unanswered question. Temporal resolution, scaling and sustained-cue preservation need evaluation; no accepted benefit yet. |
| Single-microphone noise attenuation | One conservative Wiener-style mask was generated; Noisereduce is a researched alternative, not the algorithm already run. | RF-D2 needs observed masking and a verified noise reference. RF-D3 assesses wanted-cue preservation/artifacts; no method can be selected from RMS attenuation alone. |
| Two-microphone or advanced separation | Delay/coherence limitations, cooking leakage and candidate EEMD/SAM approaches are recorded. Only a preliminary alignment screen was executed. | RF-D4 needs reference/delay/drift evidence if justified. Learned separation/EEMD remain deferred; research existence does not establish suitability or authorize execution. |

Reopen research for a named gap above, a failed acceptance check, new recording conditions or a material implementation/source change. Extend this register with the source/date, applicable lesson, choice and task impact. Keep a short dated superseding decision when a choice changes. Do not restart generic “best audio preprocessing” research for each session.

## Run evidence and backlog mapping

One scientific execution: **`feasibility-20260909`**, September9. Its artifacts remain under `output/studies/robot-baseline/feasibility-20260909/`. This is the correct home for generated evidence under the [repository contract](../../README.md#local-output-and-retained-evidence); this existing study owns the research and working interpretation. Nothing is promoted as a final cooking result under `results/` until RF-E1.

The following mapping is retrospective documentation of what actually ran, not a claim that every prerequisite was satisfied at the time. Each task is defined once in the [backlog](../../plans/robot_feasibility_backlog.md).

| Backlog task | Existing evidence/artifacts | Status and prerequisite limit |
| --- | --- | --- |
| RF-B1, with RF-A1/RF-A2 input lineage | [run.json](../../output/studies/robot-baseline/feasibility-20260909/run.json); `source/analyze.py`, `source/feasibility.py`, `source/session_events.csv` in that run | Records inputs, config, annotations, two code snapshots/hashes, package versions and completion. Exact computational provenance exists; completion is not scientific acceptance. |
| RF-A4 | [quality.json](../../output/studies/robot-baseline/feasibility-20260909/quality.json), F1 review qualifications | Data-health screen complete; overruns, startup and one clipped frame restrict later use. |
| RF-B2 | [audio_features.csv](../../output/studies/robot-baseline/feasibility-20260909/audio_features.csv), `spectra.npz`, `audio_comparison.png`, `spectral_comparison.png`, `time_frequency.png` in the run | Measurements/plots generated. F2/F5 refer to these. Comparable-interval/source review RF-B4/RF-B5 and PCEN benefit are pending. |
| RF-C1 | [sensor_features.csv](../../output/studies/robot-baseline/feasibility-20260909/sensor_features.csv), `sensor_comparison.png` | Environmental derivatives generated. F3/F4 interpretation still needs RF-A7/RF-C3. |
| RF-C2 | [summary.json](../../output/studies/robot-baseline/feasibility-20260909/summary.json) and F1-F5 below | Elapsed-window numerical/visual screen complete; exploratory contrasts are not verified food-stage or burn labels. |
| RF-B3 / RF-D1 | [noise_trial.json](../../output/studies/robot-baseline/feasibility-20260909/noise_trial.json), `rode_listening.wav`, `i2s_listening.wav` | Excerpts, suppression and alignment screen generated. Suppression ran before raw-listening/reference checks; validation RF-D2/RF-D3 remains open. No two-mic cancellation. |

**How to revisit this in a few weeks:** start at the finding ID, follow its artifact and task, then inspect the original run's config, input/annotation hashes and code snapshots. The current `feasibility.json`/code differ from the run after review fixes; running today's code is not an exact replay of that original execution. The immutable run captures the original parameters, while RF-A5/F1 describe corrections. September10 verified that all16 artifact paths exist and both source snapshots match their recorded hashes; no raw-data reprocessing was used for this audit.

**Review boundary:** source integrity and calculation tests support the recorded measurements, with documented defects/exclusions. They cannot establish what a sound represents or whether subtraction preserved cooking. RF-B4/RF-B5 and RF-D2/RF-D3 were not met before the first run; retaining that run as exploratory evidence is appropriate, treating it as a validated scientific conclusion is not. Future conclusions must show which prerequisites passed or explicitly narrow the claim.

For a later revision, add a compact dated entry here linking the prior run/finding, changed labels/method/conditions, task and acceptance criterion. Keep existing evidence distinguishable and mark superseded interpretations. Reuse features for interval-only changes; do not create a run, folder or file merely to record a changed opinion.

## Working findings and decisions

**Execution paused at the user's September9 request.** Preserve and document this first pass; further analysis/preprocessing and listening investigation remain planned until the user asks to resume.

**First pass:** [run provenance](../../output/studies/robot-baseline/feasibility-20260909/run.json), [quality](../../output/studies/robot-baseline/feasibility-20260909/quality.json), [window statistics](../../output/studies/robot-baseline/feasibility-20260909/summary.json). Raw hashes were verified before and after processing. The run generated4,478 one-second audio rows and29,294 sensor/metric grid rows, with all three environmental sensors. These are repeated observations, not independent experiments. Four plots were visually inspected; listening remains pending.

Interpret F2-F4 through the [variable start-delay qualification](#recording-time-and-cooking-progress): identical elapsed windows are not equivalent cooking stages. The measurements below are unchanged; stage-controlled interpretation remains pending in RF-B4/RF-B6/RF-C3.

The following findings were recorded September9 and mapped to explicit tasks on September10; they remain **provisional**. The recorded human onset range is60-120s; table windows are elapsed recording time, not confirmed food stages. B1/B2 remain separate references; C2 is the farther-pot case; C3 has unknown burning status.

| Finding / producing task | Evidence from this pass | Consequence for the plan | Revisit or repeat only when |
| --- | --- | --- | --- |
| F1: capture quality; RF-A4 | All14 WAVs decoded. C3/C4 retain overruns in both microphones (roughly0.6-0.9s minimum reported loss, unknown position). C1 I2S has two samples at/near full scale in audio second390, approximately session second392; RODE has none. | RF-A4 permits descriptive work but excludes that C1 I2S frame from decisive examples and limits C3/C4 timing claims in RF-B4/RF-C3/RF-D4. All sensor timestamps increase; broad validity gates pass, but calibration is unverified. PMS cadence varies and SCD samples about every5s. | Changed timing evidence, corrected parser/quality method, or a new capture. Recheck affected streams/windows, not every unrelated analysis. |
| F2: audio change in C4; RF-B2/RF-C2 | Median RODE high/low band ratio (4-16kHz versus100-1000Hz) changes from -23.34dB at30-60s to -2.98dB at120-180s. I2S also changes strongly. C1/C5 at120-180s are -22.13/-22.59dB on RODE. [Audio](../../output/studies/robot-baseline/feasibility-20260909/audio_comparison.png), [spectra](../../output/studies/robot-baseline/feasibility-20260909/spectral_comparison.png). | Prioritize RF-B4/RF-B5/RF-B6 before RF-C3: identify source/robot activity around this sustained change. It is a measured contrast, not yet an audible-cooking or burning conclusion. Ordinary C1 also develops high-frequency energy later: its180-240s ratio is -10.60dB. Include that counterexample rather than choosing only quiet controls. | Independent labels/source identification or better comparable intervals. Recalculate only affected interval summaries first; do not search for a threshold to separate these few sessions. |
| F3: particles respond strongly, with carry-over possible; RF-C1/RF-C2 | C4 PM2.5 medians:29µg/m³ at60-120s,43 at120-180s,559 at180-240s. Confirmed non-burning C5 already starts high (66 at5-30s) and declines (44 at180-240s). [Sensor trajectories](../../output/studies/robot-baseline/feasibility-20260909/sensor_comparison.png). These are instrument-reported values. | RF-A7/RF-C3 must address within-session rise/duration/slopes and prior-session context, not a universal concentration threshold. Possible residual aerosol/ventilation effects need checking. Review PM1/PM10 consistency and humidity context before a burn-specific claim. Audio-to-particle warning time is unresolved. | Better event/ventilation context or evidence that the rise is a sensor artifact. Test the specific explanation; new information may change the interpretation without requiring reprocessing raw files. |
| F4: environment and gas confounding; RF-C1/RF-C2 | Gas resistance rises early across cooking runs; C4 CO2 is about499-504ppm across30-240s, with no comparable abrupt change. BME temperature in cooking sessions is roughly10-12°C versus22-27°C in yesterday's references. BME/SCD humidity differs and startup evolution is substantial. | RF-A7/RF-C3: keep temperature/RH/CO2/pressure as context and gas resistance in raw/log/change form. Reassess gas with alternate reference windows and after startup only if a residual effect remains. Cooling and cross-day conditions prevent assigning every change to cooking. | Recorded enclosure, sensor warm-up or ventilation conditions, or residual patterns that survive those controls. Do not train a correction from this tiny dataset. |
| F5: preprocessing benefit not established; RF-B2/RF-D1 | One early soft-suppression trial reduced overall RMS by about1.6-7.2dB across excerpts. That measures attenuation only. The delay search frequently peaks near its±50ms boundary; coherence values alone do not resolve synchronization. [Trial and clip index](../../output/studies/robot-baseline/feasibility-20260909/noise_trial.json), [PCEN view](../../output/studies/robot-baseline/feasibility-20260909/time_frequency.png). | RF-D2/RF-D3/RF-D4 remain open. First review raw excerpts and masking. Do not interpret boundary delays as true offsets, use the second mic as pure noise, or claim separation. Further trials are disabled by default. | A specific raw-listening problem and a verified reference interval, plus a stated comparison criterion. If not needed to answer Q1/Q2, stop this branch. |

The first-pass script did not exclude startup-flagged rows from its5-30s audio summaries and labelled C1 I2S broadly usable despite its two full-scale samples. Do not use that early audio window or the affected C1 frame as clean evidence. The maintained code now excludes startup/near-full-scale frames from window summaries, flags clipping in quality and leaves noise trials off. The historical run and its source snapshot are preserved; the quoted30-240s statistics are unaffected by these fixes. No repeat whole-dataset run was needed for this review.

**Current verdicts:** Q1 cooking audibility is **inconclusive pending listening/source attribution**. Q2 has a substantial measured C4 case contrast, but **burn-specific discrimination is inconclusive** until event/context/counterexample review. Neither outcome is a validated detector or a proven advance warning.

## Listening review and next experiment

The first run produced [RODE excerpts](../../output/studies/robot-baseline/feasibility-20260909/rode_listening.wav) and [I2S excerpts](../../output/studies/robot-baseline/feasibility-20260909/i2s_listening.wav). Each pack uses one fixed playback gain across every segment: RODE+11.49dB, I2S+13.52dB; compare levels within a microphone only. Originals are DC-removed, with20ms edge fades; each is followed by an experimental high-pass/suppressed copy and1s gaps. The processed version has not been judged better. Human audibility/source judgments have not been recorded.

| Source interval, approximate session seconds | Original segment in each pack | Processed segment |
| --- | --- | --- |
| B2,10-30s |0-20s |21-41s |
| C1,30-50s |42-62s |63-83s |
| C5,30-50s |84-104s |105-125s |
| C4,15-35s |126-146s |147-167s |
| C4,75-95s |168-188s |189-209s |
| C4,135-155s |210-230s |231-251s |

Next planned work, RF-B4/RF-B5 (only when authorized): review the original segments and the full traces; identify cooking, speech, handling and machine changes; select comparable intervals, explicitly including later C1 activity as a negative example. These convenience clips are not a blind experiment and do not complete RF-B4/RF-B5/RF-B6 or RF-C3. Record independent event observations in the shared event table, judgments/method decisions here and the resulting next action in the backlog. Only then decide whether different excerpts, more detailed transient features, corrected alignment or another processing trial are needed.
