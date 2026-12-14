# Object type catalog (the checklist Pass 1 walks)

How to use: **walk this table top to bottom.** For each row: enumerate instances by the discriminator, write one batch file `work/pass1-<type>.json`, record the **count even when it is 0**, and capture the fields in "Capture". Anything in the export that matches no row becomes an `unknown` item (never mapped to the nearest type).

**Type registry.** The widest list of object types is the registry `docs/dictionary/type-registry.json` (the source of truth, a union over MCP, export and documentation). The table below is the working checklist and may lag behind it: when the registry has a type that is not in the table, walk it too and use its registry key as `type`. A type seen in a source but in neither place becomes `unknown` with an open question.

Sources, in priority order: the Appian MCP server (primary; its tool list shows which types it can enumerate, see `docs/mcp/`), Appian docs via `docs/appian-reference/design-objects.md`, and export encoding observed in an export of Appian 21.4 via `docs/appian-reference/export-xml-encoding.md`. **The export column is observed, not documented.** Re-check it against any export from another Appian version, and label differences found in older exports as legacy (`sourceRun.legacyNotes`).

Common fields for every object (schema 3.0, see `schema/inventory-schema.md`): id, uuid, name, type, subtype, counts, folder, description, purpose, businessCapability, status (`active` or `unreferenced`, derived), security (role map; MCP runs always call `getObjectSecurity`), `source` (`origin`, `appianVersion`, **`versionId`**: the MCP `versionId` or the export `<versionUuid>`). File paths and MCP calls live in `work/sourceManifest.json`, not in the object. There is no confidence, assessment, scope decision or PII field in 3.0; interpreted content carries a `basis` tag and evidence.

**New or confirmed types (3.0, from the field-decision workbook).** `aiSkill`, `portal`, `tempoReport` and `webApi` are observed in the sample exports (rows below). `aiAgent`, `robotTask` and `robotPool` stay in the catalog with no capture details until a real export contains one (low priority until an application uses them). `dataSource` is not a type: it is an attribute of the data store. Registry aliases `processReport` and `folderProcessModel` map to `report` and `folder`. Sub-objects (record fields, relationships, actions, views, user filters, events, process model nodes) are parts of their object, captured in `details`, never separate inventory rows.

## 1. Object types

