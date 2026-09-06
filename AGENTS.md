# Working in sensor_recording

This project develops the existing Raspberry Pi sensor rig from the onion-cooking experiment into reliable recording for broader cooking research and initial robot tests. The older `cooking` repository is historical research context; its training phases, model decisions and infrastructure are not requirements for this project.

## Start or resume a task

1. Read this file and [MEMORY.md](MEMORY.md) at the start of every chat and after compaction when that context is missing.
2. Use the [README repository map](README.md#repository-map) to locate code and data. Read [plans/README.md](plans/README.md), then the backlog and matching scratchpad for the user's task. Resume the latest handoff; do not repeat completed work without a reason.
3. Inspect the relevant current files/state. Distinguish recorded findings from live verification. Start with a short plan before editing.
4. For a new substantial sub-project, create one backlog and one scratchpad from the templates below and add them to the plans index. Reuse the existing pair for follow-ups. A small related fix belongs in that pair, not a new set of documents.

## Three distinct kinds of project memory

| File | Purpose | What to write and when |
| --- | --- | --- |
| `MEMORY.md` | Durable memory that must remain available across chats | Stable project facts, important decisions, operating boundaries and evidence links. Read every session; update when durable knowledge changes. Keep concise. |
| `docs/scratchpads/<topic>_scratchpad.md` | Short-term working memory for a task/sub-project | What was inspected, learned, tried and decided; important commands/results, uncertainties, pitfalls and exact next step. Update after meaningful work and before handoff/compaction/end of turn. |
| `plans/<topic>_backlog.md` | Prioritized execution checklist | Ordered P0/P1/P2 work and substeps, owners/dependencies, completion criteria, done/pending/blocked status and evidence links. Update as work completes or priorities change. |

Use [scratchpad template](docs/scratchpads/agent_scratchpad_template.md) and [backlog template](plans/backlog_template.md). Plans belong in root `plans/`, not `docs/plans` or `docs/backlog`.

The backlog says **what remains and in which order**; the scratchpad says **what we learned and where to resume**; MEMORY says **what should stay known long term**. Link between them rather than duplicating long explanations or logs. The template is a starting structure, not a shared running scratchpad.

For durable entries, record date, fact/decision, status (`active` or `superseded`) and evidence. When changing a decision, mark its replacement and date; remove irrelevant imported facts rather than carrying them as this project's history. Do not present an open question as a settled decision. Keep detailed output under `output/`; preserve useful compact evidence under `docs/evidence/`.

## Preparing and operating the Pi

Use the installed [prepare-pi-recording skill](C:/Users/valen/.codex/skills/prepare-pi-recording/SKILL.md) when asked to prepare the Pi/rig for recording. It is a personal Codex skill available in this project; its helpers and working directory are now here. Read its current instructions instead of reconstructing the workflow.

The **only human operator guide** is [sensor_rig_restart_guide.md](docs/descriptions/sensor_rig_restart_guide.md). Maintain commands and human/Codex responsibilities there; do not create another SSH, hotspot or recording guide.

- Preparation enables/verifies the saved hotspot, checks the Pi, runs a 30-second test with 10-second value snapshots, validates all seven streams (including I2S and RODE USB microphones) on the Pi, then opens PowerShell here for the human's manual start.
- Preserve an existing recording. Inspect its identity/status before any stop, restart, network switch or maintenance.
- `Ctrl+C` exits the live viewer; `stop` stops and saves. Raw recordings stay on the Pi unless transfer is requested; automatic preparation returns small validation reports only.
- Keep existing SSH credentials, host verification, hotspot names and Pi installation paths. The Pi still uses `/home/valle/Documents/cooking_arm`; renaming this laptop project does not migrate the Pi.
- A short successful capture establishes basic data health, not calibration, useful camera framing, sound quality or robot readiness. Record these remaining human checks explicitly.

## Commands and robot microphone setup

- [docs/README.md](docs/README.md) indexes the documentation. Maintain the scenario command reference inside the one operator guide; do not create a competing commands/SSH/recording guide. Keep one-off experiments in dated evidence/output and retire stale handoff instructions.
- README owns the repository/script map. When adding or retiring a maintained script or document, update its map/index and callers; check links and preserve labelled historical evidence. Keep routine generated output ignored and promote only compact useful results into docs/evidence.
- When the user says they are at/in front of the cooking robot and ready to set up the microphone, treat that as a request to execute the guide's **First cooking-robot recordings with the RODE microphone** procedure. Read the latest usb_microphone backlog/scratchpad and that section; inspect current connection, active recording, both device identities and gain. Preserve an active recording before any change. Ask only for physical conditions/actions needed for the next test.
- Codex runs bounded labelled tests, checks levels/clipping/errors, compares ventilation/cooking samples, explicitly adjusts RODE gain between runs and records the chosen settings. Human handles permitted mounting, fan/heat/machine operation and listening. The helper measures recordings and applies requested settings; it does not auto-detect the environment or automatically optimize gain/placement/DSP.
- Normal prepare/start/health commands require all seven streams and preserve both microphone files. Normal start keeps the current RODE gain rather than resetting it to a home/robot preset; inspect/reapply the agreed gain explicitly after reconnect/reboot. Robot tuning is still required even though home integration passed.

## Work and handoff rules

- Preserve raw sessions and supplied research documents. Keep experiments identifiable by run/session ID and record relevant mounting/environment changes.
- Never store passwords, private SSH keys or tokens in documents, code, logs or chat.
- Call out new major dependencies, infrastructure or Pi configuration changes before introducing them. Normal recording preparation reuses the existing installation.
- Human actions include power, wiring, mounting, authentication when needed, physical observation and robot operation. Codex handles software preparation, recording control, checks and records within the requested scope. Recording preparation does not authorize robot motion.
- Validate changes with relevant local tests/checks. Report separately what passed locally, what was checked on the live Pi, and what remains untested. Keep this distinction in memory and backlogs too.
- Before finishing, update the matching scratchpad and backlog, review MEMORY for durable changes, and check README/operator guide if entry points or commands changed. Leave the next action and any blocker explicit; do not mark unfinished work complete.
- Use plain language in updates. Do not commit, push or publish unless requested.
