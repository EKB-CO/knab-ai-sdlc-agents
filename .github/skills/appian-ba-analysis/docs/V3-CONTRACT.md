# V3 contract (authoritative; every worker implements against this file)

Status: written 2026-12-11 (step 1 of 5). Decisions D29 to D44 and the Known Issue model v2 live in `archive/docs/ba-agents-audit-and-plan.md` (sections 10, 15, 16). Where this file and an older document disagree, this file wins. Conflicts and assumptions: `docs/V3-open-points.md`.

## 0. Rules for all workers

1. **Edit only inside `C:\.codemie\Appian_analysis_package_V3.0` (V3).** V2.0 is read-only reference. Never touch `Appian_MCP_Server/`. Never edit the sample inventories or stories in `testing/` (they are 2.2 inputs); all test output goes to a temp folder (`testing/_tmp/<worker>/`, deleted at the end) or the OS temp folder.
2. **No sample names** (ICP, OF, vendors, record names) in agent files; `<APP>` is the application code. Sample names are allowed only in `testing/` and in `tools/` self-tests.
3. **No `KI-`, `GR-`, `RK-` code is ever written into an inventory.** They exist only in the registry. Inventories carry temporary ids.
4. **Agents write interpreted content with evidence; scripts write derived content.** Never ask the model to type a derived field.
5. **Scripts**: standard library only, except the Excel scripts (`openpyxl`, `XlsxWriter`). On this machine both libraries live in the user site-packages, which `python -I` and `-s` hide. Run Excel scripts as `python -E tools/<script>` (documented in `tools/README.md`); all other scripts keep `python -I`. Every script prints a compact summary and exits 0 ok, 1 findings that fail, 2 usage. Every file write is atomic (write `<name>.tmp`, flush, rename).
6. **Workers do not ask questions.** Take the stated assumption (section 6), implement it, and add a line to `docs/V3-open-points.md` if something new must be confirmed.
7. Front matter of every agent file stays valid; every path named in an agent file must exist or be marked "to build".

## 1. Folders and files in V3

```
V3/
  RUN-SEQUENCE.md                      W-workflow-qa   the sequential run: Inventory -> registry import -> User Stories -> RVA (section 8)
  README.md                            W-workflow-qa   what V3 is, folder map, how to start
  Appian_MCP_Server/                   (untouched)
  agents/
    CHANGELOG.md                       all workers append one entry
    appian-inventory*.agent.md (5)     W-inventory-agents
    appian-inventory/                  W-inventory-agents (schema, catalogs, outputs, passes, optional, subagent-brief.md)
      schema/inventory-schema.md, inventory.schema.json, field-basis.json   DONE (step 1)
      catalogs/object-types.md, outputs/xlsx-layout.md                       DONE (step 1)
    shared/                            W-inventory-agents (known-issue-handling.md, change-mode.md, run-state-and-logging.md)
    user-stories/                      W-story-verification-agents
    verification/                      W-story-verification-agents (coordinator, 5 verifiers, stacks/)
  tools/                               W-tools-existing (CHANGE), W-tools-new (NEW) - section 4
  docs/
    V3-CONTRACT.md, V3-open-points.md  step 1
    V3-mini-test-report.md             W-workflow-qa
    ba-agents-audit-and-plan.md, assessment-methodology-for-review.md, inventory-field-decisions*.xlsx   (reference, copied)
    verification-agent-criteria.md     W-story-verification-agents
    appian-reference/, dictionary/, mcp/, optional-target-hints/, *.xlsx matrices                         (copied, unchanged)
  testing/
    ICP/inventory/, OF/inventory/      2.2 samples (read-only inputs)
    ICP/fixtures/                      training fixtures (W-workflow-qa decides what to adapt, section 7)
    exports/ICP/                       copy of the ICP export (read-only input)
    _tmp/                              scratch (deleted)
```

### 1.1 Run output layout (one project folder per client project; V3 itself holds only the framework)

```
<PROJECT>/
  project.json                         section 2.10
  registry/                            PROJECT level, one writer under registry/run.lock
    known-issues.json  known-issues.xlsx          section 2.2
    portfolio-index.json  portfolio-index.xlsx    section 2.3
    portfolio-links.json                          derived: {"KI-001": ["ES-001","SA-004"]}
    import-report.json  group-candidates.json
    state.json  run-log.jsonl  progress.md  run.lock
  apps/<APP>/
    work/                              inventory working folder
      parsed.json (parsed_export.json, parsed_mcp.json)  detect.json  briefs.json  pass*.json  dossier-*.json  testInputs in pass files
      sourceManifest.json              section 2.5
      quality-gate.json                validator output (replaces inventory.qualityGate)
      reads-<batchId>.json             source files each batch author read (object, file, records supported)
      review/                          Inventory Reviewer: review-<batchId>.json, review-cross.json, review-application.json (replaces the self-check; docs/change-plan-inventory-reviewer.md)
      derive-report.json               what inv_derive.py templated or skipped
      run.json  state.json  run-log.jsonl  progress.md  run.lock
      mcp/ (raw/, expr/, manifest.json)   MCP capture
    inventory/
      inventory.json  inventory.xlsx  evidence-check.json  target-hints.json (optional)  inventory-report.md (optional)
      issue-map.json                   section 2.8, written by the registry import, never edited by agents
    stories/                           <APP>-stories-<type>.md, <APP>-backlog.md, <APP>-coverage-report.md, index.json, trace-index.json, plan.json, state.json, run-log.jsonl, run.lock
    verification/                      <APP>-verification-report.md, per-check result files, findings.json, sample.json (section 2.6), loop.json (loop counter, written by ba_project.py loop), state.json, run-log.jsonl
    handoff.json                       section 2.6
    findings.json                      current routed findings (copy of verification/findings.json plus human findings)
    changePlan.json  changeset.json    inventory change mode
```

`<APP>` = `sourceRun.appCode` (pattern `^[A-Z][A-Z0-9]{1,7}$`), set in `project.json` and copied into the inventory.

## 2. JSON structures

### 2.1 Inventory

Defined in `agents/appian-inventory/schema/inventory-schema.md` (3.0) with the machine form in `inventory.schema.json` and `field-basis.json`. Pass-file keys (what the agents write; `inv_merge.py` reads them):

