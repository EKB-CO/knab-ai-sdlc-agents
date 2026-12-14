# Pass 3 family: business logic, state, defects, repetition, interface flow

Read this file before Pass 3. Also read `catalogs/equivalence-traps.md`. Look up process node types and smart services in `docs/appian-reference/process-nodes-and-smart-services.md` and SAIL components in `docs/appian-reference/sail-components.md` **by entry** (search for the function name or `local-id`), never load a whole reference file.

Read logic through MCP `get*` calls first (primary source); use export files only for what MCP does not expose, and label differences found in older exports as legacy (`sourceRun.legacyNotes`, prefixed `legacy: OBJ-0001:`). Never call a test, run or other write MCP tool to observe behavior: that becomes a candidate issue.

Derive everything from the objects, **not** from naming alone, and record the evidence (rule 1). Describe legacy behavior exactly; never propose fixes (rule 9).

## Pass 3: business decomposition

- **Personas/roles: only from observed groups and roles** (object security, task assignment, UI group checks and site page visibility expressions). Never invent a persona from naming alone. **Fallback:** if no persona data exists in any source, write the generic personas `PER-USER` (human actors) and `PER-SYSTEM` (processes, integrations, timers), `generic: true`, with the remark "Real persona data was not found in MCP or application files (see <candidate issue id>)"; the Coordinator raises one candidate issue per application (Phase D2). `PER-SYSTEM` is also allowed whenever automated actors exist. No `confidence` field.
- **Business capabilities:** assign every object to exactly one primary capability (`Technical / Shared` is allowed). Capabilities are interpreted content (kept on hold, decision D38): list in `anchors` the observed structure that supports each one (site pages, record types, folders) when there is one.
- **User journeys:** ordered steps: actor → screen/task → decision → data change → next step, including rejection, cancellation, timeout and error paths. Each step links to object IDs. Every entry point and every user task appears in at least one journey. **Journeys carry no test scripts or acceptance criteria** (a later test agent owns them). Each journey has a record-level `basis` (`derived` when the script skeleton from entry points and process flow is unchanged, `interpreted` when you added or named steps).
- **Business rules register:** every condition, calculation, threshold, status transition, validation, eligibility or routing decision in any object. One plain-language sentence each; type (`validation | calculation | decision | routing | authorization | status-transition | data-constraint | integration-rule`); source objects; **exact location** (rule, node, field); the literal values involved; an evidence quote (max 200 characters); the `capabilityId`. No test hint and no confidence field: the test trigger goes into `testInputs` (below). Example (placeholders): `BR-007: If the scoring service response equals 1, the case status is "<StatusA>"; otherwise "<StatusB>". Source: <AppPrefix>_<RuleName> (expression).`

### Process nodes: where the logic hides

Read the node configuration, not the node names. Node types are identified by `icon id` + `ac/local-id` (see `export-xml-encoding.md` §4). For each node capture, as rules or attributes:
- **gateway conditions and default path** (routing rules): each condition, target and the default;
- **script task outputs** (`target:expression`): calculations and state changes;
- **assignees** (group, lane, expression) and reassignment privilege; **run-as** (initiator, designer);
- **task form** (interface and its inputs/outputs);
- **smart service parameters** and what they write (see the W flag in the node reference);
- **exception flows, escalations, deadlines, timers** (these also go to 3d);
- **node outputs written to variables**, and parallel branches writing the same variable.

## Pass 3b: state machines (explicit and implicit)

Appian rarely models state in one place. Find every state machine, **especially implicit ones**, because the new system must make each one explicit.

**Where to look:**
- status/state/type columns and CDT fields (DDL, XSD) and the constants that hold status values;
- groups of boolean flags used together in conditions (e.g. `isSubmitted` + `isApproved`);
- process structure: lanes, user tasks and gateways are implicit states, and so is "a process instance is active or complete" for a record;
- `a!save`, write-to-entity nodes and script-task outputs that set status fields (**every write to a state field is a transition**);
- conditions on record actions, related actions and buttons (`showWhen`, `disabled`) that depend on status; group checks that act as guards;
- timers, deadlines, escalations (automatic transitions); integration responses that set state;
- wizard or multi-step interfaces (step index local variables).

**For each state machine:** ID, name, entity or process, purpose; **storage** (every place that holds the state; several places is already a finding); **states** including implied ones (for flag groups list only the combinations the code reads or writes, mark the rest `unmodeled`); initial and terminal states; **transitions** (from → to, trigger, guard with verbatim values, actor/role, location, BR IDs, whether an Appian test case covers it); a Mermaid `stateDiagram-v2`.

**Problem checklist** (evidence for each finding):
- contradictory state combinations the code still allows;
- dead-end states, and states with no recovery (rejection, error, timeout, integration failure);
- unreachable states (defined, never written);
- unguarded transitions, and transitions that can be **bypassed** (record action, Web API, `a!completeTask`, direct DB write, admin process);
- race conditions: parallel AND branches writing the same field, two tasks open on one record, read-modify-write without versioning;
- disagreement between layers (UI options vs. constants vs. DB values vs. process logic);
- transitions without any Appian test case.

Each problem also becomes a candidate issue of type Defect Candidate (3c); its temporary id goes into the problem's `issueId`, and the problem carries `evidence`. Each state model has a record-level `basis` (`observed` for an explicit status field, `interpreted` for an implicit model, with evidence).

**No risk rating and no concurrency flag.** A state model carries no `risk`, `riskReason` or `needsOptimisticLocking` (the concurrency hint belongs to the optional target-hints overlay, `optional/target-hints/`). The new system must reproduce legacy states and transitions, **including the problems found**.

## Pass 3c: suspected defects (candidate issues, catalog only)

