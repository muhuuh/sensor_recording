# Working in sensor_recording

This project develops the existing Raspberry Pi sensor rig from the onion-cooking experiment into reliable recording for broader cooking research and initial robot tests. The older `cooking` repository is historical research context; its training phases, model decisions and infrastructure are not requirements for this project.

## Start or resume a task

1. Read this file and [MEMORY.md](MEMORY.md) at the start of every chat and after compaction when that context is missing.
2. Use the [README repository map](README.md#repository-map) to locate code and data. Read [plans/README.md](plans/README.md), then the backlog and matching scratchpad for the user's task. Resume the latest handoff and inspect the checked and pending tasks, not just the goal paragraph. Respect recorded scope limits and pauses. Support for a plan does not override an instruction to wait before execution.
3. Before substantial work, identify the active backlog task/subtask, prerequisites, expected deliverable and its existing owner. Search the relevant [study index](studies/README.md), [session catalog](docs/sessions.csv) or [operational evidence index](docs/evidence/README.md), then read the matched research/decision/result before repeating a search, experiment or implementation. Do not assume work is absent because it is absent from chat context. Inspect current files/state and distinguish recorded findings from live verification. Start with a short plan before editing.
4. For a new substantial sub-project, create one backlog and one scratchpad from the templates below and add them to the plans index. Reuse the existing pair for follow-ups. A small related fix belongs in that pair, not a new set of documents.

## Three distinct kinds of project memory

| File | Purpose | What to write and when |
| --- | --- | --- |
| `MEMORY.md` | Durable memory that must remain available across chats | Stable project facts, important decisions, operating boundaries and evidence links. Read every session; update when durable knowledge changes. Keep concise. |
| `docs/scratchpads/<topic>_scratchpad.md` | Short-term working memory and investigation trail for a task/sub-project | During work, record meaningful inspections, attempts, findings, decisions and why the next step changed, with task IDs and evidence. Preserve important failures/uncertainties and resumption commands/context. Update after meaningful steps, before compaction and before ending a turn; do not wait for a user reminder. |
| `plans/<topic>_backlog.md` | Prioritized execution checklist for the main goal | Stable task IDs, ordered P0/P1/P2 tasks and concrete checkbox substeps, owners, dependencies, method/acceptance criteria, completed versus pending/blocked/deferred status and evidence links. Update during execution, not only after all work. |

Use [scratchpad template](docs/scratchpads/agent_scratchpad_template.md) and [backlog template](plans/backlog_template.md). Plans belong in root `plans/`, not `docs/plans` or `docs/backlog`.

The backlog says **what remains and in which order**; the scratchpad says **what we learned and where to resume**; MEMORY says **what should stay known long term**. Link between them rather than duplicating long explanations or logs. The template is a starting structure, not a shared running scratchpad.

For durable entries, record date, fact/decision, status (`active` or `superseded`) and evidence. When changing a decision, mark its replacement and date; remove irrelevant imported facts rather than carrying them as this project's history. Do not present an open question as a settled decision. Promote reusable research/method findings to the owning study and project-wide decisions to MEMORY, then link the scratchpad trail to them.

Keep one concise current handoff, plus short dated checkpoints that explain how important findings/decisions arose. A scratchpad is not only a status page or a list of links. When compacting it, merge repetitive updates but preserve the reason, task/run/source IDs, failed approaches worth remembering, superseding decisions and remaining uncertainty. Never erase the only account of how a decision was reached to make the file shorter. Do not copy full reports/logs or every former handoff into it. MEMORY holds stable rules/decisions; it is not the working diary.

## Execute against the plan

- Before starting an unrepresented substantial step, add a concrete subtask to the existing backlog with its purpose, dependency and expected evidence. Use stable task IDs distinct from session/finding IDs. Do not run a broad pipeline merely because its components appear somewhere in the plan.
- Keep executed deliverables visible as checked tasks with concise dates/evidence. Split production from evaluation: generating features, excerpts or a trial can be complete while source attribution, listening, method validation or the main question remains unchecked. A research review can be complete without a best method being established.
- At a meaningful finding, record observation versus interpretation, source/version/interval and limitations in its proper owner; record how it was obtained and why it matters in the scratchpad. Review all affected remaining tasks and dependencies, not just the next box. Update their priority, method or acceptance criteria before dependent work.
- A repeat needs a named unresolved question and changed input, label, method, condition or defect. Link the prior run/finding and affected tasks; preserve contrary results and explain supersession. Reuse existing results where sufficient. Missing prerequisites must be resolved or an explicitly justified exploratory scope recorded; never retrospectively imply that an out-of-order run satisfied them. Stay within the user's authorization.

## Placement and discovery contract

The [README contract](README.md#local-output-and-retained-evidence) is authoritative: search its catalog/study/evidence indexes before adding files. Extend the existing owner. A chat, day, plot, sensor or recording does not by itself justify another topic, study, README or notebook.

Preserve raw sessions. Keep one scientific implementation and explicit inputs/configuration; selected results need provenance. Operational output is generated by maintained commands under preparation/control/diagnostics, never ad hoc daily dumps or source scripts. Use OS temporary files for scratch work. At handoff retire duplicate, regenerable unreferenced artifacts after verifying needed inputs/findings are preserved; keep unique referenced evidence and unresolved failures. Do not keep successful stdout when it duplicates a JSON report. Do not automatically delete raw data or create an archive per recording.

New maintained files must have an explicit owner, necessity and index entry. Update callers/links together. The completion review below verifies these obligations; an index entry alone is not proof that another file or folder was needed. If the guide is missing, recover Git plus newer task history and reconcile current decisions.

## Mandatory completion review

**Before the final response for any task with substantial changes, findings, research, or added/moved/removed files or folders, perform this review without waiting for the user to ask. It is part of the task, not optional follow-up work.** Include generated/ignored artifacts and substantive read-only findings, not only the tracked Git diff. For a small edit, apply the relevant checks proportionately; do not manufacture documentation changes or a new task pair.

1. **Reconcile work with the plan.** Compare what actually happened with the named tasks and prerequisites. Check only completed deliverables with evidence; split completed execution from pending evaluation. Record deviations honestly, revise affected downstream tasks and leave one clear next action. Preserve user pauses and unresolved human checks.
2. **Audit the entire affected footprint.** Inspect changed, new, untracked and relevant generated files/folders and their writers. Check necessity, reuse/duplication, canonical location and retention against the README contract. A recording, sensor, day, plot or chat does not justify another knowledge hierarchy. When organization itself is the task, review the whole repository and its writers/indexes, not only the user's examples. Preserve unrelated user work and unique/raw evidence.
3. **Reconcile knowledge and navigation.** Update the matching backlog and scratchpad; review MEMORY for durable decisions. Update affected study research/findings/configuration, session catalog/events, evidence index, docs/plan/study indexes, README/script map and operator guide as applicable. Do not rewrite unaffected files merely to tick a box. Preserve clear dates, status and links when findings or decisions are superseded.
4. **Walk the retrieval path.** Starting from README or the plans index, verify another agent can find the active task, what is done/pending, the relevant prior research, each new finding and its supporting artifact/run. Verify the reverse link from findings/results to their producing task and effects on later tasks. Check actual targets and provenance, not just plausible-looking path strings. Instructions live here, placement in README, task state in its backlog and working history in its scratchpad; do not invent a competing index.
5. **Validate and review meaning.** Run the standard local regression suite from [README](README.md#software-maintenance), including essential-guide, link/anchor, catalog, output-shape and Git-exclusion checks, plus relevant change-specific checks and `git diff --check`. Inspect results. Passing tests cannot certify sensible placement, complete task accounting, scientific validity or faithful adherence to the plan; explicitly review those against the actual work. Distinguish local, live and untested evidence.
6. **Record the closeout.** In the existing scratchpad, leave one compact current completion-review entry: task IDs, owners/indexes updated or checked unchanged, validation evidence, unresolved items and next step. Do not create a per-task audit file or copy this whole checklist into every document. In the final response briefly report the maintenance checks and any exceptions. Do not say the task or repository review is complete if required reconciliation remains undone; repair it within scope first, or state the specific remaining issue and why.

If interrupted or explicitly asked to stop, preserve an accurate handoff and pending checks; do not resume forbidden work to satisfy this review. Routine authorized documentation/index repairs do not require asking the user to perform or approve the maintenance check.

## Preparing and operating the Pi

Use the installed [prepare-pi-recording skill](C:/Users/valen/.codex/skills/prepare-pi-recording/SKILL.md) when asked to prepare the Pi/rig for recording. It is a personal Codex skill available in this project; its helpers and working directory are now here. Read its current instructions instead of reconstructing the workflow.

The **only human operator guide** is [sensor_rig_restart_guide.md](docs/descriptions/sensor_rig_restart_guide.md). Maintain commands and human/Codex responsibilities there; do not create another SSH, hotspot or recording guide.

- Preparation enables/verifies the saved hotspot, checks the Pi, runs a 30-second test with 10-second value snapshots, validates all seven streams (including I2S and RODE USB microphones) on the Pi, then opens PowerShell here for the human's manual start.
- Preserve an existing recording. Inspect its identity/status before any stop, restart, network switch or maintenance.
- An explicit request to shut down the Pi, finish the experiment and pack away includes turning off CookingRig afterward. Inspect and cleanly stop/save any active controlled recording, finish requested transfers, confirm the Pi accepted clean shutdown, then use the hotspot helper's Off action and verify Off. Do not cut hotspot access first or treat an SSH timeout as confirmed shutdown. A recording-only stop is not a shutdown request. On the next preparation enable CookingRig again as usual; keep its user-approved automatic no-client shutoff disabled.
- `Ctrl+C` exits the live viewer; `stop` stops and saves. Raw recordings stay on the Pi unless transfer is requested; automatic preparation returns small validation reports only.
- Keep existing SSH credentials, host verification, hotspot names and Pi installation paths. The Pi still uses `/home/valle/Documents/cooking_arm`; renaming this laptop project does not migrate the Pi.
- A short successful capture establishes basic data health, not calibration, useful camera framing, sound quality or robot readiness. Record these remaining human checks explicitly.

## Commands and robot microphone setup

- [docs/README.md](docs/README.md) indexes the documentation. Maintain the scenario command reference inside the one operator guide; do not create a competing commands/SSH/recording guide. Place one-off work through the existing output/evidence contract; a new day or test alone does not justify another evidence package. Retire stale handoff instructions while preserving useful investigation history.
- README owns the repository/script map. When adding or retiring a maintained script or document, update its map/index and callers; check links and preserve labelled historical evidence. Keep routine generated output ignored and promote only compact useful results into docs/evidence.
- When the user says the rig is mounted in the robot, the Pi is powered on, and asks for a test/preparation (even without mentioning the microphone), execute the guide's **Mounted robot handoff: Codex diagnostic, human test, human recording** procedure. Read both readiness and microphone handoffs. Include saved-hotspot membership, Tailscale/SSH, idle state, clock, all seven streams and explicit RODE gain/processing review. Preserve an active recording before any change. Ask only for missing physical conditions/actions.
- Required order at the mounted robot: Codex runs one 30-second all-sensor diagnostic with 10-second snapshots, checks sensor values/files and both audio streams, reviews RODE headroom/clipping and applies/readbacks any chosen gain change, then leaves the powered-on rig and PowerShell ready for the human's own 30-second start/watch test. Validate that human test's saved files/settings without starting another capture; the human then starts the real recording. Do not skip microphone review just because connectivity/file checks pass, or automatically start the human's test/experiment. Keep lower-than-zero net levels with the configured pad available; distinguish app-verified pad/filter settings from Pi gain readback.
- Codex runs bounded labelled tests, checks levels/clipping/errors, compares ventilation/cooking samples, explicitly adjusts RODE gain between runs and records the chosen settings. Human handles permitted mounting, fan/heat/machine operation and listening. The helper measures recordings and applies requested settings; it does not auto-detect the environment or automatically optimize gain/placement/DSP.
- Normal prepare/start/health commands require all seven streams and preserve both microphone files. Normal start keeps the current RODE gain rather than resetting it to a home/robot preset; inspect/reapply the agreed gain explicitly after reconnect/reboot. Robot tuning is still required even though home integration passed.

## Work and handoff rules

- Preserve raw sessions and supplied research documents. Keep experiments identifiable by run/session ID and record relevant mounting/environment changes.
- Never store passwords, private SSH keys or tokens in documents, code, logs or chat.
- Call out new major dependencies, infrastructure or Pi configuration changes before introducing them. Normal recording preparation reuses the existing installation.
- Human actions include power, wiring, mounting, authentication when needed, physical observation and robot operation. Codex handles software preparation, recording control, checks and records within the requested scope. Recording preparation does not authorize robot motion.
- Validate changes with relevant local tests/checks. Report separately what passed locally, what was checked on the live Pi, and what remains untested. Keep this distinction in memory and backlogs too.
- Before finishing, perform the [mandatory completion review](#mandatory-completion-review). Leave the next action and any blocker explicit; do not mark unfinished work complete.
- Use plain language in updates. Do not commit, push or publish unless requested.
