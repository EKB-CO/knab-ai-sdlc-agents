# inventory.json schema (human-readable, schema 3.0)

The machine-checked version is `schema/inventory.schema.json`; the basis of every field is in `schema/field-basis.json`; `tools/inv_validate.py` enforces both plus the cross-checks below. **Extend with type-specific `details`, but never rename fields.** Set `"schemaVersion": "3.0"`. The core schema is technology-neutral. Decisions behind this version: `archive/docs/ba-agents-audit-and-plan.md` sections 10, 15 and 16 (D29 to D44); the precise contract for all workers: `docs/V3-CONTRACT.md`.

**What the inventory is not.** The inventory documents the application **as it is**. It holds no assessment (no disposition, complexity, risk rating, impact, priority), no sign-off or scope field, no PII classification and no recommendation. The Registry of Known Issues is a **separate project-level document** (`registry/known-issues.json`); the inventory only carries the application's **candidate** issues with temporary local ids.

## Basis: observed, derived, interpreted (decision D30)

Every field has a basis, declared once in `schema/field-basis.json` and shown as a colour band over the column headers in `inventory.xlsx`.

| Basis | Meaning | Rule |
|---|---|---|
| **Observed** | Read directly from export or MCP metadata. | Provenance in `sourceManifest.json`. |
| **Derived** | Computed by a script from observed data. | Never typed by the model; a script run reproduces it exactly. |
| **Interpreted** | Written by the model. | Must carry an evidence quote (verbatim, at most 200 characters, checked by `inv_evidence_check.py`) or point to observed or derived items. Without evidence it is dropped or becomes a candidate issue. |
| **Mixed** | The origin differs per record. | The record carries its own `basis` (`observed`, `derived` or `interpreted`). |

**Record-level `basis` is required** in `stateModels`, `journeys`, `executionPatterns`, `securityMatrix`, `testBasis`, `candidateIssues` and `candidateRisks` (the list is in `field-basis.json`), and **optional** on objects, where `objects[].basis` is a map for the two fields whose origin can differ per object: `{"subtype": "observed|derived|interpreted", "purpose": "..."}`. It replaces the `(inferred)` suffix and the old self-graded `confidence`. If `basis.purpose = interpreted`, the object carries `evidence`.

## Structure

