# Sensor recording

A clean project for taking the Raspberry Pi sensor rig from the onion-cooking experiment into broader cooking research and initial robot tests. The existing recording workflow is carried forward; old training/model pipelines remain in the historical cooking repository.

**For daily use, read only the [sensor rig restart guide](docs/descriptions/sensor_rig_restart_guide.md).** It contains the human/Codex split, connections, preparation, live readings, start/stop/save, optional transfer and shutdown.

In the **Sensor_recording** Codex app project, say **"Prepare the Pi for recording"** or **`$prepare-pi-recording`**. The installed personal skill now uses this project's helpers and opens the manual-start PowerShell here after successful preparation. The actual experiment still starts when you enter the command in guide step 4.

## Where information belongs

| Location | Purpose |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Instructions for agents, including the resume/update workflow |
| [MEMORY.md](MEMORY.md) | Concise durable facts and decisions to read each session |
| [plans/README.md](plans/README.md) | Index of sub-project backlogs; priorities and done/pending checklists |
| [docs/scratchpads](docs/scratchpads) | Matching task notes, findings, decisions and precise handoffs |
| [docs/descriptions](docs/descriptions) | The operator guide and supplied research context |
| [docs/evidence](docs/evidence) | Compact evidence supporting decisions and verification |
| `scripts/ops/` | Laptop controller, preparation, transfer and validation helpers |
| `rasp_pi/` | Recorder source and remote operations used by the controller |
| `raw_logs/pi_sessions/` | Optional local copies of completed captures; created on transfer |
| `output/` | Generated run reports and previews; created when needed |

Current work: [rig readiness](plans/rig_readiness_backlog.md) and [second USB microphone / first robot audio](plans/usb_microphone_backlog.md). The [first-robot microphone procedure](docs/descriptions/sensor_rig_restart_guide.md#first-cooking-robot-recordings-with-the-rode-microphone) uses the standalone `scripts/ops/usb_microphone_test.py` helper; the existing six-stream recorder still uses I2S audio. Templates: [scratchpad](docs/scratchpads/agent_scratchpad_template.md) and [backlog](plans/backlog_template.md).

## Software maintenance

On this laptop, reuse the existing Python, Windows PowerShell 5.1, OpenSSH and Tailscale installation. Python dependencies for local raw checks/previews/tests are listed in [requirements-laptop.txt](requirements-laptop.txt). If setting up a fresh Python environment, install them there with `python -m pip install -r requirements-laptop.txt`. Daily preparation needs no package reinstallation. Hardware-specific Pi libraries remain in the existing Pi environment; this file is not a Pi image/bootstrap procedure.

Run local regression checks from this directory with `python -B -m unittest discover -s tests -p "test_*.py"`. This does not access hardware.

The new `fetch` retains complete-file SHA-256 verification, raw sensor checks and thermal/audio previews. It does not invoke the old cooking preprocessing/training CLI. The Pi's existing hostname, SSH keys, recorder installation and stored sessions were not relocated; `/home/valle/Documents/cooking_arm` is still the intentional remote base.

Migration and inherited bench evidence: [verification record](docs/evidence/2026-09-06-migration/README.md). A new recording session, company network acceptance and robot-mounted tests must be verified separately.