Collect logic that looks defective or inconsistent. Each is **one candidate issue of type Defect Candidate** (source `suspicious-behavior`, owner BusinessOwner, blocker No by default): what the code does today (exact) in `description`, why it looks suspicious, `evidence` (object ID + location + short quote), `category` (`null-handling | error-handling | dead-end | bypass | race-condition | inconsistency | validation-gap | security | data-integrity | other`), `components`, `basis`. One record per instance; similar ones are linked later in a registry group, never merged here. Every Defect Candidate also gets a `testInputs` entry (what is done to see the legacy behavior). No impact rating, no disposition, no fixes, no per-defect decisions. Only a person's approval, in the registry, turns a Defect Candidate into a Legacy Defect.

Raise an Open Question only when you cannot tell what the legacy behavior **is**.

## Pass 3d: execution patterns (cycles, repetition, multi-time execution)

Start from the script's candidate list (`work/candidates-patterns.json`): process-graph back-edges, MNI nodes, timers and schedules, loop/async function usage with locations, paging and batch sizes. **Confirm each candidate, explain it, and add what scripts cannot see.** One register entry per pattern in `executionPatterns` (this register also holds what earlier schemas kept as `operations`: alerts, notifications, archiving, SLAs, exports, audit and implicit platform behavior; see Pass 7):

| Kind | What to capture |
|---|---|
| `cycle` | back-edge in a process: from → to nodes, the exit condition, whether it loops through a gateway (the docs warn against that), maximum iterations |
| `mni` | node, count source (integer, variable, array length, expression, per assignee), sequential or parallel, move-on rule, the 1,000 default limit, what each instance writes, shared variables |
| `subprocess-repeat` | subprocess started once or many times, sync or async, data passed back |
| `timer` | start-event timers, timer events, exception timers, escalations, deadlines: delay or recurrence, time zone, what fires |
| `schedule` | recurring starts and recurring exports (often in constants): when, who runs it, what it writes |
| `loop-ui` | SAIL iteration (`a!forEach` and similar): what it iterates, **writes or calls inside the loop** (flag), size assumptions |
| `async-refresh` | refresh intervals, `refreshAfter`, `loadDataAsync`, polling |
| `paging-batch` | page size, 1,000-identifier batches, 5,000-row ceilings, row limits that truncate silently |
| `retry` | integration retries (none for Call Integration), automatic retries, manual re-run paths |
| `reentry` | the same record started twice, two open tasks on one record, a process that restarts itself, at-least-once event delivery |
| `idempotency` | whether running the same write twice is safe (insert-if-key-empty vs. update, constants incremented) |
| `time-dependence` | logic that depends on the current time or time zone (`now()`, `today()`, `pp!timezone`): what it decides, which zone applies |
| `alert`, `notification`, `archiving`, `sla`, `export`, `audit`, `platform` | process alerts and who gets them, notification and e-mail templates, archiving and retention, deadlines and escalations, scheduled exports and their row ceilings, audit and process history used by reports, implicit platform behavior a new system will not give for free |

For each entry: `where` (object + node/location), `driver` (what iterates or fires), **`explanation`** (what it does, in plain words) and **`evidence`** (verbatim quote); optional `bound`, `sideEffects`, `termination` (`n/a` when they do not apply, `UNKNOWN` with a candidate issue when they apply and are not readable); `basis`. No risk rating. Silent truncation by a default limit and any write inside a loop are recorded as plain facts (and as a candidate risk in Pass 8 when appropriate). The test trigger (run with 0, 1, many, at the limit; double-start; other time zones for timers) goes into `testInputs`.

## Pass 3e: interface flow and coupling

Goal: show what happens **before, after and inside** every screen and process, and the hidden links between objects. Start from the script's call-edge candidates (`work/candidates-flow.json`). Registers: `interfaceFlows`, `couplings`, `externalInterfaces`.

- **Upstream** (who opens it): site page, record view or list, start form, task form, report, record action, another interface, a link or button elsewhere. Each interface has at least one upstream or is flagged as orphan.
- **Downstream** (what an action triggers): rule and decision calls, queries (entity, record type, process analytics), writes and deletes (including `saveInto` writes), process starts, integration calls, navigation to other pages/records/tasks, documents and e-mails.
- **Inner** (inside the screen): child interfaces and reused components, local variables, step indexes (wizards), `a!refreshVariable`, and the **contract**: rule inputs (name, type, required) and what is passed back through `saveInto` or an output.
- **Implicit coupling:** a table, constant, group, folder, document or process variable that one object writes and another reads, with no call between them. These are the links a rewrite loses. One `couplings` entry each: medium (table, constant, group, folder, document), writer(s), reader(s). No risk and no note (writers and readers are derived by script).
- **External:** inbound callers (Web API consumers, e-mail starts, messages) and outbound consumers (files, object storage, scoring or prediction endpoints, e-mails, events), with counterpart, trigger, data, error handling (`externalInterfaces`; integrations are merged into this register). Who consumes a file or export you can see only from the producing side is a candidate issue (source `external-counterpart-unknown`).
- Output for the report: a **system-context view** (the application, users by persona, external systems, data flows) and a **per-screen spec stub** (purpose, upstream, inputs, data read, actions → effects, validations, visibility rules).

## Test inputs (written together with the rule, pattern or issue)

For every business rule, execution pattern and candidate issue add one entry to `testInputs` in the same pass file: `covers` (its id), `precondition` (the observed condition: a group, a status value, a constant; never a guess) and `input` (what is done or supplied, with literal values from the logic; for a limit also the boundary). A script builds the stored `testBasis` from these entries, copies the expected legacy result from the rule statement or issue description and generates the `observe` text. Transitions, external interfaces, role x action rows, equivalence traps and objects get script-built entries. No test scripts, no priority.
