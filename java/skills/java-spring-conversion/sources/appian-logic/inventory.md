# Appian logic inventory (discovery)

Read the export objects of the slice. Record in `inventory.json` (names as in the export, so later stages can cite them).

## Objects

- **Expression rules**: uuid, name, folder, description, inputs (name, type, required), definition (SAIL), test cases
  (name, input values, expected). A call to another rule is `rule!Name(...)` or `#"uuid"(...)`: record the call graph.
- **Constants** (`cons!NAME`): name, type, value.
- **Data types (CDT)**: name and fields (name, type). **Data stores**: name and entities (entity name, table, data
  type, primary key, generated or not).
- **Connected systems and integrations**: system, base URL setting, authentication (for example API key header name),
  integration name, method, path, inputs, outputs.
- **Web APIs**: name, method, path (kept as given: the `/suite/webapi/` prefix is part of the contract), inputs
  (name, type, required), security (API key header, service account), the SAIL expression.
- **Process models**: variables (name, type, parameter), nodes (id, type, name, attributes, SAIL expressions inside
  steps), flows (from, to, condition, default). Node types seen: `start`, `end`, `scriptTask`, `smartService`,
  `writeToDataStore`, `userTask` (assignee `group:<uuid>`, interface, deadline, escalation), `xor`, `and`, `or`,
  `subprocess` (ref to another process), `timer` (delay).
- **Groups and security**: groups, members only if the export holds them, which objects use which group.
- Interfaces, sites, record views: listed for the UI slice, not converted here.

The ledger (`logic-ledger.mjs refresh`) lists the objects of an **unpacked** export; unzip it into a scratch folder first and
point `source.path` at that folder. Object kinds it does not know are listed as `unclear`: read them by hand.

## SAIL facts per unit

`features`: `sail` (contains expressions), `integration`, `security`, `validation`. Note functions used (`a!forEach`,
`a!localVariables`, `a!queryRecordByIdentifier`, `a!httpResponse`, `a!toJson`, `if`, `isnull`, `round`...). A function you
cannot map is an open question, not a guess.

## Requirements

Read `requirements/<app>/REQ-*.yaml` if present. Link each requirement to the objects it names; examples that name exactly
one rule become rule cases (see `<spring>/sources/appian-logic/rule-cases.md`).

## Capability keys

`bpm.engine`, `bpm.human-task` (user tasks), `bpm.timer`, `bpm.gateway`, `bpm.subprocess`, `bpm.script-task`,
`data.persistence`, `data.query`, `integration.rest`, `integration.soap`, `integration.email`, `integration.push`,
`document.pdf`, `document.storage`, `api.rest` (web APIs), `security.groups`, `security.api-key`,
`security.service-account`, `security.oauth`, `security.current-user`, `time.clock` (`today()` and `now()`).

## Risk flags

Process models with timers or human tasks (engine needed), running in-flight instances (cut-over), `push` with no
Spring equivalent, SAIL functions without a mapping, rules called through UUID that are not in the export, groups with no
Azure AD equivalent, objects outside the slice that the slice calls.
