# Rig readiness scratchpad

Updated: 2026-09-06
Status: active
Backlog: [priorities and checklist](../../plans/rig_readiness_backlog.md)

## Goal and scope
- Make sensor_recording the clean home for the existing sensor rig and first company/robot recording tests, building on the onion experiment without importing its training pipeline.

## Current handoff
- Migration completed and verified. The canonical guide is docs/descriptions/sensor_rig_restart_guide.md; all operating laptop paths and the installed preparation skill now use this project.
- Fresh seven-stream preparation here passed on 2026-09-06, run rig_20260906_171305_1b8cbe4f; both microphones captured and the manual-start terminal was verified. See [integration evidence](../evidence/2026-09-06-dual-audio/README.md). Next are human framing/thermal review and company/robot acoustic acceptance. Repeat preparation as normal for each new operating session.
- Migration itself performed a read-only Pi check only. Later microphone integration installed the backed-up recorder and ran the verified seven-stream test linked above; keep these phases distinct.
- Repository structure audit completed: [README](../../README.md#repository-map) now maps every maintained script and data folder; [docs index](../README.md) links the supplied research document, operating guide, evidence and handoffs. No exact file duplicates, unreferenced maintained scripts or tracked raw/output artifacts were found. Stale migration/microphone next actions were corrected.
- Commit/push of this reviewed foundation is authorized by the user. Git history and the remote branch establish publication state; inspect them before future repository changes.

## Findings and evidence
- Initial destination AGENTS/MEMORY described an unrelated Afileon prototype; migration replaced them with this project's instructions and facts.
- Existing Codex project Sensor_recording is registered at this directory; no new project/chat needs creation. The initial absence of Git was superseded on 2026-09-06 when the user requested initialization and publication to muhuuh/sensor_recording.
- The supplied source-of-truth DOCX is context to preserve, not a request to edit or automatically adopt every historical proposal.
- Helpers resolve laptop paths relative to their own location. Pi username/hostname, hotspot profiles and /home/valle/Documents/cooking_arm remain valid existing configuration, independent of the laptop project name.
- The old fetch helper invoked the cooking preprocessing pipeline after hash and raw-data checks. The new project retains hash/raw checks and previews without importing that training dependency.

## Decisions and rationale
- 2026-09-06: One operator guide in docs/descriptions, one personal installed preparation skill pointing here. Old guide locations become redirects; no competing command guide.
- 2026-09-06: Root plans holds per-sub-project priority checklists; matching docs/scratchpads files hold findings and resumable handoffs. MEMORY holds concise durable decisions only.

## Validation and commands

The following 20-test/read-only checks describe migration. The later integration passed 38 local tests and a live seven-stream preparation; see [integration checks](../evidence/2026-09-06-dual-audio/local_checks.json). The structure audit checks are recorded in the recent checkpoint below.
- From C:/Users/valen/Documents/Code/sensor_recording: python -B -m unittest discover -s tests -p "test_*.py" -> all 20 pass. Includes transfer success/failure coverage after removing cooking preprocessing dependency.
- prepare_pi_recording.py --help and skill quick_validate pass. Python AST checks pass; PowerShell parser passes 3 helpers and 9 guide command blocks without executing them.
- Local guide/document links and anchors pass; the guide retains a single 1-7 sequence. Supplied DOCX hash is unchanged. Checks and dependency versions: docs/evidence/2026-09-06-migration/local_checks.json.
- python -X utf8 -B scripts/ops/rig_control.py check -> exit 0, issues=[], capture_pids=[]; existing Pi environment, recorder/snapshots, camera, microphone and desktop access found. Read-only; no fresh sensor capture or terminal handover.
- Historical all-six-stream preparation passed in cooking on 2026-09-06. Exact copied reports are explicitly labelled historical; do not present their terminal cwd as a new-project result.
- No packages installed. Existing laptop Python 3.13.7, NumPy 2.3.5, Pillow 11.3.0 and Matplotlib 3.10.8 used. A fresh laptop environment can install requirements-laptop.txt; Pi hardware dependencies remain in its existing venv.

## Unknowns and gotchas
- Framing/listening/calibration, cold reboot, company network and robot-mounted acceptance remain pending.
- Thermal throughput in the inherited combined-capture test was ~1 Hz despite 4 Hz configuration.
- Raw sessions remain on the Pi; preparation downloads only small reports. Ctrl+C stops viewing only; stop saves the recording.

## Recent checkpoints
- 2026-09-06: Structure audit covers 43 versioned candidates: 16 mapped scripts/tests, all 15 Markdown documents reachable from entry points, 164 local links and 21 anchors valid, no exact duplicate files or tracked raw/output. All 38 hardware-free regression tests passed; 13 Python files and 3 PowerShell helpers/13 guide blocks parsed. Eight Git-ignore probes passed; supplied DOCX hash unchanged; checked publication credential patterns had no matches. Detailed one-time audit output stays ignored at output/repo_structure/2026-09-06/structure_check.json. No new sensor capture was needed for this structural cleanup.
- 2026-09-06: User requested .gitignore plus initial commit/push to the new public, empty GitHub repository muhuuh/sensor_recording. Initialized main and configured origin. Ignore checks exclude output/raw recordings, environments and credentials; inspected publication candidates and found no matches for the checked credential patterns. Raw audio remains local. Git mutations require normal access and a command-scoped safe.directory for this exact sandbox-created checkout; no global trust setting changed. Initial commit 18c11c2 is present on main and matched origin/main at the structure audit; the subsequent foundation publication is separately authorized.
- 2026-09-06: Inspected destination, source guide/helpers/skill and historical evidence; established the new project memory and plans structure.
- 2026-09-06: Finished helper/guide/skill migration, linked durable memory and active checklist, and passed local/read-only Pi validation. Kept old cooking entry points as redirects with dated ownership handoff; no raw data or training pipeline imported.