| `type` (enum) | Appian object | Find it in the export (observed) | Capture (beyond the common fields) |
|---|---|---|---|
| `application` | Application | `application/` → `application` + `globalIdMap` (associated objects by type) | name, prefix, UUID, description, associated-object list (feeds reconciliation). Objects listed but not exported are **external dependencies** (open question). |
| `interface` | Interface (SAIL) | `content/` → `rule` with `<preferredEditor>interface` | purpose, rule inputs (name, type), local variables, components used, user actions (`saveInto` targets), validations, visibility/editability conditions, group checks, queries, child interfaces, **used as** (start form, task form, record view, site page, report), side effects (`a!writeTo…`, `a!startProcess`, integration calls), loops. Components: `docs/appian-reference/sail-components.md`. |
| `expressionRule` | Expression rule | `content/` → `rule` with `<preferredEditor>legacy` | inputs/outputs, logic in 1–3 sentences, business rules inside, side effects, subtype (formerly `subKind`): `queryOnly` (only queries an entity or record), `calculation`, `decision-like`. *Appian's separate "Query Rule" object is deprecated and has no export encoding of its own; rules named `…QE_…` are expression rules.* |
| `decision` | Decision table | not observed in the reference export: expect a `rule`-family root; **verify** | inputs, outputs, hit policy (names not documented on the Appian page), number of rows, ELSE row. Constants set by the import customization file are **not** applied to decisions. |
| `constant` | Constant | `content/` → `constant` (`typedValue/type/name`, `isEnvironmentSpecific`) | data type, value (mask secrets), **environment specific?**, what it stands for (threshold, status code, group, folder, entity…), whether a process changes it at runtime (Update/Increment Constant). |
| `processModel` | Process model | `processModel/` → `process_model_port/pm` | purpose, trigger, lanes, **nodes by type** (see `pass-3-logic.md` §Process nodes), assignees, deadlines, escalations, exception flows, variables (parameters, hidden), data writes/deletes, integrations, emails, subprocesses, alerts, archiving/deletion, run-as identity, public events. Node types: `docs/appian-reference/process-nodes-and-smart-services.md` + `export-xml-encoding.md` §4. |
| `recordType` | Record type | `recordType/` → `recordType` (`<source xsi:type="a:RecordsReplica">` = synced) | data-access style (synced / unsynced / legacy), source entity, fields, relationships, record views, record actions, related actions, list view, user filters, record-level and field-level security, sync schedule. |
| `cdt` | Data type | `datatype/*.xsd` | fields with types, cardinality, keys, persistence annotations present in the XSD (table, id, generated value, column), nested types, mapped table. CDTs have **no security of their own**. |
| `dataStore` | Data store | `dataStore/` → `dataStore` | data source key, entities → CDT, `autoUpdateSchema`, security. Needs Viewer to read, write or delete through it. |
| `dbTable` | DB table, view, procedure | database script (`*.sql`), not in the export ZIP; **live metadata through MCP** `listDatabaseTables` and `listDatabaseTableColumns` (second source, the only way to see tables without the script; the script and the MCP result are merged, the script wins for keys and indexes, MCP for the live column list) | columns, PK/FK, indexes, source-database-specific types (recorded as found), matching CDT/entity. |
| `integration` | Integration | `content/` → `outboundIntegration` (`integrationType`, `isWrite`) | connected system, method, URL/path (mask secrets), mapping, auth type, error handling, **reads or modifies data**, who calls it. A modifying integration can only run as a smart service. |
| `connectedSystem` | Connected system | `connectedSystem/` → `connectedSystem` (`integrationType`) | type (HTTP, OpenAPI, database, prebuilt, Kafka, plugin template), base URL (mask), auth type, environment-specific values. Secret values are not exported. |
| `webApi` | Web API | **observed** in the SSDM sample export: `webApi/` → `<webApiHaul>` with `versionUuid`, `uuid`, `name`, `description` and an expression (for example a start-process call with a JSON response); MCP `getWebApi`, `listWebApis` | method, endpoint, what it starts or exposes, auth, known consumers. Only POST/PUT/DELETE/PATCH may run smart services. |
| `site` | Site | `site/` → `site` (pages with `visibilityExpr`) | pages, page type (action, interface, record list, Process HQ), target object, **visibility expression** (group checks), navigation. |
| `portal` | Portal | **observed** in the AISCP sample export: `portal/` → `<portalHaul>` with `versionUuid`, `uuid`, `name`, `description`, `published`, `displayName`, `urlStub`, `serviceAccountUser`, navigation and style fields; MCP `getPortal`, `listPortals` | published flag, URL stub, service account (public access matters for security), the pages it exposes, reCAPTCHA, URL-parameter rule inputs. |
| `report` | Process report | `content/` → `report` (`reportData`) | data source (process, task, model), columns, filters, consumers (`a!queryProcessAnalytics`, Execute Process Report). Archived processes are not included. |
| `tempoReport` | Tempo report | **present** in the SSDM sample export: `tempoReport/` (5 files; the encoding is to be read from one file on the first real run, the parser `tools/inv_parse.py` already handles the folder) | interface used, Reports tab vs Tasks tab. |
| `translationSet` | Translation set | `translationSet/` expected (not observed in the reference export) | locales, string count, referenced by `translation!`. |
| `group` | Group | `group/` → `group` (`memberPolicy`, `viewingPolicy`, members, admins) | purpose (persona/role), membership policy, parent/child groups, **where used**: object security, task assignment, UI checks (`a!isUserMemberOfGroup`), alerts. |
| `groupType` | Group type | `groupType/` expected (the reference export uses the custom type) | attributes. |
| `document` | Document | `content/` → `document` (+ binary file) | purpose (template, logo, CSV target), referenced by which objects. Documents managed by record types are not Designer objects and are not deployed. |
| `folder` | Rule folder, document folder, process model folder, knowledge center | `content/` → `rulesFolder`, `folder`, `communityKnowledgeCenter`; `processModelFolder/` | folder kind, parent, security. Process model folders do **not** pass security to models. |
| `feed` | Feed | not observed in the reference export | posting smart services, subscribers. |
| `eventConsumer` | Event consumer | not observed in the reference export | topic, filter, handler action, service account, error handling. |
| `aiSkill` | AI skill | **observed** in the AISCP sample export (11 files): `aiSkill/` → `<aiSkillRemoteHaul>` with `versionUuid`, a `remoteDesignObject` (uuid, name, description) and a JSON content block (`ai_skill_type`, `models[]` with model name, `operation_mode`, `prompt`); MCP `getAiSkill`, `listAiSkills` | kind (`ai_skill_type`), model, operation mode, which nodes call it, external AI dependency. The prompt text is business logic: record that a prompt exists and what it is for; do not copy the full text into the inventory (open point: confirm). |
| `aiAgent` | AI agent | not in any sample export; MCP `getAgent`, `listAgents` | add capture details when a real export contains one. |
| `businessProcess`, `dashboard`, `controlPanel` | Process HQ objects | not observed in the reference export | source record type, deployment. |
| `robotTask`, `robotPool` | RPA | not in any sample export; MCP `getRoboticTask`, `listRoboticTasks` | tasks, pools. Low priority until an application uses RPA. |
| `plugin` | Plug-in | `META-INF/plugins.txt` (3 lines: key, name, version) | functions / smart services / components used and where, replacement decision. |
| `user` | User (account referenced by security, assignment or a smart service) | not exported as a design object; referenced by name or UUID | login kind (person, service account), groups, where referenced. Inventory only users the application itself references, never the whole user base. |
| `testCase` | Expression rule test case, interface test case | MCP `list/get...TestCase`; not observed in the reference export | owner object, inputs, expected output. The application's own test coverage: use it as evidence for a state-machine transition's `testCovered`, not as functional scope. |