```json
{
  "schemaVersion": "3.0",
  "sourceRun": { "application": "", "appCode": "<APP>", "prefix": "", "applicationUuid": "", "appianVersion": "", "exportDate": "", "inputs": ["mcp|parsed-json|raw-xml|ddl|properties|docs"], "agentRunDate": "", "limitations": [], "legacyNotes": [], "exportMCPOverlap": {}, "upgradedFrom": "2.2 (only on an upgraded file)" },
  "baseline": { "countsByType": { "interface": 0 }, "reconciliation": [ { "issue": "", "resolution": "" } ], "outOfPackageObjects": 0, "outOfPackageArtifacts": [ { "file": "", "kind": "", "note": "" } ] },
  "objects": [ {
    "id": "OBJ-0001", "uuid": "", "name": "", "type": "<type registry; see object-types.md>",
    "subtype": "kind of the object, values per type in object-types.md §1a; n/a | UNKNOWN",
    "counts": { "nodes": 0, "pages": 0, "fields": 0, "ruleInputs": 0, "fanIn": 0, "fanOut": 0 },
    "folder": "", "description": "", "purpose": "", "businessCapability": "CAP-01 Name", "status": "active|unreferenced",
    "inputs": [ { "name": "", "type": "" } ], "details": {},
    "security": [ { "group": "", "level": "viewer|editor|admin|denied", "appianRole": "" } ],
    "environmentSpecific": false, "businessRuleIds": ["BR-001"], "precedents": [], "dependents": [],
    "source": { "origin": "mcp|export|out-of-package", "appianVersion": "version the object was produced/last updated in, e.g. 21.4", "versionId": "MCP versionId or export versionUuid" },
    "basis": { "subtype": "observed|derived|interpreted", "purpose": "observed|derived|interpreted" }, "evidence": "<=200 chars, verbatim, when purpose is interpreted"
  } ],
  "dependencies": [ { "from": "OBJ-0001", "to": "OBJ-0002", "kind": "calls-rule", "locationRef": "line 246 | node: Send email | n/a", "occurrences": 1 } ],
  "unresolvedReferences": [ { "uuid": "", "foundIn": "OBJ-0001", "probableType": "", "reason": "associated-not-exported|outside-package|other-application|unresolved-name|other" } ],
  "systemFunctionUsage": [ { "function": "a!save", "count": 0 } ],
  "entryPoints": [ { "objectId": "", "kind": "startForm|sitePage|recordAction|scheduled|webApi|email|relatedAction|processLink|eventConsumer", "actor": "" } ],
  "orphans": [ { "id": "", "name": "", "type": "", "note": "" } ],
  "personas": [ { "id": "PER-01", "name": "", "groups": [], "responsibilities": "", "generic": false, "remark": "" } ],
  "capabilities": [ { "id": "CAP-01", "name": "", "description": "", "objectIds": [], "anchors": [] } ],
  "journeys": [ { "id": "UJ-01", "name": "", "actor": "", "trigger": "", "steps": [ { "n": 1, "actor": "", "action": "", "objectIds": [], "outcome": "" } ], "alternativePaths": [], "basis": "derived|interpreted" } ],
  "businessRules": [ { "id": "BR-001", "statement": "", "type": "validation|calculation|decision|routing|authorization|status-transition|data-constraint|integration-rule", "values": "", "objectIds": [], "location": "", "evidence": "<=200 chars", "capabilityId": "CAP-01" } ],
  "stateModels": [ {
    "id": "SM-01", "name": "", "entity": "", "purpose": "", "kind": "explicit|implicit-flags|implicit-process|mixed", "basis": "observed|interpreted",
    "storage": [ { "location": "", "objectId": "" } ], "states": [], "initial": "", "terminal": [], "unmodeledCombinations": [],
    "transitions": [ { "id": "TR-01-01", "from": "", "to": "", "trigger": "", "guard": "", "actor": "", "objectIds": [], "location": "", "ruleIds": [], "testCovered": false } ],
    "problems": [ { "type": "invalid-combination|dead-end|no-recovery|unreachable|unguarded|bypass|race-condition|layer-inconsistency|test-gap", "description": "", "evidence": "", "issueId": "LD-A01" } ],
    "mermaid": "stateDiagram-v2\n  [*] --> ..."
  } ],
  "notStateful": [ { "item": "", "reason": "" } ],
  "candidateIssues": [ { "id": "Q-A01 | LD-A01", "type": "Open Question|Defect Candidate", "source": "access-denied|missing-property|unclear-source|source-conflict|input-not-provided|external-counterpart-unknown|intent-unknown|scope-undecided|suspicious-behavior", "owner": "BusinessOwner|BA|Architect|AppianSME|Ops|Security (or a comma pair, as the source default)", "blocker": true, "description": "", "evidence": "object, location, short quote; for a gap: where we looked", "components": [ { "objectId": "OBJ-0001", "specifics": "" } ], "category": "(Defect Candidate only) null-handling|error-handling|dead-end|bypass|race-condition|inconsistency|validation-gap|security|data-integrity|other", "basis": "observed|derived|interpreted" } ],
  "candidateRisks": [ { "id": "R-A01", "description": "what could go wrong and why, factual", "evidence": "", "components": [ { "objectId": "OBJ-0001" } ], "relatedIssues": ["Q-A01"], "source": "analysis step or pattern that raised it", "basis": "observed|derived|interpreted" } ],
  "executionPatterns": [ { "id": "EP-001", "kind": "cycle|mni|subprocess-repeat|timer|schedule|loop-ui|async-refresh|paging-batch|retry|reentry|idempotency|time-dependence|alert|notification|archiving|sla|export|audit|platform", "objectIds": [], "where": "object + node/location", "driver": "what iterates or fires", "bound": "limit, UNKNOWN or n/a", "sideEffects": "writes/calls inside, none or n/a", "termination": "exit condition or n/a", "explanation": "plain words: what it does", "evidence": "<=200 chars, verbatim", "candidateIds": ["PC-003"], "basis": "observed|interpreted" } ],
  "interfaceFlows": [ { "id": "IF-001", "objectId": "", "role": "screen|child-component|process|report|api", "upstream": [ { "kind": "sitePage|recordView|startForm|taskForm|report|recordAction|interface|link", "objectId": "", "location": "" } ], "downstream": [ { "kind": "ruleCall|query|write|delete|startProcess|integration|navigation|document|email", "objectId": "", "trigger": "button/saveInto/load", "location": "" } ], "inner": [ { "kind": "childInterface|localVariable|stepIndex|refresh", "name": "", "objectId": "" } ], "contract": { "ruleInputs": [ { "name": "", "type": "", "required": true } ], "returns": "saveInto targets / outputs" } } ],
  "couplings": [ { "id": "CP-001", "medium": "table|constant|group|folder|document|process-variable|queue|other", "name": "", "writers": [], "readers": [] } ],
  "externalInterfaces": [ { "id": "EI-001", "locality": "external|database|internal", "direction": "inbound|outbound", "counterpart": "", "protocol": "", "auth": "", "envSpecific": false, "objectIds": [], "trigger": "", "data": "", "errorHandling": "", "method": "", "path": "", "timeout": "", "consumerKnown": false } ],
  "testBasis": [ { "id": "TB-001", "covers": ["BR-001", "TR-01-01", "EP-001", "LD-A01", "EI-001", "SEC-1", "TRAP-D1", "OBJ-0071"], "precondition": "observed condition, e.g. group = X", "input": "trigger", "expectedLegacy": "copied by script from the statement or description it covers", "observe": "generated text per source type", "basis": "derived|interpreted" } ],
  "dataModel": [ { "cdt": "", "entity": "", "table": "", "recordType": "", "fields": [ { "cdtField": "", "xsdType": "", "column": "", "type": "", "key": "", "recordField": "" } ], "issues": [] } ],
  "dbObjects": [ { "name": "", "kind": "table|view|procedure|trigger|sequence|index", "issues": [] } ],
  "plugins": [ { "id": "", "name": "", "version": "", "usedBy": [] } ],
  "securityMatrix": [ { "persona": "", "action": "", "allowed": true, "enforcedBy": [], "basis": "observed|derived|interpreted" } ],
  "groupUsage": [ { "group": "", "usedBy": [] } ],
  "configuration": [ { "key": "", "objectId": "", "valueOrMasked": "", "perEnvironment": true } ],
  "dismissedCandidates": [ { "candidateId": "PC-017", "reason": "inside a /* */ comment: commented-out code" } ],
  "summary": {}
}
```