| File | Keys | Notes |
|---|---|---|
| `pass0.json` | `sourceRun`, `baseline` | `sourceRun.appCode` required |
| `pass1.json` | `objects` | per object: `id`, `uuid`, `name`, `type`, `subtype` (+ `basis.subtype` if deduced), `purpose` (+ `basis.purpose` and `evidence` if interpreted), `businessCapability`, `status` (computed by merge), `source{origin, appianVersion, versionId}`, `environmentSpecific`. No `confidence`, `assessment`, `containsPII`, `notes`, `outputs`, `source.file/location/mcpCall` |
| `pass2.json` | `dependencies` (with `locationRef`, `occurrences`), `unresolvedReferences` (with `reason`), `systemFunctionUsage`, `entryPoints`, `orphans` | |
| `pass3.json` | `personas`, `capabilities`, `journeys`, `businessRules`, `testInputs` | `testInputs`: `[{covers: "BR-001", precondition: "", input: ""}]`. Business rule: no `testHint`, no `confidence`; `evidence` required |
| `pass3b.json` | `stateModels`, `notStateful`, `testInputs` | `problems[].issueId` names a candidate issue; `basis` required |
| `pass3c.json` | `candidateIssues` (Defect Candidates), `dismissedCandidates`, `testInputs` | one record per instance |
| `pass3d.json` | `executionPatterns` (includes former operations), `testInputs` | `explanation` and `evidence` required |
| `pass3e.json` (optional) | `interfaceFlows`, `couplings`, `externalInterfaces` | `inv_derive.py` leaves a register the agent wrote alone |
| `pass4.json` | `dataModel`, `dbObjects` | no `pii`; DB tables also from MCP `listDatabaseTables` / `listDatabaseTableColumns` |
| `pass5.json` | `externalInterfaces` (integrations merged in: `auth`, `envSpecific`, `locality`), `plugins` | |
| `pass6.json` | `securityMatrix`, `groupUsage` | persona fallback USER/SYSTEM |
| `pass7.json` | `configuration` | operations moved to `executionPatterns` (pass 3d) |
| `pass8.json` | `candidateRisks` | factual, no rating; replaces assessment and risks |
| `pass8b.json` | `testInputs` for what pass 3 to 3d did not cover | |
| `pass9.json` | `candidateIssues` (Open Questions raised by cross-cutting passes) | gate result is written by the validator to `work/quality-gate.json` |

`testInputs` is a pass-file key only (never in `inventory.json`). `inv_derive.py` builds the stored `testBasis` register: for each `covers` id a `testInputs` entry gives `precondition` and `input` (basis `interpreted`); `expectedLegacy` is copied from the statement or description of the covered record; `observe` is generated from the fixed phrase table (per rule type, pattern kind, defect category); transitions, external interfaces, role x action rows, traps and objects (the former observables) are script-built (`basis: derived`). A covered record with no `testInputs` entry gets a templated `input` with `basis: derived` and a line in `work/derive-report.json`.

### 2.2 Registry of Known Issues (`registry/known-issues.json`)

```json
{
  "schemaVersion": "1.0", "project": "<PROJECT>", "generatedAt": "ISO-8601", "lastImportRun": "RUN-...",
  "counters": { "KI": 0, "GR-SIM": 0, "GR-BLK": 0, "GR-CAU": 0, "GR-LNK": 0, "RK": 0 },
  "knownIssues": [ {
    "code": "KI-001", "type": "Open Question|Defect Candidate|Legacy Defect",
    "status": "Open|Investigation with System|Investigation with SME|Closed",
    "blocker": true, "source": "access-denied|missing-property|unclear-source|source-conflict|input-not-provided|external-counterpart-unknown|intent-unknown|scope-undecided|suspicious-behavior",
    "owner": "BusinessOwner|BA|Architect|AppianSME|Ops|Security (or a comma pair)",
    "description": "", "evidence": "",
    "components": [ { "application": "<APP>", "objectId": "OBJ-0001", "specifics": "" } ],
    "resolution": [ { "date": "ISO", "by": "", "text": "" } ],
    "category": "(Defect Candidate and Legacy Defect only; the ten values of the inventory schema)",
    "approval": { "approver": "", "date": "" },
    "origin": { "application": "<APP>", "localId": "Q-A01" },
    "basis": "observed|derived|interpreted", "createdAt": "", "updatedAt": "", "ownedFields": ["type","status","blocker","owner","resolution","approval"]
  } ],
  "groups": [ {
    "code": "GR-SIM-001", "type": "SIM|BLK|CAU|LNK",
    "reasoning": "", "members": [ { "issue": "KI-001", "role": "blocker|blocked|cause|effect (directed types only)" } ],
    "confirmedBy": "", "date": "", "state": "active|closed", "lowestSimilarity": 0.0
  } ],
  "riskRegister": [ {
    "code": "RK-001", "description": "", "evidence": "", "components": [ { "application": "<APP>", "objectId": "" } ],
    "relatedIssues": ["KI-001"], "source": "", "basis": "observed|derived|interpreted",
    "origin": { "application": "<APP>", "localId": "R-A01" }, "state": "active|closed"
  } ],
  "mapping": [ { "application": "<APP>", "localId": "Q-A01", "code": "KI-001" } ],
  "importLog": [ { "ts": "", "runId": "", "application": "<APP>", "allocated": 0, "updated": 0, "unchanged": 0, "closed": 0 } ],
  "decisions": [ { "ts": "", "what": "", "why": "" } ]
}
```