`user` and `testCase` are valid types and belong in the validator's type list (`CATALOG_TYPES` in `tools/inv_validate.py`, so the baseline count check covers them). Documents: metadata only, never their text (`getDocumentText` and `getDocumentContent` are not called). Record-level security rules on record types (MCP `securityRules`) are captured when the source carries them; if the export of an older version does not, record the limitation.
| `unknown` | Anything else | any root tag not above | the root tag, the file, a short description; raise an open question. |

## 1a. Subtype and parts (every object carries both)

`subtype` is the **kind** of the object. `parts` are **integer counts of what the object holds inside**. `tools/inv_subtypes.py` computes both from the object's `details` (rerun it after every merge); you review the result, resolve every `UNKNOWN` (open question, owner AppianSME or Architect) and explain what it means. Rules:

- Read the subtype from a field of the export or MCP whenever one exists. If it is deduced from a name or a purpose text, write the value and set `objects[].basis.subtype = "interpreted"` (3.0; this replaces the `(inferred)` suffix). `subKind` no longer exists: for an expression rule the values `queryOnly`, `calculation`, `decision-like` are the subtype.
- A type without kinds gets `n/a`. Never leave the field empty and never guess: `UNKNOWN` plus an open question.
- Parts are counted by the script, never by hand; in 3.0 they are the entries of the derived `objects[].counts` block. Items the parser does not read (for example record type user filters, record-level and field-level security) are **not counted**; say so in `sourceRun.limitations`.
- Where Appian's own pages name the kinds, the source is `docs/appian-reference/design-objects.md` (folder: four kinds; record type: three data-access styles; integration: HTTP, OpenAPI, SQL; connected system types). Everything else is observed in the export.

| `type` | Subtype values (what the script writes) | Read from | Parts counted |
|---|---|---|---|
| `folder` | rule folder, document folder, process model folder, knowledge center | root tag: `rulesFolder`, `folder`, `processModelFolder`, `communityKnowledgeCenter` | none (contents are separate objects) |
| `integration` | `HTTP`, `plugin` (SQL / OpenAPI when the export shows them) + `· reads data` / `· modifies data` | `integrationType`, `isWrite` | none |
| `connectedSystem` | `HTTP`, `plugin: <template>`, database, OpenAPI, prebuilt, Kafka | `integrationType` | none |
| `recordType` | `synced` (script); `unsynced`, `legacy`: the agent sets them (the script writes `UNKNOWN` when the sync info does not show a replica) | `<source xsi:type>`: `RecordsReplica` = synced | fields, relationships, views, record actions, related actions |
| `processModel` | `scheduled, unattended`, `attended (has user tasks)`, `unattended (no user tasks)` | start-node timer, user tasks | nodes (events, gateways, user tasks, script tasks, smart services, integration calls, subprocesses, other), flows, lanes, variables, parameters, timers, assignee groups |
| `site` | `n/a` | none | pages, split by page type (interface, record list, action, other) |
| `portal` | `n/a` (script yields `UNKNOWN`: agent sets it) | none | pages (agent counts; not observed in the reference export) |
| `dataStore` | `n/a` | none | entities |
| `cdt` | `table-mapped`, `process-only` | mapped table present | fields |
| `group` | `<policy> membership` (closed, open, ...) | `memberPolicy` | subgroups |
| `interface` | usage role: `site page`, `start form`, `task form`, `record view`, `child component`, `other use`, `not referenced` | `usedAs` (Appian has no interface subtypes; this is the observed role) | rule inputs |
| `expressionRule` | `queryOnly`, `calculation`, `decision-like` (`basis.subtype = interpreted` when the agent classified it from the purpose) | the script's rule scan, else the agent | rule inputs |
| `constant` | the constant's data type (`string`, `Group`, `DataStoreEntity`, ...) | `typedValue/type/name` | none |
| `document` | `image PNG` etc. (`basis.subtype = interpreted`) | name suffix | none |
| `report` | `task report`, `process model report`, `process report` (`basis.subtype = interpreted`) | purpose / `reportData` | none |
| `dbTable` | `table`, `view`, `procedure` | SQL script | columns (agent) |
| `application`, `plugin`, `user`, `other` | `n/a` | none | none |
| every other type (`webApi`, `decision`, `translationSet`, `aiSkill`, ...) | the script writes `UNKNOWN`; **the agent sets it** from the "Capture" column (web API: methods; decision: hit policy; AI skill: kind; event consumer: topic) | per type | the agent counts the parts named in "Capture" |

## 2. Out-of-package artifacts (inventory them too)

`*.properties` import customization file (record **where** secrets sit, never their values), database scripts, plug-in list, deployment guide, Admin Console settings if provided. If a file cannot be read, list it as an open question.

## 3. Reconciliation (Pass 0)

Three sources must agree, or every difference is listed:
1. the object list in `META-INF/export.log` (`Success (N):`),
2. a script's file scan of the export folders,
3. the `application` object's associated-objects list (`globalIdMap`).

Typical differences: folders, documents and knowledge centers that the log counts differently; associated objects that were never exported (external dependencies); objects with another prefix inside the app (copies or cross-app dependencies).
