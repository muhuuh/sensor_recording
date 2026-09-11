# Sensor recording

Record the Raspberry Pi's seven sensors together, preserve the recordings locally, and compare real cooking with the robot's background. The historical cooking repository is separate.

**Recording commands: [the operator guide](docs/descriptions/sensor_rig_restart_guide.md).** Say "Prepare the Pi for recording" in this project; the human starts the real experiment after preparation. No raw data, generated output or environment is committed.

## Repository map

This is the authoritative placement map. [AGENTS](AGENTS.md#start-or-resume-a-task) defines when to consult these owners and requires a [completion review](AGENTS.md#mandatory-completion-review) before handing off substantial work. Find task progress through the plans index, working investigation history through its linked scratchpad, and reusable research/results through the study index.

| Need | Authoritative home | When to add something |
| --- | --- | --- |
| Original recordings and their conditions | `raw_logs/pi_sessions/<session-id>/` + [session catalog](docs/sessions.csv) | One folder and catalog row per verified import; all supplied streams together; explicitly label authorized subsets |
| Observed events within recordings | [Event table](docs/session_events.csv) and [label rules](#session-metadata-and-event-labels) | Add rows to the shared table; no folder per event or session |
| Research notes, analysis code and selected findings | [studies](studies/README.md) | Reuse a study across recordings/trials; new study only for a distinct sustained question |
| Operating instructions and wiring | [one operator guide](docs/descriptions/sensor_rig_restart_guide.md) | Update its existing scenario; no competing command guide |
| Evidence for hardware/software decisions | [evidence index](docs/evidence/README.md) | Retain a meaningful completed validation/incident, not every test or day |
| Remaining work and current handoff | [plans index](plans/README.md) and linked scratchpads | Update the existing topic; completed steps become a short evidence link |
| Agent rules and stable decisions | [AGENTS](AGENTS.md), [MEMORY](MEMORY.md) | Rules and durable facts, not repeated event logs |
| Other documentation and supplied research | [docs index](docs/README.md) | Research DOCX is preserved context, not an implementation mandate |
| Generated working files | `output/` (below) | Only actual command results or active scratch work |
| Installed Python packages | `.venv/`, [requirements](requirements-laptop.txt) | Environment setup only; never install packages into output |

### Session metadata and event labels

The session catalog owns imported-session identity, raw paths, recording conditions, archive scope and known limitations. `archive_scope` distinguishes complete sessions from user-authorized non-vision subsets; never omit streams by default. Preserve every supplied file, record omitted modalities and where complete originals remain, and verify included files against available source manifests. Import integrity does not establish signal quality. Study configuration selects IDs and analysis parameters; it does not create another raw copy. Pending recordings may be described in study context before import, but must not be presented as locally archived inputs.

In the catalog, `requested_seconds=0` means a recording intended to continue until manually stopped, not a zero-length recording. `reference_report` may point to the study's context page until a scientific report exists; it is not proof that analysis has run.

Use **one** [session event table](docs/session_events.csv), owned by the session catalog and linked from the documentation index. It holds observations such as cooking start/stop, burning observed, fan changes or speech/handling across all sessions. Record `session_id`, `start_s`, `end_s`, `event`, `source`, `confidence`, `time_basis` and `notes`. State the timestamp origin or source file and timing uncertainty; leave unknown times unset rather than guessing. A point event can use equal start/end values. An event explicitly named `*_onset_estimate` may give lower/upper onset bounds: these express uncertainty, not the event's full duration. Do not modify original recordings to add labels.

Human recollection and independently reviewed observations must remain distinguishable from algorithm predictions. Predictions, quality masks, extracted features, audio excerpts and processed audio belong to the analysis run in `output/studies/`, with source session/time references and method provenance. A sensor peak alone is not a confirmed burning label, and an unlabelled interval is not automatically normal cooking. Audio loss and clock offsets must be considered before aligning events across streams.

When a human revises an event, retain the old row with an event name ending `_superseded`, a dated reason and a pointer to its replacement. Such rows are history and must be excluded from current label selection. The replacement states its own source/time basis and uncertainty; equal start/end bounds can denote an approximate nominal point, not proof of exact timing. Preserve existing run annotation snapshots when the current event table changes.

### Which script does what

Keep the Windows/Pi split: Windows commands control the existing Pi installation over SSH; `rasp_pi/` contains source executed there. No Pi directory or identity was renamed.

| Purpose | Maintained files |
| --- | --- |
| Prepare a bounded test and hand over | [prepare_pi_recording.py](scripts/ops/prepare_pi_recording.py), [rig_prepare_remote.py](rasp_pi/rig_prepare_remote.py) |
| Start/watch/stop, gain, validate and transfer | [rig_control.py](scripts/ops/rig_control.py), [rig_remote_control.py](rasp_pi/rig_remote_control.py) |
| Record all seven streams in one session | [record_session_pi.py](rasp_pi/record_session_pi.py) |
| Validate saved files on laptop or Pi | [check_rig_capture.py](scripts/ops/check_rig_capture.py) |
| Optional standalone microphone commissioning | [usb_microphone_test.py](scripts/ops/usb_microphone_test.py), [usb_microphone_probe.py](rasp_pi/usb_microphone_probe.py) |
| Hotspot, ready terminal, SSH recovery | [rig_hotspot.ps1](scripts/ops/rig_hotspot.ps1), [rig_recording_terminal.ps1](scripts/ops/rig_recording_terminal.ps1), [restore_pi_ssh_key.ps1](scripts/ops/restore_pi_ssh_key.ps1) |
| Baseline and feasibility calculations | [analyze.py](studies/robot-baseline/analyze.py) entry point and [feasibility.py](studies/robot-baseline/feasibility.py) methods, owned by that study |
| Local regression checks | [control](tests/test_rig_control.py), [preparation](tests/test_prepare_pi_recording.py), [snapshots](tests/test_sensor_snapshots.py), [dual audio](tests/test_dual_audio.py), [standalone mic](tests/test_usb_microphone_test.py), [repository contracts](tests/test_repository_structure.py), [feasibility calculations](tests/test_feasibility.py) |

### Local output and retained evidence

Output is generated working data, not the place to browse project knowledge. Find a recording through the catalog, a scientific result through the study index, and an operational decision through the evidence index. Directories below are created only when used; no empty sensor/date hierarchy is scaffolded.

| Local path | Writer and necessary contents |
| --- | --- |
| `output/operations/preparation/<attempt-id>/` | Preparation: status/network summary, seven-stream validation, terminal confirmation when opened. An attempt can fail before a session exists |
| `output/operations/control/<run-id>/` | Saved-run validation or requested transfer: validation, original hash manifest, copy receipt; previews only for review |
| `output/operations/diagnostics/<test-id>/` | Explicit standalone component tests: one report, optional requested preview and verification. Currently only a microphone-only test exists; normal recordings never write here |
| `output/studies/<study-id>/<run-id>/` | Analysis execution: run provenance, useful derivatives and source snapshot. A selected run is named in its study config |
| `output/tmp/` | Short-lived scratch work. No maintained script, daily site folder, or only copy of a research finding belongs here |

**Retention is based on usefulness, not file extension or Git status.**

1. Raw recordings and supplied research are preserved. Never overwrite conflicting session IDs or delete the only source/backup. Verify every supplied path/size/SHA-256 at import and record the archive scope. Keep a compact input manifest in the owning study (or beside its existing result) and link it from the catalog; a scientific result is not required to register an import. Original transfer manifests and receipts live in `output/operations/control/<run-id>/` and stay retained while the catalog/study references them.
2. Keep a selected result and the local derivatives needed to use it. Keep unresolved failure evidence and anything explicitly referenced by current work. Record which run is selected; don't accumulate indistinguishable reruns.
3. Successful stdout that duplicates a JSON report, path-only text files, plotting caches, obsolete helper scripts and duplicate exports are not retained as project results. Capture an error log when it adds failure context. Use OS temporary files for disposable scratch work.
4. At handoff, remove regenerable, unreferenced working artifacts after checking that their inputs/code and needed findings are preserved. Archive unique closed history only with a named retrieval/retention reason. Do not create a recovery archive per session or day. No automatic raw-data deletion is permitted.
5. Before adding a maintained file, name its purpose, owner and existing alternative; extend the existing owner when possible. Update its index/callers and run the structural tests. A directory existing does not justify putting unrelated files there.

The one-time `output/tmp/recovery-20260908.zip` preserves the pre-simplification files and a per-file hash inventory after the guide-loss incident. It is recovery material, not the future recording layout. [Historical lookup](docs/evidence/README.md#historical-local-path-lookup) explains retrieval; local retention is recorded in `output/tmp/retention.json`. Full recordings remain outside it, unchanged.

**For the next 40 recordings:** add 40 session folders and catalog rows, with all seven sensors in each. Reuse the same guides, existing study and topic backlog. Generate validation/analysis only as needed; do not add 40 evidence packages, sensor-specific folders, notebooks or daily troubleshooting directories. Forty related recordings do not mean forty studies. New algorithms reuse the study's input IDs and record parameters/splits/metrics; add infrastructure only when needed by actual work.

## Software maintenance

A fresh laptop environment uses `python -m venv .venv`, then `.venv/Scripts/python.exe -m pip install -r requirements-laptop.txt`. Daily preparation reuses installed software. The [personal preparation skill](C:/Users/valen/.codex/skills/prepare-pi-recording/SKILL.md) is outside Git and points to this guide/helpers; cloning does not install it.

Run `.venv/Scripts/python.exe -B -m unittest discover -s tests -p "test_*.py"`. Tests check recording guards, essential documents, link/anchor reachability, catalogs, output shapes and Git exclusions without operating hardware. [.gitignore](.gitignore) excludes raw/output/environments; do not force-add them or commit/push without a request.