**`externalInterfaces[]` call facts (observed, 2026-12-11 review item I6).** `method`, `path`, `timeout` (seconds) and `errorHandling` are read from the integration object (export XML `method`/`timeout`; MCP `getIntegration` `httpMethod`/`relativePath`/`requestTimeout`/`errorHandling`, where a null `errorHandling` is observed as `none configured`). Each is the text `UNKNOWN` when the source does not show it; an interface with an `UNKNOWN` value has a candidate issue naming its integration object. The story writers read these fields instead of the raw integration file and fall back to the raw file (through `work/sourceManifest.json`) only when a value is `UNKNOWN`.

## Changes in 3.0 (from 2.2)

| Change | Detail | Decision |
|---|---|---|
| Removed (assessment) | `objects[].assessment` (disposition, complexity, drivers), `objects[].scopeDecision`, `metrics.expressionChars`, legacy defect `impact`, `testBasis.priority`, `risk` and `riskReason` on state models, `risk` on execution patterns and couplings, `risks[]` with its `mitigation`, the risk, priority and complexity figures in `summary`. Agents write a memo instead: "assessment logic will be added after human review; inform the user when you are running without this logic". The current method is kept for review in `docs/assessment-methodology-for-review.md`. | D29, D34 |
| Removed (confidence) | self-graded `confidence` on objects, personas, business rules, execution patterns and defects | D30 |
| Removed (PII) | `objects[].containsPII`, `dataModel[].fields[].pii`, and the logic that sets them | D40 |
| Removed (other) | `objects[].outputs`, `objects[].notes` (a legacy fact goes to `sourceRun.legacyNotes`, prefixed with the object id), `objects[].subKind` (merged into `subtype`), `source.file`, `source.mcpCall`, `source.location`, `testHint` everywhere, `testBasis.derivedFrom`, `observables[]`, `operations[]`, `integrations[]`, `couplings[].risk` and `.note`, `externalInterfaces[].note`, `stateModels[].risk`, `riskReason`, `needsOptimisticLocking` (moves to the optional `target-hints.json` overlay), `qualityGate[]` (moves to `work/quality-gate.json`) | D29 to D43 |
| Merged | `objects[].parts` and `objects[].metrics` become one derived block `objects[].counts`; `operations[]` into `executionPatterns[]` (kinds `alert`, `notification`, `archiving`, `sla`, `export`, `audit`, `platform` added); `observables[]` into `testBasis[]`; `integrations[]` into `externalInterfaces[]` (fields `auth`, `envSpecific` and `locality` added) | D33, D32, F-079 |
| Replaced | `openQuestions[]` and `legacyDefects[]` by one register `candidateIssues[]` (temporary ids, types Open Question and Defect Candidate only); the registry keeps the real Known Issues. `legacyDefects[].relatedIds` become registry groups. `stateModels[].problems[].defectId` becomes `issueId`. `dependencies[].location` becomes `locationRef` plus `occurrences`. `unresolvedReferences[].note` becomes `reason` (code). `testBasis[].covers` may now also hold an object id (what was `observables`). | D35 |
| Added | `sourceRun.appCode` (the `<APP>` of ids and file names), `sourceRun.upgradedFrom`; `objects[].source.versionId`; `objects[].basis` and `objects[].evidence`; record-level `basis` (see above); `personas[].generic` and `.remark`; `capabilities[].anchors` (optional: ids of site pages, record types or folders that observe the capability); `candidateRisks[]`; `candidateIssues[].category`; `executionPatterns[].explanation` and `.evidence` (mandatory); `field-basis.json` | D30, D31, D34, D35, N-013 |
| Kept (on hold or derived) | `capabilities`, `objects[].businessCapability`, `businessRules[].capabilityId` (on hold, D38; marked interpreted). `status` with two derived values `active`, `unreferenced` (D39). Derived fields stay in the file tagged derived (`precedents`, `dependents`, `fanIn`, `fanOut`, `businessRuleIds`, `capabilities[].objectIds`, `orphans`, `systemFunctionUsage`, `groupUsage`, `interfaceFlows`, `plugins[].usedBy`, `stateModels[].mermaid`, `summary`) | D38, D39, D41 |
| Changed | `testBasis` is **stored** and is the single place for tests (D32): `covers`, `precondition` (kept, from the observed condition), `input` (the model writes it with the rule, pattern or issue), `expectedLegacy` (copied by script), `observe` (generated text). `source` holds only `origin`, `appianVersion`, `versionId`. `executionPatterns` required fields change (see schema). | D32, D42, D43 |
| Type list | the type enum follows the type registry (`docs/dictionary/type-registry.json`); `queryRule` is no longer in the enum | |

