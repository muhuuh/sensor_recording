# Robot background and cooking comparison

Question: how do gas, particles and each microphone change from a running robot without cooking to actual cooking?

**Current result:** [September8 no-cooking reference](results/2026-09-08-no-cooking/README.md). Useful provisional background; cooling history differs, gas drifts, humidity sensors disagree and no cooking separation is established. Cameras were not set up and are excluded. [Catalog](../../docs/sessions.csv), [feasibility backlog](../../plans/robot_feasibility_backlog.md), [current handoff](../../docs/scratchpads/robot_feasibility_scratchpad.md).

| File | Why it exists |
| --- | --- |
| [study.json](study.json) | Exact input IDs/conditions, methods, retained input hashes and pointers to the selected result/local run |
| [analyze.py](analyze.py) | Single calculation implementation, raw hash checks and saved-capture validation |
| [Result report](results/2026-09-08-no-cooking/README.md) | Interpretation, limitations, JSON measurements and two relevant figures |
| [Input manifest](results/2026-09-08-no-cooking/input_manifest.json) and [receipt](results/2026-09-08-no-cooking/import_receipt.json) | Complete201-file baseline import hashes and what the original verification established |
| [Cooking input manifest](cooking_input_manifest.json) |55 included-file hashes, archive scope and provenance for the five cooking subsets; import evidence, not an analysis result |
| [Observed events](../../docs/session_events.csv) | Human cooking/burning observations, source and timing uncertainty; shared across studies |

From repository root, `.venv/Scripts/python.exe -B studies/robot-baseline/analyze.py` creates a unique local run. It requires only the catalogued raw copies and [laptop dependencies](../../requirements-laptop.txt), not the USB/Pi, old output or recovery archive. Existing run destinations are refused. There is no separate notebook to maintain.

`output/studies/robot-baseline/<run-id>/run.json` records exact inputs/configuration, code hashes/source snapshots, package versions, artifacts and completion/failure. Each session subfolder has one validation report and each microphone's per-second level timeline and candidate power spectrum. The other outputs are one JSON summary and two figures. Success stdout, persistent plot caches, a duplicate all-statistics CSV and excluded thermal charts are not retained. Failure logs are written only when useful.

The selected local background profiles are in run `baseline-20260908`, also named by study.json. They are useful derivatives, not a certified speech-free noise model. Reproduce a new run with `--run-id NAME`; review before selecting/promoting another result. Retained results are never overwritten by the runner. Previous equivalent runs are in the one-time recovery ZIP, not three competing active baselines.

Current method compares one or two sessions. Extend it deliberately for a cooking comparison or larger analysis; a catalog row alone does not select a baseline. Reuse this study across related recordings/trials. A no-cooking lead-in within the real cooking recording is useful if practical, not a separate required experiment. Keep each future comparison's input IDs/settings clear.

## Cooking comparison scope

The next work stays in this study: compare background, ordinary cooking and observed burning intervals across gas/particle streams and both microphones; evaluate whether processing makes cooking sounds easier to distinguish from robot noise. These are planned analyses, not capabilities already validated by the baseline runner. Research citations and method choices belong here, maintained algorithms in this study's code, working features/audio/predictions in its local output runs, and reviewed conclusions under `results/`.

Use the shared [event-label rules](../../README.md#session-metadata-and-event-labels) to record cooking/burning observations and their sources without inferring ground truth from the same sensor peaks being evaluated. Extend input selection and quality handling before running a multi-session comparison: the current runner accepts at most two sessions and stops on failed capture validation. Preserve faulty recordings and report which streams/intervals can support which comparisons; never bypass errors silently. Keep the September 8 reference intact, record each comparison's exact input and interval selection, and carry gain, geometry, cooling, timing and capture-loss limits into the findings. Burning detection and audio separation require evaluation; a few differing traces alone do not establish a reliable detector or clean separation.

## September 9 cooking sessions awaiting comparison

All five USB subsets are now imported in `raw_logs/pi_sessions/`: **55 files, 1,091,640,048 bytes**. Every included path/size/SHA-256 matches the USB and recorded Pi transfer hashes; the USB was rechecked unchanged. The pinned original transfer manifest and laptop receipt are retained in `output/operations/control/usb_import_9a1cb2b37821/`; their exact paths are indexed by the compact cooking manifest above, which remains available without local output. No cooking signal analysis has started and the September 8 baseline selection/result is unchanged.

These are **non-vision subsets**, not complete seven-stream laptop archives. Both microphones, environmental CSVs, metadata and logs are preserved. The user excluded `camera_frames/` and `mlx90640.npz` because cameras were not placed; complete originals were recorded as retained on Pi. No live Pi verification was performed for this import. The [catalog](../../docs/sessions.csv) records each archive's scope.

| September 9 session | ID | Human context | Previous Pi capture checks, not new analysis |
| --- | --- | --- | --- |
| 1 | `session_20260909_142638` | Same nearby pot; recording shortly before cooking; confirmed non-burning | About8m30s; file checks passed |
| 2 | `session_20260909_143744` | Farther pot; recording started mid-cooking; confirmed non-burning | About3m34s; file checks passed; historical thermal pixel anomaly |
| 3 | `session_20260909_144641` | Same nearby pot; recording shortly before cooking; burning status unknown | About8m12s readable audio; both microphones overran; historical whole thermal-frame anomaly |
| 4 | `session_20260909_145805` | Same nearby pot; recording shortly before cooking; burning estimated after60-120s, early browning | About7m02s readable audio; both microphones overran |
| 5 | `session_20260909_151314` | Same nearby pot; recording shortly before cooking; confirmed non-burning | About7m10s; file checks passed |

All five had reported/read-back RODE12dB; power limitations remain. Timing/geometry correction supersedes earlier both-farther and later-onset-unknown notes: only session2 had the farther pot and missed cooking onset. Exact cooking-start offsets and distances remain unknown. Session4 burning timing is approximate human recollection, not a measured boundary; early browning does not itself establish burning. User expectations of early audible/measurable differences are hypotheses for the feasibility assessment.

Exact run IDs, raw Pi paths, prior validation/transfer reports, audio-loss details and historical thermal anomalies remain in `study.json` under `pending_cooking_comparison`. Sessions3/4 cannot be treated as uninterrupted synchronized audio; retain uncertainty about loss location/duration. Thermal is excluded from this feasibility dataset, so its historical outliers are not evidence of burning. The proposed [feasibility plan](../../plans/robot_feasibility_backlog.md) owns interval/quality decisions and the next actions; [baseline/archive handoff](../../docs/scratchpads/session_baselines_scratchpad.md) owns completed baseline work.
