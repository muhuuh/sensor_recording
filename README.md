# Sensor recording

A clean project for taking the Raspberry Pi sensor rig from the onion-cooking experiment into broader cooking research and initial robot tests. The existing recording workflow is carried forward; old training/model pipelines remain in the historical cooking repository.

**For daily use, read only the [sensor rig restart guide](docs/descriptions/sensor_rig_restart_guide.md).** It contains the human/Codex split, connections, preparation, live readings, start/stop/save, optional transfer and shutdown.

In the **Sensor_recording** Codex app project, say **"Prepare the Pi for recording"** or **`$prepare-pi-recording`**. The installed personal skill now uses this project's helpers and opens the manual-start PowerShell here after successful preparation. The actual experiment still starts when you enter the command in guide step 4.

See the [documentation index](docs/README.md) and [scenario command reference](docs/descriptions/sensor_rig_restart_guide.md#command-reference-by-scenario) for maintained commands and the robot setup handoff.

## Repository map

This README owns the repository map. The [docs index](docs/README.md) routes documentation questions; the operator guide owns commands. There is no separate commands manual to keep in sync.

| Location | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Instructions for agents, including the resume/update workflow |
| [MEMORY.md](MEMORY.md) | Concise durable facts and decisions to read each session |
| [plans/README.md](plans/README.md) | Index of sub-project backlogs; priorities and done/pending checklists |
| [docs/scratchpads](docs/scratchpads) | Matching task notes, findings, decisions and precise handoffs |
| [docs/descriptions](docs/descriptions) | The operator guide and supplied research context |
| [docs/evidence](docs/evidence) | Compact evidence supporting decisions and verification |
| [scripts/ops](scripts/ops) | Windows entry points and their helpers; the saved-capture validator also runs on the Pi |
| [rasp_pi](rasp_pi) | Source executed on the Pi: recorder and SSH payloads; kept here for version control |
| [tests](tests) | Local automated software regression tests using simulated devices/files/processes; no real recording or hotspot changes |
| [requirements-laptop.txt](requirements-laptop.txt) | Laptop Python dependencies for validation, previews and tests |
| [.gitignore](.gitignore) | Rules excluding raw captures, generated output, environments and credentials from Git |
| `raw_logs/pi_sessions/` | Optional local copies of completed captures; created on transfer |
| `output/` | Generated run reports and previews; created when needed |

Current work: [rig readiness](plans/rig_readiness_backlog.md) and [second USB microphone / first robot audio](plans/usb_microphone_backlog.md). The [first-robot microphone procedure](docs/descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone) uses the standalone `scripts/ops/usb_microphone_test.py` helper; normal recording now includes both I2S and RODE USB audio (seven streams). Templates: [scratchpad](docs/scratchpads/agent_scratchpad_template.md) and [backlog](plans/backlog_template.md).

### Which script does what

The Windows command sends the required remote helper source over the existing SSH connection. The Pi recorder runs in its existing installation and saves the sensor files there. Local tests check these components without operating the rig.

| File | Responsibility and caller |
| --- | --- |
| [scripts/ops/prepare_pi_recording.py](scripts/ops/prepare_pi_recording.py) | Full preparation entry point used by the skill: connection, bounded all-sensor test, validation, ready terminal |
| [scripts/ops/rig_control.py](scripts/ops/rig_control.py) | Normal check/start/watch/status/stop/fetch/health commands and explicit recorder installation |
| [scripts/ops/usb_microphone_test.py](scripts/ops/usb_microphone_test.py) | Separate microphone commissioning entry point; labelled tests and explicitly requested gain adjustments |
| [scripts/ops/check_rig_capture.py](scripts/ops/check_rig_capture.py) | One saved-session validator, sent to the Pi during preparation or run locally after fetch; does not capture sensors |
| [scripts/ops/rig_hotspot.ps1](scripts/ops/rig_hotspot.ps1) | Windows hotspot inspection/enabling, called by preparation |
| [scripts/ops/rig_recording_terminal.ps1](scripts/ops/rig_recording_terminal.ps1) | Opens the verified manual-start prompt, called by preparation |
| [scripts/ops/restore_pi_ssh_key.ps1](scripts/ops/restore_pi_ssh_key.ps1) | Recovery-only public-key helper referenced by the guide; the human authenticates in their terminal |
| [rasp_pi/record_session_pi.py](rasp_pi/record_session_pi.py) | Installed Pi recorder for all seven streams, snapshots and clean file finalization |
| [rasp_pi/rig_remote_control.py](rasp_pi/rig_remote_control.py) | Pi-side control, capture guards, status, installation and transfer manifest; sent by the Windows controller |
| [rasp_pi/rig_prepare_remote.py](rasp_pi/rig_prepare_remote.py) | Pi preparation extension: network membership/recovery and saved-session validation; sent by preparation with remote control source |
| [rasp_pi/usb_microphone_probe.py](rasp_pi/usb_microphone_probe.py) | Pi-side standalone microphone inspection/capture/level measurement; sent by the microphone test entry point |
| [tests/test_rig_control.py](tests/test_rig_control.py) | Controller guards, transfer checks and timed/manual command construction |
| [tests/test_prepare_pi_recording.py](tests/test_prepare_pi_recording.py) | Preparation sequencing, failure handling, network identity and readiness gates |
| [tests/test_sensor_snapshots.py](tests/test_sensor_snapshots.py) | Printed values, stale/missing readings and interval validation |
| [tests/test_usb_microphone_test.py](tests/test_usb_microphone_test.py) | Standalone microphone arguments, safe request construction and preview verification |
| [tests/test_dual_audio.py](tests/test_dual_audio.py) | Both microphone identities/process lifecycles and saved USB audio integrity |

The two microphone workflows serve different scenarios: standalone tuning records only the RODE; normal recording captures every sensor. Their laptop and Pi halves are cooperating components. The source folder name `rasp_pi/` is retained to keep established paths stable.

### Local output and retained evidence

| Location | Contents | In Git/GitHub? |
| --- | --- | --- |
| Pi `logs/session_...` and `logs/microphone_tests/rode_...` | Original sensor captures and microphone samples | No; remain on Pi until transfer is requested |
| Laptop `raw_logs/pi_sessions/` | Complete raw copies created by explicit fetch | No |
| Laptop `output/rig_preparation/` | Full per-run preparation, validation, network and terminal reports | No |
| Laptop `output/rig_control/` | Fetch manifests, validation reports and previews | No |
| Laptop `output/usb_microphone/` | Maintained microphone helper reports and requested listening previews | No |
| Laptop `output/microphone/2026-09-06/` | Preserved initial one-off probe scripts, reports and listening previews; historical, not supported entry points | No |
| [docs/evidence](docs/evidence) | Selected compact, dated results and provenance that support a decision and remain available after cloning | Yes |

Evidence is a curated record, not a mirror of `output/`: retain a short result, run ID, settings/conditions, relevant measurements, limits and source location. Promote a small JSON report only when it supports the result; do not copy routine logs, previews, raw data or credentials. Paths to ignored output in historical records refer to this laptop and will not exist in a fresh clone. Keep dated evidence accurate to its original test; link later work that supersedes its next action.

### Codex continuity and the preparation skill

Codex starts with [AGENTS.md](AGENTS.md), [MEMORY.md](MEMORY.md), this map, then the matching [backlog and scratchpad](plans/README.md). These have separate jobs: working rules, durable decisions, priorities, and the latest findings/handoff. Update the existing topic pair for related work instead of creating another set of documents.

The installed [prepare-pi-recording skill](C:/Users/valen/.codex/skills/prepare-pi-recording/SKILL.md) is explicitly referenced by AGENTS, MEMORY and the operator guide. It lives in this Windows user's Codex configuration, **outside this Git repository**; cloning the repo does not install a personal skill. Its maintained commands and complete operating procedure are in the versioned guide, and its implementation is the versioned preparation helper. On a new laptop, install/configure the skill to point to this project's guide and helpers instead of copying a second operator manual.

## Software maintenance

On this laptop, reuse the existing Python, Windows PowerShell 5.1, OpenSSH and Tailscale installation. Python dependencies for local raw checks/previews/tests are listed in [requirements-laptop.txt](requirements-laptop.txt). If setting up a fresh Python environment, install them there with `python -m pip install -r requirements-laptop.txt`. Daily preparation needs no package reinstallation. Hardware-specific Pi libraries remain in the existing Pi environment; this file is not a Pi image/bootstrap procedure.

Run local regression checks from this directory with `python -B -m unittest discover -s tests -p "test_*.py"`. This does not access hardware.

The new `fetch` retains complete-file SHA-256 verification, raw sensor checks and thermal/audio previews. It does not invoke the old cooking preprocessing/training CLI. The Pi's existing hostname, SSH keys, recorder installation and stored sessions were not relocated; `/home/valle/Documents/cooking_arm` is still the intentional remote base.

Migration and inherited bench evidence: [migration record](docs/evidence/2026-09-06-migration/README.md). The subsequent [seven-stream home preparation](docs/evidence/2026-09-06-dual-audio/README.md) passed. Company network acceptance, robot acoustics and full-cycle testing remain in the active backlogs.