Eleven content fields of a Known Issue: `code, type, status, blocker, source, owner, description, evidence, components, resolution, category`. The rest is bookkeeping. `ownedFields` = fields the registry owns (the import never overwrites them). The import owns `description`, `evidence`, `components`, `source`, `category`, `basis`; `owner` is taken from the inventory at the first import only and is in `ownedFields` from then on (the BA's value is never overwritten). A record closed by the import remembers its earlier status (`statusBeforeClose`) and gets it back when the inventory raises it again. A Legacy Defect has `status: Closed`, `blocker: false`, `approval` set. Group fields and mechanical checks: `agents/shared/known-issue-handling.md` section 8. Closed groups stay (`state: closed`). Codes are never reused.

**Registry workbook** (`known-issues.xlsx`, generated, read-only view): sheets `Issues`, `Groups`, `Membership`, `Issue View`, `Risk Register`, `README`. Specification: `known-issue-handling.md` section 11 plus: `Issues` has the derived columns `Effective blocker`, `Groups`, `Applications`, `Portfolio links`; `Risk Register` lists `riskRegister` (code, description, evidence, components, related issues, source, basis, state) with no rating column; `Issue View` uses `FILTER` (Excel 365/2021) with the `AGGREGATE`/`INDEX` fallback in a second block on the same sheet, both generated (the Excel version is unknown, open point). Basis band over columns that have a basis.

### 2.3 Portfolio Index (`registry/portfolio-index.json`)

```json
{
  "schemaVersion": "1.0", "project": "<PROJECT>", "generatedAt": "", "builtBy": "tools/portfolio_build.py",
  "inputs": [ { "application": "<APP>", "inventory": "apps/<APP>/inventory/inventory.json", "hash": "" } ],
  "applications": [ { "appCode": "<APP>", "name": "", "uuid": "", "appianVersion": "" } ],
  "externalSystems": [ {
    "id": "ES-001", "name": "", "normalizedKey": "", "kind": "connectedSystem|http-endpoint|database|plugin-service|other",
    "usedBy": [ { "application": "<APP>", "objectId": "OBJ-0001", "externalInterface": "EI-001" } ],
    "properties": { "authentication": { "status": "known|UNKNOWN", "value": "", "knownIn": "<APP>" }, "baseUrl": {}, "contract": {}, "owner": {} },
    "matchConfidence": "exact|normalized-name|name-and-type", "confirmed": false, "knownIssues": ["KI-004"]
  } ],
  "sharedAssets": [ {
    "id": "SA-001", "kind": "table|group|constant|folder|document|queue|connectedSystem|integration|plugin|recordType|other",
    "key": "", "normalizedKey": "", "usedBy": [ { "application": "<APP>", "objectId": "" } ],
    "matchConfidence": "exact|normalized-name|name-and-type", "confirmed": false, "knownIssues": []
  } ],
  "edges": [ { "id": "AE-001", "from": { "application": "<APP>", "objectId": "" }, "to": { "application": "<APP>", "objectId": "", "uuid": "" }, "kind": "dependency kind or shares-<kind>", "via": "unresolvedReferences|shared-asset", "matchConfidence": "exact" } ]
}
```

Rules: UUID matches across inventories are `exact`; name matches are candidates (`confirmed: false`) until the coordinator or the BA confirms them (`confirmed: true`, written by the coordinator under the registry lock as `registry/portfolio-confirmations.json`, read by the builder on the next run so confirmations survive a rebuild). The builder never edits an inventory or the registry. `knownIssues` and `portfolio-links.json` are derived from `known-issues.json` `components` (match by application and object id). Workbook `portfolio-index.xlsx`: sheets `Applications`, `External Systems`, `Shared Assets`, `Edges`, `README`.

### 2.4 Candidate ids and the issue map

Inventory ids are temporary (section 3). `inventory/issue-map.json` is written by `ki_import.py` after every import:

```json
{ "application": "<APP>", "importRun": "RUN-...", "generatedAt": "", "inventoryHash": "<sha256 of inventory.json at import>",
  "changedCodes": { "added": ["KI-004"], "updated": ["KI-001"], "closed": [], "reopened": [], "groupsChanged": ["GR-LNK-001"] },
  "issues": { "Q-A01": "KI-001", "LD-A02": "KI-002" }, "risks": { "R-A01": "RK-001" } }
```

`inventoryHash` is how freshness is tested (`ba_project.py fresh`: recorded hash equals the sha256 of `inventory.json` now; no timestamps). `changedCodes` lists the KI codes and group codes the last import changed for this application; the registry `importLog` keeps the same two keys per run, so a reader that missed several imports takes the union since its own last `importRun`. `registry/import-report.json` carries both per application as well.

Story writers, test consumers and the verifier translate temporary ids through this file. A temporary id with no mapping is "not imported yet": stories must not cite it.

### 2.5 `work/sourceManifest.json`

```json
{
  "schemaVersion": "1.0", "application": "<APP>", "appCode": "<APP>", "source": "export|mcp|both", "generatedAt": "",
  "roots": { "export": "relative or absolute dir", "mcp": "relative dir" },
  "objects": {
    "<uuid>": { "id": "OBJ-0001", "name": "", "type": "", "origin": "export|mcp|out-of-package", "appianVersion": "", "versionId": "",
                "files": [ { "path": "content/x.xml", "kind": "export-xml|mcp-raw|sail|ddl|properties|doc", "sha256": "" } ],
                "mcpCalls": [ { "tool": "getInterface", "args": {}, "file": "raw/interface/<uuid>.json" } ] }
  },
  "outOfPackage": [ { "name": "", "path": "", "kind": "" } ]
}
```

Keyed by **uuid** (the parser has no `OBJ-` ids; `inv_merge.py` fills `id` after assigning them). `source.file`/`mcpCall` of the old inventory live here. `inv_evidence_check.py` and the verifiers resolve an object to its files through this file. Paths are relative to the root named in `roots` so the folder can move.

### 2.6 `handoff.json`, `findings.json`, `changeset.json`, `sample.json`

Owners of `handoff.json` keys: `inventory`, `sourceManifest`, `registry`, `portfolioIndex` are written once by the Inventory Coordinator in Phase G6 (after the Portfolio Index and the registry workbook); `stories` by the Story Writer; `verification` by the Verification Coordinator. Each writes atomically and leaves the other keys alone.

```json
// apps/<APP>/handoff.json
{ "schemaVersion": "1.0", "application": "<APP>", "updatedAt": "",
  "inventory": { "path": "inventory/inventory.json", "schemaVersion": "3.0", "hash": "", "counts": { "objects": 0, "businessRules": 0, "stateModels": 0, "candidateIssues": 0, "executionPatterns": 0, "testBasis": 0 } },
  "sourceManifest": { "path": "work/sourceManifest.json" },
  "registry": { "path": "../../registry/known-issues.json", "issueMap": "inventory/issue-map.json", "hash": "" },
  "portfolioIndex": { "path": "../../registry/portfolio-index.json" },
  "stories": { "paths": ["stories/<APP>-stories-capability.md"], "index": "stories/index.json", "counts": { "A": 0, "B": 0, "C": 0, "D": 0 } },
  "verification": { "status": "complete|failed", "passed": true, "path": "verification/<APP>-verification-report.md", "findings": { "high": 0, "medium": 0, "low": 0 } } }

// apps/<APP>/findings.json
{ "schemaVersion": "1.0", "application": "<APP>", "runId": "", "findings": [ {
  "id": "FND-0001", "check": "3.4", "targets": ["BR-001","OBJ-0004"], "severity": "High|Medium|Low",
  "routeTo": "inventory|story-writer|both|ba", "action": "what must change", "evidence": "", "raisedBy": "verifier name or BA",
  "status": "open|applied|rejected", "response": "" } ] }

// apps/<APP>/verification/sample.json (written by the Verification Coordinator, Pass 5)
{ "schemaVersion": "1.0", "application": "<APP>", "runId": "", "seed": "", "confidenceRule": "working rule of section 6.6", "highConfidenceShare": 0.05,
  "priority": [ { "kind": "story|knownIssue", "id": "US-...|KI-...", "reason": "cites an effective blocker|flagged low quality" } ],
  "lowConfidence": [ { "kind": "story", "id": "", "reason": "(a)|(b)|(c)|(d) of section 6.6" } ],
  "highConfidenceSample": [ { "kind": "story", "id": "", "storyType": "A|B|C|D", "reason": "stratified sample" } ] }

// apps/<APP>/changeset.json
{ "schemaVersion": "1.0", "application": "<APP>", "fromRun": "", "toRun": "", "added": [], "modified": [], "removed": [], "groupsChanged": [] }
```
`added/modified/removed` hold ids of any inventory register (OBJ, BR, TB, EP, SM, EI, CP, IF, candidate-issue temporary ids). A finding with no target id is invalid. Unknown extra keys are kept.

### 2.7 `state.json`, `run-log.jsonl`

As in `agents/shared/run-state-and-logging.md` (sections 2 to 4), with these fixed additions: `runId` format `RUN-<YYYYMMDD>-<HHMMSS>-<agent>`; unit ids `<kind>:<ref>` (for example `batch:b3`, `pass:3b`, `import:<APP>`, `story-group:A-05`); `status` values `pending|in_progress|done|failed|blocked|skipped|stale`; `run.lock` content `{runId, host, pid, ts}` with a 30-minute stale limit. `tools/ba_state.py` (NEW) implements it; agents call it instead of hand-writing.

### 2.8 `work/quality-gate.json`

`{ "schemaVersion": "1.0", "writtenBy": "inv_validate.py --write-gate", "ts": "", "passed": true, "checks": [ {"check": "", "passed": true, "evidence": ""} ], "selfCheck": { "items": [ {"n": 1, "passed": true, "counts": {}, "failures": []} ] } }`. Replaces `inventory.qualityGate`. The coordinator copies it unedited into the report.

### 2.9 `project.json`

```json
{ "schemaVersion": "1.0", "project": "<NAME>", "createdAt": "",
  "applications": [ { "appCode": "<APP>", "name": "", "folder": "apps/<APP>",
                      "sources": { "export": "path or null", "mcp": { "site": "url or null" }, "outOfPackage": ["path"] } } ],
  "runOrder": ["inventory", "registry-import", "stories", "verification"],
  "limits": { "maxVerificationLoops": 3, "staleLockMinutes": 30 },
  "excel": { "dynamicArrays": "unknown|yes|no" } }
```

## 3. Id schemes (exact patterns)

| Id | Pattern | Where | Notes |
|---|---|---|---|
| `OBJ-` | `OBJ-[0-9]{4}` | inventory | order from the sorted uuid list |
| `BR-` `TB-` `EP-` `EI-` `IF-` `CP-` | `XX-[0-9]{3,}` | inventory | `TB` entries stored |
| `SM-` / `TR-` | `SM-[0-9]{2,}` / `TR-<sm>-<nn>` | inventory | |
| `CAP-` / `UJ-` / `PER-` | `CAP-[0-9]{2,}` / `UJ-[0-9]{2,}` / `PER-[0-9]{2,}`, `PER-USER`, `PER-SYSTEM` | inventory | |
| `PC-` / `BRC-` / `DFC-` | detector candidate ids | `work/` | unchanged |
| temporary issue | `Q-[A-Z]?[0-9]{2,3}` (Open Question), `LD-[A-Z]?[0-9]{2,3}` (Defect Candidate) | inventory `candidateIssues` | batch-range `Q-A01` or unified `Q-001`; never cited by a story |
| temporary risk | `R-[A-Z]?[0-9]{2,3}` | inventory `candidateRisks` | |
| `KI-` | `KI-[0-9]{3,}` | registry | one counter, never reused |
| group | `GR-(SIM\|BLK\|CAU\|LNK)-[0-9]{3,}` | registry | counter per type, never reused |
| `RK-` | `RK-[0-9]{3,}` | registry | |
| `ES-` / `SA-` / `AE-` | `XX-[0-9]{3,}` | portfolio index | stable across rebuilds when `normalizedKey` is the same: keep a `registry/portfolio-ids.json` map `{normalizedKey: id}` |
| story | `<APP>-US-<A\|B\|C\|D>-<EE>.<SS>` | stories | epic number frozen at creation |
| finding | `FND-[0-9]{4}` | findings.json | per application |
| run | `RUN-<YYYYMMDD>-<HHMMSS>-<agent>` | state, logs | |

## 4. Scripts (`tools/`)

Owner W-tools-existing = CHANGE and REMOVE rows; W-tools-new = NEW rows. KEEP rows are not touched except for the `tools/README.md` table (W-tools-existing updates the README for everything). Each changed script keeps its CLI unless stated.

### 4.1 Existing scripts

| Script | Verdict | Change |
|---|---|---|
| `inv_parse.py` | CHANGE | `sourceManifest.json` per section 2.5 (keyed by uuid, `files[]` with sha256, `versionId` from `<versionUuid>`); detect the Appian version from the export instead of the hard-coded `21.4`; carry `versionId` and roles into `parsed.json`; no other behaviour change |
| `inv_mcp_normalize.py` | CHANGE | same manifest contract; `versionId` kept per object; read `raw/security` (`getObjectSecurity`) into roles; read `listDatabaseTables`/`listDatabaseTableColumns` into `dbTable` objects; `mcpGaps` unchanged |
| `inv_merge_sources.py` | CHANGE | merge the two manifests (export wins for security and structure, MCP for live behaviour, `versionId` from either) |
| `inv_source_detect.py`, `inv_mcp_reduce.py`, `inv_detect_eval.py`, `inv_src.py`, `inv_version_check.py`, `inv_candidates.py`, `inv_brief.py`, `inv_diff.py`, `dump_objects.py`, `pm_summary.py`, `readable.py`, `build_*matrix*.py` (4), `tools/dictionary/` | KEEP | |
| `inv_capture.py` | CHANGE | work/inventory folder layout of section 1.1; pass `--app-code`; add the `getObjectSecurity` call to the plan; call the new manifest |
| `mcp_plan.py` | CHANGE | **always** plan `getObjectSecurity` for every object (N-022; the old "skip known-dead calls" list drops it) and the two database listing calls when MCP is a source |
| `mcp_fetch.py` | CHANGE | allowlist (`docs/mcp/read-only-allowlist.txt`) gains `getObjectSecurity`, `listDatabaseTables`, `listDatabaseTableColumns`, `getAiSkill`, `listAiSkills`, `getPortal`, `listPortals`, `getWebApi`, `listWebApis`; still GET only; no document-content calls |
| `inv_detect.py` | CHANGE (minor) | defect candidates are called "defect candidates" in output; keep `category`; no wording about legacy defects confirmed |
| `inv_log.py` | REMOVE (archived) | one logging system: `ba_state.py` (`run-log.jsonl`, `state.json`); `run.json` stays the human run report, written by the agent |
| `inv_assemble.py` | CHANGE | renumber temporary ids of `candidateIssues` (`Q-`, `LD-`), `candidateRisks` (`R-`), and `testInputs` covers; stop handling `openQuestions`/`legacyDefects` keys |
| `inv_dossier.py`, `inv_dossier_obj.py`, `inv_dossier_cross.py` | CHANGE (check) | drop `confidence`, `assessment`, `testHint`, `containsPII`; cross dossier lists candidate issues instead of defects and questions |
| `inv_check_pass.py` | CHANGE | pass-file contract of section 2.1; reject `assessment`, `confidence`, `testHint`, `openQuestions`, `legacyDefects`; check `candidateIssues` (type/source/category/owner/blocker/components/evidence), `executionPatterns` (`explanation`, `evidence`), `testInputs`; evidence quotes are checked through the manifest |
| `inv_check_cross.py` | CHANGE | same for the cross file (`candidateIssues` with `evidence`, no `impact`/`lookedIn`) |
| `inv_subkind.py` | CHANGE | writes `subtype` (`queryOnly|calculation|decision-like`) and `basis.subtype = interpreted` where deduced; no `subKind` field |
| `inv_subtypes.py` | CHANGE | writes the derived `counts` block (former `parts` plus `ruleInputs`, `fanIn`, `fanOut`, `nodes`); no `(inferred)` suffix, uses `basis.subtype` |
| `inv_merge.py` | CHANGE (large) | emit schema 3.0: no assessment, confidence, containsPII, notes, outputs, `source.file/location/mcpCall`; compute `status` (`active|unreferenced`), `precedents`, `dependents`, `businessRuleIds`, `counts`, `capabilities[].objectIds`, `orphans`, `summary`; `dependencies[].locationRef` + `occurrences` (collapse repeated locations); accept `candidateIssues`, `candidateRisks`, `testInputs` (consumed); reserved keys now `testInputs`, `_note`, `seedRows`; fill `id` into the manifest; `schemaVersion = "3.0"` |
| `inv_derive.py` | CHANGE (large) | no scope decisions, no `metrics.expressionChars`, no `observables`, no `risk`/`note` on couplings; build the stored `testBasis` (section 2.1); merge integrations into `externalInterfaces` (`locality`, `auth`, `envSpecific`); write `work/derive-report.json` |
| `inv_assess.py` | REMOVE (stub) | keep the file name so imports do not break: prints "assessment logic is on hold, see docs/assessment-methodology-for-review.md", writes nothing, exits 0. `inv_merge.py` and `build_report.py` must not import it |
| `inv_fix_sources.py` | REMOVE | obsolete (it writes `source.file`); delete the file and its README row |
| `inv_common.py`, `inv_mech.py` | CHANGE | `recompute_summary` without complexity/disposition/risks; hint split for `needsOptimisticLocking`; security default and edge `locationRef`/`occurrences` |
| `inv_validate.py` | CHANGE (large) | schema 3.0 + `field-basis.json` rules + the cross-checks of `inventory-schema.md`; `CATALOG_TYPES` gains `user`, `testCase`; `--write-gate` writes `work/quality-gate.json` (section 2.8) instead of the inventory; a 2.x file stops with the message "run upgrade_inventory_v3_0.py"; `sourceRun.upgradedFrom` relaxes missing evidence/basis to warnings |
| `inv_evidence_check.py` | CHANGE | CLI `<inventory.json> <manifest.json or source dir>`; resolve files via the manifest; check `evidence` of objects, business rules, execution patterns, candidate issues, candidate risks, state problems |
| `inventory_to_xlsx.py` | CHANGE (large) | `outputs/xlsx-layout.md` 3.0: basis band from `field-basis.json`, sheet list, no PII/assessment/review columns; needs `openpyxl` |
| `build_report.py` | CHANGE | no complexity/disposition/risk/PII; add candidate issues and risks (optional tool) |
| `upgrade_inventory_v2_2.py` | KEEP | historical |

### 4.2 New scripts (all standard library except where noted; each has `--help`; shared helpers in `tools/ba_common.py`)

| Script | Purpose | CLI | Reads | Writes |
|---|---|---|---|---|
| `ba_common.py` | atomic write, sha256, id patterns, JSON IO, lock helper | imported | | |
| `ba_state.py` | run state, lock, log, reconcile, progress (section 2.7) | `init --dir D --agent A [--app APP] [--mode full\|change] [--takeover]`; `plan --dir D --units units.json`; `unit --dir D --id U --status S [--output P] [--input-hash H] [--error-class C --error M]`; `reconcile --dir D`; `log --dir D --unit U --event E [--message M] [--counts JSON]`; `decision --dir D --what W --why Y`; `progress --dir D`; `unlock --dir D`; `hash FILE` | `state.json` | `state.json`, `run-log.jsonl`, `progress.md`, `run.lock` |
| `upgrade_inventory_v3_0.py` | convert a 2.2 inventory to 3.0 (section 7.2 mapping); never modifies the input | `<inventory-2.2.json> <out dir> [--source-root DIR]` | 2.2 inventory | `inventory.json` (3.0, `upgradedFrom: "2.2"`), `target-hints.json` (if hints exist), `work/sourceManifest.json` (best effort from `source.file`), `upgrade-report.json` |
| `ki_import.py` | registry import (`known-issue-handling.md` section 9) | `--project ROOT [--apps A,B] [--dry-run] [--run-id RUN-...] [--force-gate] [--force-close]` | `apps/*/inventory/inventory.json`, `apps/*/work/quality-gate.json` (must say `passed: true`), `project.json`, registry | `registry/known-issues.json`, `import-report.json`, `apps/<APP>/inventory/issue-map.json` (with `inventoryHash`, `changedCodes`); takes or re-enters `registry/run.lock`; idempotent; refuses a failed gate, duplicate or unlisted appCodes, and closing more than 30% of an application's open issues |
| `ki_similarity.py` | candidate SIM sets at 0.80+ (normalized token similarity on `description`, object names and numbers masked) | `--registry known-issues.json [--threshold 0.80] --out registry/group-candidates.json` | registry | candidates with `lowestSimilarity`; confirms nothing |
| `ki_groups.py` | group lifecycle and mechanical checks | `check --registry F`; `add --registry F --type SIM\|BLK\|CAU\|LNK --members KI-1,KI-2[:role] --reasoning T --confirmed-by N`; `add-member --registry F --code GR-... --member KI-n[:role] --confirmed-by N`; `close --registry F --code GR-... --reason T`; `effective-blockers --registry F [--out F]`; `add`, `add-member` and `close` take `--run-id` | registry | registry (atomic, under lock), report on stdout |
| `ki_to_xlsx.py` | registry workbook (section 2.2); `XlsxWriter` for `FILTER`; falls back to `openpyxl` plus helper-row formulas when XlsxWriter is missing | `<known-issues.json> <out.xlsx> [--portfolio-links F] [--fallback-formulas]` | registry | workbook |
| `portfolio_build.py` | Portfolio Index builder (section 2.3) | `--project ROOT [--apps A,B] --out <ROOT>/registry [--run-id RUN-...] [--no-lock]` | all inventories, manifests, registry (for links), `portfolio-confirmations.json` | `portfolio-index.json`, `portfolio-links.json`, `portfolio-ids.json` |
| `ba_project.py` | project helper: S0 gate, handoff keys (G6), verification loop counter, freshness | `init --project P --name N --app APP[:Name] ... [--export APP=PATH] [--mcp APP=URL] [--out-of-package APP=PATH] [--max-loops 3]`; `check --project P`; `handoff --project P [--app A,B]`; `loop --project P --app A [--status \| --reset --reason T]`; `fresh --project P --app A` | `project.json`, inventories, issue maps, registry | `project.json`, `apps/<APP>/handoff.json` (four keys), `apps/<APP>/verification/loop.json` |
| `portfolio_to_xlsx.py` | Portfolio Index workbook (needs `openpyxl`) | `<portfolio-index.json> <out.xlsx>` | index | workbook |
| `build_stack_matrix.py` | generate `agents/verification/stacks/appian/coverage-matrix.json` from `docs/story-coverage-matrices.xlsx` (needs `openpyxl`) | `<xlsx> <out.json>` | workbook | JSON; deterministic |

W-workflow-qa owns `tools/v3_selftest.py` (section 7). All NEW scripts take every path as an argument, name no application, and are safe to run twice.

### 4.3 `tools/README.md`

W-tools-existing rewrites it: table rows for every script above, the new pipeline order (section 8), the pass-file contract (section 2.1), a note on `python -E` for Excel scripts, and the removed scripts. W-tools-new appends its own rows.

## 5. Agent files

### W-inventory-agents

| File | Change |
|---|---|
| `agents/appian-inventory/appian-inventory-coordinator.agent.md` | schema 3.0 everywhere; folder layout of section 1.1; capture: `getObjectSecurity` always, DB table calls; **Pass 8 becomes "risk observations" (`candidateRisks`, no rating) and writes the memo** `<assessment> logic will be added after human review; inform the user when you are running without this logic`; Pass 8b writes `testInputs`; remove disposition/complexity/drivers/scope; no confidence, no PII; `candidateIssues` instead of `openQuestions`/`legacyDefects` (Phase D2, self-check items 2, 5, 6); persona fallback; `ba_state.py` calls; the project-level Phase G calls `ki_import.py`, `ki_similarity.py`, `ki_groups.py`, `ki_to_xlsx.py`, `portfolio_build.py`, `portfolio_to_xlsx.py` (by-hand fallbacks where a script is missing); outputs per section 1.1; the validator writes `work/quality-gate.json` |
| `agents/appian-inventory/appian-inventory.agent.md` (monolith) | same changes in single-agent form |
| `agents/appian-inventory/appian-inventory-analyzer.agent.md`, `-data`, `-security`, `appian-inventory/subagent-brief.md` | pass-file keys of section 2.1; `candidateIssues` with temporary ids, `category`, `basis`, evidence; `testInputs` instead of `testHint`; no confidence, no PII, no risk or impact fields; data: no `pii`; security: personas only from observed groups, USER/SYSTEM fallback, `securityMatrix.basis` |
| `appian-inventory/passes/pass-0-2-*.md`, `pass-3-logic.md`, `pass-4-7-*.md`, `pass-8-9-target-tests-gate.md` | pass contents per section 2.1; remove the assessment rubric (it is in `docs/assessment-methodology-for-review.md`); operations folded into pass 3d; no observables; gate to `quality-gate.json` |
| `appian-inventory/catalogs/equivalence-traps.md`, `outputs/report-structure.md`, `optional/target-hints/README.md` | align terms (no testHint/priority/risk/complexity; `needsOptimisticLocking` in the overlay) |
| `agents/shared/known-issue-handling.md` | remove the "transition until the schema carries `knownIssues`" section; the inventory carries `candidateIssues`; temporary ids; `issue-map.json`; Risk Register and `RK-` codes; `category`; the registry workbook gains `Risk Register`; project folder layout; script names now exist |
| `agents/shared/change-mode.md`, `run-state-and-logging.md` | register names (`candidateIssues`), `groupsChanged`, `ba_state.py` exists (section 6 of the state file becomes "the tool") |
| `agents/CHANGELOG.md` | one entry per worker |

### W-story-verification-agents

| File | Change |
|---|---|
| `agents/user-stories/us-coordinator.agent.md` | read inventory 3.0 and `issue-map.json`/registry (cite only imported `KI-` codes, a group once); sections "Legacy defects" (Legacy Defects only) and "Open questions" (Open Questions and Defect Candidates, labelled by type); persona fallback remark (USER, SYSTEM); coverage rule of section 6.4; no disposition filter, no PII, no complexity, no risk; `<APP>` = `appCode`; folder layout; `ba_state.py` |
| `us-behavior`, `us-data`, `us-integration`, `user-story-prompts.md` | remove PII flags, `testHint`, `risk`, `confidence`, `integrations` register (use `externalInterfaces`), `operations` (use `executionPatterns`), `observables`; couplings without risk; cite `TB-` ids from the stored test basis; bracket format unchanged; type A story gets the "Technical and shared objects" appendix |
| `agents/verification/verification-coordinator.agent.md` and the five verifiers, `stacks/README.md`, `stacks/appian/stack.md` | handoff of section 2.6; inventory 3.0 checks (IV checks: removed fields absent, basis rule, candidate issues, temporary-id mapping, no `KI-` in inventory); coverage rule 6.4; **story-confidence working rule** of section 6.6; cross-application verifier verifies the Portfolio Index of section 2.3 and `portfolio-links.json` |
| `agents/verification/stacks/appian/coverage-matrix.json` | regenerate with `build_stack_matrix.py` (W-tools-new provides the script; if it is not ready, leave the file and note it) |
| `docs/verification-agent-criteria.md` | rename registers; checks 2.1 (coverage), 3.7/3.8/4.4/4.5/5.x (Known Issues), IV1 to IV10 (schema 3.0, basis, candidate issues, mapping); drop PII and assessment checks; add: "no `KI-`/`GR-`/`RK-` in an inventory", "every interpreted record has evidence or basis", "persona fallback has its remark and candidate issue"; recount and state the number of checks honestly |
| `docs/real-app-verification-checklist.md`, `backend_requirements_checklist.md`, `requirements-verification-checklist.md` | add a one-line "superseded by `verification-agent-criteria.md` for V3" header unless they are still referenced; do not rewrite |

### W-workflow-qa
`RUN-SEQUENCE.md`, `README.md`, `tools/v3_selftest.py`, `docs/V3-mini-test-report.md`, `agents/CHANGELOG.md` entry; the final cross-file consistency check (section 7.4).

## 6. Assumptions for the contradictions found (implement these; the user confirms later)

1. **Capabilities (D38).** Kept: `businessCapability`, `capabilities`, `capabilityId`, marked **Interpreted** in `field-basis.json`. Each capability may list optional `anchors` (observed site pages, record types, folders) for a later observed-only replacement. No derived-areas prototype now.
2. **Test basis for non-rule sources.** The model writes `input`/`precondition` (`testInputs`) only for business rules, execution patterns and candidate issues. Entries for state transitions, external interfaces, role x action rows, traps and objects stay script-built (`basis: derived`) from fixed phrase tables.
3. **executionPatterns schema.** Required: `id, kind, objectIds, where, driver, explanation, evidence, basis`. `bound`, `sideEffects`, `termination` are optional and may be `n/a` (the merged operations entries have no loop). `risk`, `testHint`, `confidence` removed.
4. **Coverage rule (replaces the disposition filter).** Every inventory object must either (a) appear in the "Source objects" of at least one story, or (b) be listed in the **Technical and shared objects appendix** of the coverage report `<APP>-coverage-report.md` (written by the Story Writer; type A story links to it) with a reason code: `container` (folder, knowledge center), `security-principal` (group, user), `config-constant`, `shared-asset` (used by stories through its parent), `not-referenced` (`status: unreferenced`; a candidate issue with source `scope-undecided` must exist), `platform-object` (application, translation set, plugin). No story is written for an object that only fits (b).
5. **PII (D40).** Removed completely from schema, xlsx, report, data/security story writers and criteria. No Open Question for data classification.
6. **Story confidence working rule** (verification coordinator Pass 5): a story is **low confidence** if it (a) cites an open Open Question or Defect Candidate, (b) carries a Medium or High finding, (c) cites interpreted content without evidence (a record with `basis: interpreted` and no `evidence`, or an object with `basis.purpose` or `basis.subtype` interpreted and no `evidence`), or (d) had its size label corrected. Otherwise high. The definition itself stays open (plan question 16).
7. **Persona fallback.** `PER-USER` only when no persona data exists in any source; `PER-SYSTEM` whenever automated actors exist. The remark text: "Real persona data was not found in MCP or application files (see <issue>)". One candidate issue per application (`access-denied` if a 403 was seen, otherwise `missing-property`; owner `Security, AppianSME`; blocker false). After import the stories cite its `KI-` code. `securityMatrix` rows name the persona and keep `enforcedBy`; with only generic personas the group-level rows are replaced by one row per object-security level.
8. **Derived data kept (D41).** The expected size saving is mostly lost; accepted. Only removed fields leave the file.

Further assumptions made while writing the contract:
- `sourceRun.appCode` is new and required. `objects[].counts` replaces `parts` and `metrics` (F-010, F-034). `candidateRisks` is a new inventory register so that the Risk Register can be filled (D34). `issue-map.json`, `portfolio-links.json`, `portfolio-ids.json`, `portfolio-confirmations.json` are new support files. Registry import also allocates `RK-` codes. `externalInterfaces.locality` implements the "internal/external flag" of F-079. `unresolvedReferences.reason` codes replace the note (F-049). The aiSkill prompt text is not copied into the inventory (presence and purpose only).

## 7. Mini-test plan (W-workflow-qa runs it; the others run their own unit checks first)

### 7.1 Fixtures (read-only inputs)

| Fixture | Use |
|---|---|
| `testing/ICP/inventory/inventory.json` (2.2, 93 objects) and `testing/OF/inventory/inventory.json` (2.2, 40 objects) | upgraded in a temp copy by `upgrade_inventory_v3_0.py` to give two 3.0 inventories (two "applications" with appCodes `ICP`, `OF`) |
| `testing/exports/ICP/` (the ICP export) | run `inv_source_detect.py`, `inv_parse.py`, `inv_detect.py`, `inv_brief.py`, `inv_candidates.py`, `inv_merge.py --skeleton` and check the 3.0 manifest and skeleton. A full model pass is not run |
| `testing/ICP/fixtures/` | `regenerate.sh` and `build_icp_fixture.py` write 2.2 pass files; W-workflow-qa adds a `README` note that the fixture is 2.2-only, and does **not** rewrite it (open point). The pass-file contract of 3.0 is exercised with a small hand-built `testing/_tmp/pass3.json` |

### 7.2 Upgrade mapping 2.2 to 3.0 (implemented by `upgrade_inventory_v3_0.py`)

`openQuestions` to `candidateIssues` (type Open Question; `question`+`why` to `description`; `lookedIn` to `evidence`, else `evidence` = first object name; `owner`, `blocking` to `blocker`; `source` from keywords else `unclear-source`; `basis: interpreted`); `legacyDefects` to `candidateIssues` (type Defect Candidate; `currentBehavior`+`whySuspicious` to `description`; `location` to `evidence`; `category` kept; `source: suspicious-behavior`); `risks` to `candidateRisks` (description, objectIds to components, no impact, no mitigation); `operations` to `executionPatterns` (new `EP-` ids after the last one; `explanation` = description; `evidence` empty and flagged); `observables` to `testBasis` entries (`covers: [objectId]`, `observe` = description, `basis: derived`); `integrations` merged into `externalInterfaces` by `objectIds`, else added with `locality: external`; `testBasis`: drop `priority`, `derivedFrom`, set `basis` (`derived` unless the entry's `input` equals a rule `testHint`, then `interpreted`); `businessRules[].testHint` to the `input` of its testBasis entry where that is empty; `subKind` to `subtype` if empty; `parts`+`metrics` to `counts`; `status` clamped to the two values (`deprecated|test|broken` to `active` with a report line); `dependencies[].location` to `locationRef` (`SAIL line N` to `line N`; `(+M more locations)` to `occurrences` M+1; else `n/a`); `unresolvedReferences.note` to `reason` (keyword mapping, else `other`); personas: drop `confidence`; stateModels: drop `risk`, `riskReason`, `mermaid` kept, `needsOptimisticLocking` to `target-hints.json`, `problems[].defectId` to `issueId`, add `basis`; executionPatterns: drop `risk`, `testHint`, `confidence`, add `basis`; couplings: drop `risk`, `note`; externalInterfaces: drop `note`, add `locality`; drop `assessment`, `scopeDecision`, `confidence`, `containsPII`, `pii`, `outputs`, `notes` (a `legacy:` note goes to `sourceRun.legacyNotes`), `source.file/location/mcpCall` (used to write `work/sourceManifest.json`), `qualityGate`; recompute `summary`; add `sourceRun.appCode` (argument), `schemaVersion: "3.0"`, `sourceRun.upgradedFrom: "2.2"`. The report lists every dropped value count and every warning. Defect Candidates stay without `KI-` codes.

### 7.3 Test sequence and pass criteria

| # | Test | Pass criteria | Owner of the fix |
|---|---|---|---|
| T1 | `json.load` of `inventory.schema.json`, `field-basis.json`; every field path used in `inventory-schema.md` JSON block is in `field-basis.json` | no missing path | W-workflow-qa reports; step-1 files are fixed by whoever finds the gap |
| T2 | Upgrade ICP and OF (temp copies); `inv_validate.py` on both | exit 0 or only warnings that the report names (missing evidence on upgraded files); no removed field present; counts per type equal the 2.2 file | W-tools-new / W-tools-existing |
| T3 | `inv_subtypes.py`, `inv_derive.py` (idempotent: second run changes nothing), `inv_diff.py` first vs second run | diff empty | W-tools-existing |
| T4 | `inventory_to_xlsx.py` on the upgraded ICP | workbook opens with `openpyxl`; sheet list equals `xlsx-layout.md`; basis band present on every data sheet; no PII/assessment/review column | W-tools-existing |
| T5 | `ba_state.py`: init, plan, unit transitions, crash simulation (kill between `in_progress` and `done`), reconcile, second `init` refused, stale-lock takeover | reconcile marks the unit pending; lock rules hold | W-tools-new |
| T6 | `ki_import.py` over both upgraded inventories (project folder in `testing/_tmp/`): twice | first run allocates `KI-001..N` and `RK-`; second run allocates 0; `issue-map.json` per app; mapping complete; no inventory file changed | W-tools-new |
| T7 | `ki_similarity.py` then `ki_groups.py add` (SIM, BLK with roles, CAU, LNK) and `check`, including a deliberate cycle and a one-member group | the bad cases fail with a message; good groups get `GR-SIM-001` etc.; effective-blocker output correct | W-tools-new |
| T8 | `ki_to_xlsx.py` | sheets `Issues, Groups, Membership, Issue View, Risk Register, README`; the `Issue View` cell with a `KI-` code has a `FILTER` formula (XlsxWriter) and a fallback block; open with `openpyxl` | W-tools-new |
| T9 | `portfolio_build.py` over both inventories, twice | stable ids on the second run; every `unresolvedReferences` entry either becomes an edge or stays listed; name-only matches have `confirmed: false`; `portfolio_to_xlsx.py` opens | W-tools-new |
| T10 | ICP export through `inv_source_detect`, `inv_parse`, `inv_detect`, `inv_brief`, `inv_candidates`, `inv_merge --skeleton` | exit 0; `sourceManifest.json` keyed by uuid with sha256 for every file; skeleton has no removed field | W-tools-existing |
| T11 | `inv_evidence_check.py` on the upgraded ICP with the export root | no crash; findings reported by severity; manifest used | W-tools-existing |
| T12 | Agent files: front matter parses; every `tools/*.py` named in an agent file exists; every `agents/...` path exists; grep for removed terms | zero hits for: `containsPII`, `testHint`, `confidence: confirmed`, `disposition`, `scopeDecision`, `openQuestions`, `legacyDefects`, `qualityGate` (except in change history, the upgrade mapping and the methodology file), `portfolioIssueKey`, `Clarification`, `Known Defect` (as type) | the owning agent worker |
| T13 | `build_stack_matrix.py` output equals the committed `coverage-matrix.json` structure | schema-identical | W-tools-new |
| T14 | Cross-file consistency (7.4) | all items pass | W-workflow-qa |

### 7.4 Cross-file consistency (W-workflow-qa)

Every field name used in an agent file exists in `field-basis.json` or in a registry structure of section 2; every script named in an agent file or in `RUN-SEQUENCE.md` exists with the CLI of section 4; the run sequence's file paths equal section 1.1; counts in `verification-agent-criteria.md` are stated correctly; `docs/V3-open-points.md` lists everything marked "assumption" in the agent files.

## 8. Run sequence (contract for `RUN-SEQUENCE.md`)

Order (the user's instruction): **Inventory, User Stories, RVA**, with the project-level registry step between Inventory and User Stories because stories cite only imported `KI-` codes.

0. **Project init** (human or coordinator): `ba_project.py init` writes `project.json` and the folders, `ba_project.py check` is the gate; `registry/state.json` via `ba_state.py`.
1. **Inventory Agent** per application (parallel allowed; Phases 0 to F). Output `inventory/`, `work/`. Gate: validator exit 0, evidence check without ERROR, and every review of the Inventory Reviewer closed (no open finding).
2. **Project-level Phase G** (once, after all applications in scope are `done`; lock `registry/run.lock`): G1 `ki_import.py`, G2 `ki_similarity.py` + confirmed `ki_groups.py add`, G3 `ki_groups.py check`, G4 `portfolio_build.py` + `portfolio_to_xlsx.py` (writes `portfolio-links.json`), G5 `ki_to_xlsx.py` (needs the links), G6 `ba_project.py handoff` writes the four `handoff.json` keys of every application. `ba_state.py init` prints the `runId`; the scripts of G1 to G5 that take the lock (`ki_import`, `ki_groups add|add-member|close`, `portfolio_build`) inherit it through `--run-id` or `BA_RUN_ID` (lock inheritance). Output `registry/`, per-app `issue-map.json` and `handoff.json`.
3. **Story Writer** per application (needs `issue-map.json` and `ba_project.py fresh` exit 0; reads `registry/known-issues.json` read-only). Output `stories/`.
4. **RVA** per application, then the cross-application pass over the Portfolio Index. Output `verification/`, `findings.json`, `handoff.json.verification`. Gate: no High findings.
5. **Loop** if the gate fails: findings routed to `inventory` go to inventory change mode (`changePlan.json`, `changeset.json`), then Phase G again for the changed applications, then Story Writer change mode, then RVA on the dirty set. Maximum `limits.maxVerificationLoops` (default 3); after that the BA decides.
6. **Manual quality sample** by the BA (low-confidence stories and issues first; later 1 to 10% of high-confidence, stratified by story type and application).
7. **Release** to QA: verified stories, inventories, registry (Known Issues and Risk Register), Portfolio Index.

Every step: `ba_state.py init/plan/unit/reconcile`, resume protocol first, atomic outputs. `RUN-SEQUENCE.md` also states which agent file runs each step, the exact tool commands (with `python -I` vs `python -E`), the artefact each step must find before it starts, and the stop conditions.
