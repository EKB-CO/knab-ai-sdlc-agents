# After migration: UAT, defects, gap rounds, fully migrated

> **Status: To build.** The earlier pages end at `verified`. This page covers client acceptance, bug fixing on
> migrated code, and further rounds for anything the first round missed, misinterpreted or deferred. The goal is an
> application that is fully migrated and works like the source.

## Environments and where each check runs

| Environment | What runs there | Who | Result |
|---|---|---|---|
| Source (frozen Appian) | R3 baseline runs. It is the reference for any "how should it behave" question. | QA | expected behaviour |
| dev | Jenkins deploys `main` of both code repos after each merge. QA runs R4 parity against the source. | QA | `verified` per component |
| test (UAT) | Release candidates promoted from dev. Client key users run acceptance. | client key users, QA records | `accepted` per component, or Bug tickets |
| prod | Cutover per application, after the completeness check passes (see "When an application is fully migrated" below) | architect, Alen (DevOps) | application in `maintenance` |

- **Promotion rule.** Only builds that passed R4 on dev for the components in the drop go to test. A fix for a
  UAT defect goes through dev and the R4 rerun for that component first, and then goes to test again.
- **Recording UAT.** QA writes the UAT result for each component in
  `_app/reconciliation/UAT/<component>.md` (the entry-point UUID for Appian, a file-safe slice or unit slug for code to code) (scenarios run, result, approver, date, Jira links). The bot reads
  it and sets the component's objects `accepted`. The client approver for each application is named in
  `apps.json` (`uatApprover`).

## Classifying a defect

Every defect is classified before anyone fixes it, because the class decides what the right behaviour is.
`appian-qa-failure-analyst` proposes the class (extension of A10). QA confirms it, and the BA confirms
misinterpretations.

| Class | What decides correct behaviour | Handling | Status effect |
|---|---|---|---|
| `parity` (target differs from source) | the frozen source app | fix lane | object `reopened`, then the normal path |
| `quirk` (target reproduces a source bug) | a person: BA and client | keep it as `QK-`, or fix it as a deviation `DV-` | unchanged, or `reopened` |
| `misinterpretation` (story or scenario was wrong) | source evidence | Gap (13.4): fix the story, then the scenario, then the code | component back to R1 |
| `missed` (behaviour not migrated at all) | source evidence | Gap (13.4) | new or reopened slice |
| `environment` (configuration, data, access) | DevOps | no code change | none |
| `change` (new requirement, no source behaviour) | client product owner | normal story, no migration objects | none |

## The fix lane

- A Bug ticket (or a Gap ticket, 13.4) links to the original story and names the component and the object
  UUIDs (or the unit ids for code to code). It gets a small ticket folder with `lanes/fix.md`.
- `team-sync start PROJ-456 --lane fix` is the one case where `start` accepts `verified` or `accepted`
  objects. It only accepts objects named in the ticket, and it sets them `reopened`. The usual ownership
  and dedup checks still apply: a second fix on the same object is refused while the first is open.
- The PR carries `lane: fix` and `fixes: [PROJ-456]`. After merge the bot sets the objects `migrated`.
  R4 for the component sets them `verified`, and the UAT retest sets them `accepted`.
- **Each fix adds the test that would have caught it.** QA adds or corrects the scenario in the R2 coverage
  matrix. A fix PR with no new or changed scenario id needs a reason in the PR.
- **Maintenance uses the same lane.** After cutover the application's stage in `apps.json` is `maintenance`.
  Bugs use the fix lane. Changes (class `change`) are ordinary stories with `objects: []` in the PR block,
  and the bot changes no migration status for them. This is the normal SDLC with the same agents: the
  `java-dev` and `angular-dev` profiles, Jenkins gates and the QA regression suite built during migration.

## Gap rounds: missed, misinterpreted or deferred work

A **gap** is behaviour of the source that the migrated application does not have, or has wrongly, because an
earlier step missed or misread it. Gaps come from UAT, R4 failures that trace back to analysis, developers and
QA noticing something, the completeness check (13.5), and `deferred` objects whose round has come.

Gaps are records in the same log as discrepancies (`_app/reconciliation/discrepancies.json`), so there is one
place to look:

```json
{
  "id": "DSC-0107",
  "stage": "gap",
  "type": "missed-in-migration",
  "origin": "uat",
  "round": 2,
  "component": "a1b2c3d4-...",
  "objects": ["f9e8d7c6-..."],
  "rootCause": "slicing",
  "evidence": { "source": "R3-source-baseline/a1b2c3d4.md#scenario-14", "uat": "PROJ-480" },
  "severity": "high",
  "owner": "anton",
  "status": "open",
  "ticket": "PROJ-481"
}
```

Types: `missed-in-migration`, `misinterpreted`, `deferred-due`. `rootCause` is one of `analysis`, `stories`,
`slicing`, `conversion`, `scenario` or `agent-library`.

```mermaid
flowchart TD
  IN["Gap reported: UAT, QA, dev, completeness check, deferred round due"] --> CL["Classify (13.2) and write the gap record"]
  CL --> LO{"Object in catalog.json?"}
  LO -- "no" --> DX["Discovery defect: Alina or Ievgen check the export, catalog updated"]
  DX --> IM
  LO -- "yes" --> IM["Impact: usedBy, slices, contracts, scenarios"]
  IM --> SL{"Object owned by an open slice?"}
  SL -- "yes" --> RS["Add to that slice"]
  SL -- "no" --> GS["New gap slice in slices.json, round N, approved like any slice"]
  RS --> CM["Change mode: re-analyse only the impacted records (inventory, stories)"]
  GS --> CM
  CM --> R1["Component back to in-review: R1 for the impacted part"]
  R1 --> R2["R2: scenarios added or corrected"]
  R2 --> DEV["Fix lane or normal lanes, PR with round N and fixes"]
  DEV --> R4["R4 on dev, then UAT on test"]
  R4 --> ACC["accepted"]
  CL -- "rootCause agent-library" --> LIB["PR to knab-ai-sdlc-agents (conv-lessons), so the next application avoids it"]
```

- **A round is a planning batch.** Gaps found during one UAT drop are collected, sliced and planned together as
  round N. A high-severity gap goes straight in without waiting for the batch.
- **Change mode already exists for BA work** (`appian-ba-analysis/agents/shared/change-mode.md`: a change plan,
  then a patch-merge, then a check that nothing else changed). A gap round reuses it. Only the impacted records
  are re-analysed, and unchanged reconciled parts keep their status.
- **Root causes are counted.** The retrospective after each round reads `rootCause` across gaps. Many
  `slicing` gaps mean the slicer rules need fixing. Many `agent-library` gaps mean an agent or skill needs a fix
  before the next application.

## When an application is fully migrated

"Done" for an application is a check that a script runs, not an opinion. A `completeness` script runs in CI
for each application and writes its result into `_app/STATUS.md`. The application can be cut over when every
item passes:

1. **Every object has a final status.** Every UUID in `catalog.json` is `accepted`, `external` (with the owning
   app accepted) or `out-of-scope` (with approver and reason). The counts of `planned`, `in-progress`,
   `deferred` and `reopened` objects are zero.
2. **No silent drops.** Every `unreferenced` object (already flagged by `appian-discovery` and the inventory
   as a `scope-undecided` candidate issue) has a scope decision. Every active object that no entry point
   reaches (timer or scheduled process models, web APIs called only from outside, groups, email templates,
   data stores) belongs to a slice. The slicer uses them as extra roots next to the scope-map entry points.
3. **Nothing open.** No open discrepancies or gaps. Every `QK-` and `DV-` has a recorded decision.
4. **Tested.** R2 coverage is 100%, R4 passes for every component, and UAT has accepted every component.
5. **Beyond functional parity.** A checklist per application has an owner and a result for each of: security
   and role mapping, data migration, cases still in progress at cutover, integrations and connected systems,
   notifications and documents, scheduled jobs, reports, performance and audit. The source being frozen does
   not remove its data or open cases; who owns their migration is still to be decided.

For code to code (.NET, React) item 1 uses the unit list. The script lists every route, controller, job and page
at the source commit, and each one must map to a unit with a final status. Code-to-code has no R1 (section
10.2), so this is how a missed endpoint is found.