## Candidate issues and risks (temporary ids)

`candidateIssues[]` is the inventory's input to the project-level Registry of Known Issues. One record per instance; nothing is merged. Ids are **temporary local ids**: `Q-A01` (Open Question, batch range A) or `LD-A01` (Defect Candidate), or `Q-001` / `LD-001` after the coordinator made them unique. The registry import (Phase G1) allocates the final `KI-xxx` code and stores `{application, localId}` as `origin`. A story cites only imported codes. Rules for source, owner, blocker and type: `agents/shared/known-issue-handling.md`, section 5. `owner` and `blocker` start from the source default. A Legacy Defect is never written by an agent: only a person's approval creates one, in the registry. The `candidateIssues[].id` prefix says the type: `Q-` Open Question, `LD-` Defect Candidate. `category` is filled only on Defect Candidates.

`candidateRisks[]` are factual observations of what could go wrong and why (for example an external call with no error branch). They carry **no rating and no mitigation**. The registry import allocates `RK-xxx` and shows them on the Risk Register sheet. Where a risk hides a real unknown or a suspected defect, raise the candidate issue as well and list it in `relatedIssues`.

## Personas fallback (D31)

A persona comes only from observed groups or roles, or is a generic one. When the sources hold no persona data (MCP and application files both lack groups or role maps), the inventory carries the generic personas `PER-USER` ("USER", for human actors) and `PER-SYSTEM` ("SYSTEM", for processes, integrations and timers) with `generic: true` and a `remark`: "Real persona data was not found in MCP or application files (see <candidate issue id>)". One candidate issue (source `access-denied` or `missing-property`, owner Security, AppianSME, blocker No) tracks the gap per application. `PER-SYSTEM` is allowed whenever automated actors exist; `PER-USER` only as the fallback. `securityMatrix` rows then name the generic persona and `basis` shows what holds.

## Provenance, versions and the source manifest

- `objects[].source.origin`: `mcp`, `export` (read only from an export file because MCP does not expose the fact), `out-of-package`.
- `objects[].source.appianVersion`: the Appian version that produced or last updated the object. Mixed versions inside one application are expected; keep every object type in one inventory.
- `objects[].source.versionId`: the MCP `versionId` or the export `<versionUuid>`; the change detector for change mode and the Portfolio Index.
- **Paths and MCP calls live in `work/sourceManifest.json`** (contract: `docs/V3-CONTRACT.md` section 2.5), written by `inv_parse.py` and `inv_mcp_normalize.py`. The inventory no longer stores `source.file`, `source.location` or `source.mcpCall`; the evidence check and the verifiers look them up there. The raw source files must stay available next to the inventory.
- `sourceRun.legacyNotes`: one string per difference or specific found in an older application or export (encoding, node or function version, missing field). An object-level legacy fact goes here, prefixed `legacy: OBJ-0001:`.
- Object roles: MCP runs always call `getObjectSecurity` (N-022). The export wins for roles when both sources exist. When roles are unreadable, `security` stays empty and a candidate issue records the gap.

## Optional overlay `target-hints.json`

Not part of `inventory.json`. Technology-specific hints for a chosen target live in a separate file, only when requested (see `optional/target-hints/README.md`; machine form `schema/target-hints.schema.json`). In 3.0 it also receives `stateModels[].needsOptimisticLocking`, as a text hint under `stateModels["SM-01"]`:

```json
{ "schemaVersion": "2.2",
  "objects": { "OBJ-0001": { "hint": "", "component": "" } },
  "dataModel": { "<cdt or table>": { "<field>": { "postgresType": "" } } },
  "stateModels": { "SM-01": "<hint>" },
  "configuration": { "<key>": "<hint>" },
  "plugins": { "<id>": "<hint>" } }
```

## Cross-checks the validator enforces (beyond the schema)

- (3.0) `schemaVersion` is `3.0`; no field removed in 3.0 is present (`assessment`, `scopeDecision`, `confidence`, `containsPII`, `pii`, `testHint`, `risk`, `riskReason`, `mitigation`, `source.file`, `source.mcpCall`, `source.location`, `parts`, `metrics`, `subKind`, `openQuestions`, `legacyDefects`, `risks`, `operations`, `observables`, `integrations`, `qualityGate`, `notes`, `outputs`, `testBasis.priority`, `testBasis.derivedFrom`); no core field named `hint`, `component`, `postgresType`, `targetHint` or `replacementHint`; a `target-hints.json`, if present, validates against `schema/target-hints.schema.json` and its keys exist in the inventory;
- every field path in the file is known to `field-basis.json`; every record of a register in `recordLevelBasisRequiredIn` carries `basis`; an interpreted record carries evidence (an **upgraded** file, `sourceRun.upgradedFrom`, gets warnings instead of errors for missing evidence and missing `basis`);
- every ID referenced anywhere (`objectIds`, `from`/`to`, `covers`, `ruleIds`, `issueId`, `relatedIssues`, `capabilityId`, `components[].objectId`, `candidateIds`) exists;
- every object has a non-empty `subtype`; `UNKNOWN` is allowed only with a candidate issue that names the object; `counts` is a flat dict of integers and agrees with `details` (process model `nodes` = number of nodes, site `pages` = number of pages, record type `fields` = number of fields; `fanIn`/`fanOut` equal the number of distinct (neighbour, kind) pairs, i.e. the length of `precedents` / `dependents`; `ruleInputs` equals `len(inputs)`);
- `status` is `unreferenced` exactly when no dependency edge points to the object and it is not an entry point (objects of type `application` and `folder` are exempt: containers are not referenced by edges and stay `active`); `precedents` and `dependents` are the exact inverse of `dependencies`; `businessRuleIds` and `capabilities[].objectIds` are the inverses of the rule and capability references;
- `baseline.countsByType` equals the count of `objects` per type, or `baseline.reconciliation` explains the difference; every catalog type has a count (zeros included);
- every state-machine problem has a candidate issue (`issueId`); every candidate issue has at least one component and `evidence`; a Defect Candidate has `category`, an Open Question has none; `type` matches `source` (only `suspicious-behavior` is a Defect Candidate); no candidate issue holds a field named like a fix or recommendation;
- every business rule, transition, execution pattern, external interface, Defect Candidate and role x action row is covered by a `testBasis` entry; `expectedLegacy` equals the text it covers;
- every journey step lists objects that exist; every entry point is in a journey;
- every interface (type `interface`) appears in `interfaceFlows` with at least one upstream, or is in `orphans`;
- no secret-like value in any string (key patterns, long base64, AWS key shapes, `password=`); no `KI-`, `GR-` or `RK-` code anywhere in the inventory (those exist only in the registry);
- `work/run.json` lists the guides read for each pass.

Document and register IDs are stable across runs when the same objects appear (derive `OBJ-` order from the sorted UUID list, never from discovery order).
