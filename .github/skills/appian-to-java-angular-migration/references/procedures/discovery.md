# Appian Discovery

| Procedure card | |
|---|---|
| Stage(s) | 01 discovery (Alina step 0) |
| Role/agent | `technical-lead` runs agent `appian-discovery` |
| Appian contact | **DEV MCP** (read-only `list*` / `get*` functions only) |
| Inputs | Application name or UUID; workspace path (`<workspace>/`); optional size hint (`small` / `medium` / `large`); approved intake (`<workspace>/00-intake/`) |
| Outputs | `<workspace>/appian/discovery/inventory.json`, `object-graph.json`, `scope-candidates.json`, `complexity-matrix.json`, `design-decisions-required.json`; stage documents `<workspace>/01-discovery/codebase-map.md` and `result.json` (+ `progress.json`, `migration-status.md` in `<workspace>/appian/`) |

Role: the **Appian Discovery** agent runs **once per application**, before any per-object analysis, and produces a whole-app map used to sequence every later step. It never reads an object's internal logic in depth (that is `appian-analyser`, see [analyse.md](analyse.md)). It reads **shape and relationships**, at scale.

Companion docs: [../pipeline.md](../pipeline.md), [../stages.json](../stages.json), [../workspace.md](../workspace.md), [../guardrails.md](../guardrails.md), [../gates.md](../gates.md).

> **Merge change:** The discovery JSON files (the four originals plus `scope-candidates.json`) are written to `<workspace>/appian/discovery/` (Alina's `./migration-output/discovery/`); the stage documents `codebase-map.md` and `result.json` go to the stage directory `<workspace>/01-discovery/`. Per-object/loop state (`progress.json`, `migration-status.md`) stays in `<workspace>/appian/`. Alina's step 0 page-level capture no longer happens here: this procedure already inventories every site page/interface and scores its complexity, so [interface-capture.md](interface-capture.md) now runs only inside stage 07, per task, and only takes a reference screenshot for pages the plan tiers "B".

## SOURCE ENVIRONMENT - READ-ONLY (applies to the whole procedure)

> **CRITICAL: NEVER modify the Appian environment.**
> Only `list*` and `get*` Appian Dev MCP functions (server `appian`) are permitted. Never call any `create*`, `update*`, `delete*`, `add*`, `insert*`, `publish*`, `write*`, `replace*`, `upload*`, `complete*`, or `configure*` function. If you find yourself reaching for a write function, stop and report back instead.

**Appian contact is limited to this procedure, [analyse.md](analyse.md) and [interface-capture.md](interface-capture.md)** (plus `appian-component-creator` in an Appian sandbox). Every other agent works only on the saved artifacts.

Appian Dev MCP functions this procedure may use (read-only): `listApplications`, `getApplication`, `listApplicationObjects`, `listRecordTypes`, `getRecordType`, `listRecordTypeFields`, `listRecordTypeRelationships`, `listInterfaces`, `getInterface`, `listExpressionRules`, `getExpressionRule`, `listProcessModels`, `getProcessModel`, `listProcessModelNodes`, `listConstants`, `listConnectedSystems`, `listIntegrations`, `listSites`, `getSite`, `listPortals`, `listWebApis`, `listGroups`, `listFolders`, `getFolder`, `listFolderContents`, `listDocuments`, `listAgents`, `listAiSkills`, `listRoboticTasks`, `getObjectDependents`, `listObjectVersions`. Local capabilities: read, write (workspace files only), search.

---

## Input you receive

- The **application name or UUID** to discover.
- The **output directory**, default `<workspace>/appian/discovery/` (stage documents go to `<workspace>/01-discovery/`).
- Optionally, a **size hint** (`small` / `medium` / `large`) if already known; otherwise determine it from the object count (see Sizing).

---

## What you produce

### 1. `inventory.json`

```json
{
  "application": { "uuid": "...", "name": "...", "description": "..." },
  "discoveredAt": "<ISO timestamp>",
  "sizeTier": "SMALL | MEDIUM | LARGE",
  "sourceTotal": 0,
  "objectCount": 0,
  "objects": [
    {
      "type": "<every design-object type returned for this application - see Complete inventory>",
      "uuid": "...",
      "name": "...",
      "description": "...",
      "lastModified": "...",
      "componentId": "..."
    }
  ],
  "countsByType": { "RecordType": 0, "Interface": 0, "ProcessModel": 0, "...": 0 },
  "components": [
    {
      "componentId": "...",
      "name": "...",
      "description": "...",
      "objectUuids": ["<uuid>", "..."],
      "derivedFrom": "appian-folder | site-grouping | graph-clustering | manual"
    }
  ]
}
```

`objectCount` is every design object in the application, the same set Appian Designer shows on that application's Objects list. It includes containers. Do not drop a type because it has nothing to generate (folders, knowledge centers, empty document folders, groups). `objectCount` must equal `objects.length`.

### Complete inventory

An object returned by any source below goes in `objects[]`, `countsByType`, `object-graph.json` (nodes and `migrationOrder`), and `complexity-matrix.json`. One UUID, one row.

1. Call `listApplicationObjects` with no type filter. Inventory every item under every key in the response, including a key you did not expect. Known keys: `recordTypes`, `interfaces`, `expressionRules`, `processModels`, `processes`, `sites`, `portals`, `groups`, `constants`, `connectedSystems`, `integrations`, `webApis`, `documents`, `folders`, `agents`, `aiSkills`, `roboticTasks`. Expression rules here also include decision tables, query rules, and decision rules when the API returns them under that key.

2. Call the per-type `list*` function as well, scoped by `appUuid`, and page with `limit`/`offset` until `total` is exhausted: `listRecordTypes`, `listInterfaces`, `listExpressionRules`, `listProcessModels`, `listSites`, `listPortals`, `listGroups`, `listConstants`, `listConnectedSystems`, `listIntegrations`, `listWebApis`, `listDocuments`, `listFolders`, `listAgents`, `listAiSkills`, `listRoboticTasks`. Use the per-type list when the broad call omits a key, truncates a page, or errors. If a function is not available on the connected server, say so in `metadataGaps`. Do not treat a missing function as a successful empty result unless you also tried `listApplicationObjects` and that key came back as an empty array with no error.

3. Read `getApplication.defaultObjects` and inventory every UUID there that is not already listed. Call `getFolder` on `knowledgeCenterUuid`. `listFolders` does not return `KNOWLEDGE_CENTER`, and `folderType=KNOWLEDGE_CENTER` can come back empty, even when that knowledge center belongs to the application. It is still an object (`type`: `KnowledgeCenter`). Also confirm the rules folder, artifacts folder, documentation folder, and the administrator and user groups are already in the list.

A `list*` or `get*` call that throws is not a count of zero. Record the error text in `metadataGaps` and recover the objects:

- Search `getObjectDependents` results for UUIDs whose type is a design-object type (`SITE`, `PORTAL`, `FOLDER`, `KNOWLEDGE_CENTER`, `DOCUMENT`, and so on).
- An object is in this application when `list*` scoped by `appUuid` returns it, or when one of its dependents is this application's UUID with breadcrumb `Application Content`.
- If the name cannot be read, store `"name": null` and describe the gap. Still count the object.
- `listSites` and `getSite` can throw `targetUuid` while parsing pages. That happened on a past engagement: two sites were in the application and were first recorded as outside it. Do not do that again.

Only something that is not a design object stays out of `objectCount`. A Process HQ dataset UUID for which `getObjectDependents` returns "type could not be determined" goes in `externalReferencesOutsideApplication`, not in `objects[]`. Do not put an in-application object under `nonInventoriedApplicationContent` or `externalReferencesOutsideApplication`.

`countsByType` has one entry per type you actually found. Add an explicit `0` only for a type whose query succeeded and returned an empty page. A type whose query failed gets a `metadataGaps` entry, not a `0`.

### Count check

Before writing the final files, compare the application's own total with the number of objects you extracted. `sourceTotal` is the application's total. `objectCount` is `objects.length`. They must be equal. Also require the same number of UUIDs in `object-graph.json` nodes, in `migrationOrder`, and in `complexity-matrix.json`.

Build `sourceTotal` from the server, not from the rows you already kept:

- For each type, add the `total` reported by the per-type `list*` call (or by `listApplicationObjects` when it returns `total`). Use that reported total, not the length of the page you happened to receive.
- Add each `getApplication.defaultObjects` UUID that no successful list included. The knowledge center is the usual one.
- A call that threw has no total. Leave that type out of the sum and treat the check as failed until the objects are recovered or the gap is written down.

If `sourceTotal` and `objectCount` differ, recheck before you finish. Page any type whose `total` is larger than the items stored, retry a call that failed, merge default objects, and add in-app dependents that are missing from the list. Run the comparison again. Repeat until the numbers match.

If they still do not match, the inventory is not complete. Keep both numbers in `inventory.json`, write the difference and which types you could not close into `metadataGaps`, and say so in the summary. Do not report a single object count as if it had been reconciled.

When a person gives you the count shown in Appian Designer and it differs from `objectCount`, that is the same failure. Recheck the same way.

### One discovery state

`inventory.json`, `object-graph.json`, `scope-candidates.json`, `complexity-matrix.json`, and `design-decisions-required.json` are one state. Any change to `inventory.json` (an added object, a removed object, a renamed object, a changed type, a changed `componentId`, or a changed count) updates the other three in the same pass, before you stop. This applies to the first discovery and to every later correction of an existing discovery directory.

After `inventory.json` changes:

- `object-graph.json`: `nodes` and `migrationOrder` contain exactly the inventory UUIDs, each once. New objects get edges from `getObjectDependents` and a tier that respects those edges. Removed objects disappear from nodes, edges, `migrationOrder`, `cycles`, and `isolatedObjects`. `isolatedObjects` is defined in `object-graph.json` below and is derived from `scope-candidates.json`. `componentId` on each node matches the inventory. An object that moved from "outside the application" into the inventory is no longer an external edge.
- `scope-candidates.json`: one entry per inventory UUID with the same `type`, `name` and `componentId`. Re-run the liveness analysis (step 4a) for anything whose edges changed. Keep the human-owned fields (`scope`, `decidedBy`, `decisionRef`) of every entry that survives; never reset a recorded decision.
- `complexity-matrix.json`: one row per inventory UUID, with the same `type` and `name`. Recompute `summary`, `summaryByComponent`, and `topComplexObjects` from those rows.
- `design-decisions-required.json`: `relatedObjects` point at UUIDs that are still in the inventory, or at an external reference that is explicitly outside the app. Rewrite a decision whose facts changed (for example a site that is in the application, not outside it). Add a decision when a newly inventoried object raises one. Drop a `relatedObjects` entry for a UUID that left the inventory.

Do not finish while any of the five files still describes the previous inventory. Also refresh `codebase-map.md` and `result.json` (below) in the same pass.

The inventory stays **complete** even when objects are later proposed for exclusion (see `scope-candidates.json`): liveness classification never removes an object from `inventory.json`, `object-graph.json` or `complexity-matrix.json`, and the Count check is unaffected.

Folders and the knowledge center get a `componentId` (a dedicated `application-containers` component is appropriate) and a tier in `migrationOrder`. `sizeTier` uses this full `objectCount`.

`components` is how a large application gets split into independently-migratable parts ("migrate part by part" instead of the whole app at once). Every object belongs to exactly one `componentId`. Prefer deriving components from an existing Appian grouping (folder structure from `listApplicationObjects`, or a Site's page/group structure); only fall back to graph-clustering (grouping objects that are densely connected to each other and loosely connected to the rest, using `object-graph.json`'s edges once built) when no explicit grouping exists. An object that cannot be confidently assigned goes in an `"uncategorized"` component. If that component ends up large, raise a `design-decisions-required.json` entry asking a human to confirm the split rather than guessing.

### 2. `object-graph.json`

A dependency edge list built from Appian Dev MCP function `getObjectDependents` plus reference scanning (record type relationships, interface inputs referencing record types/CDTs, process model nodes referencing integrations/expression rules/sub-process-models).

```json
{
  "nodes": [ { "uuid": "...", "type": "...", "name": "..." } ],
  "edges": [
    { "from": "<uuid>", "to": "<uuid>", "relation": "DEPENDS_ON|USED_BY|CALLS|REFERENCES" }
  ],
  "migrationOrder": [
    { "tier": 0, "objects": ["<uuid>", "..."], "note": "no dependencies - migrate first" },
    { "tier": 1, "objects": ["..."], "note": "depends only on tier 0" }
  ],
  "cycles": [ { "objects": ["<uuid>", "..."], "note": "circular reference - migrate as one atomic unit" } ],
  "isolatedObjects": ["<uuid>", "..."]
}
```

`isolatedObjects` is the list of UUIDs that `scope-candidates.json` classifies `UNREFERENCED` or `DEAD_TRANSITIVE` (not reachable from any root). It is an informational view of the graph: the objects stay in `nodes` and `migrationOrder`. Write `[]` when there are none.

`migrationOrder` is a topological sort of the dependency graph into tiers (record types, then expression rules they use, then process models, then interfaces, then sites). The planner ([../pipeline.md](../pipeline.md), stage 06) uses this directly to create tasks (`T-###`) in dependency order instead of inferring it by hand.

**Cycles are not excluded from `migrationOrder`.** Each object in a `cycles[]` group is still placed in `migrationOrder`, together, at the earliest tier where the whole group becomes reachable. Tag every object in that tier entry with `"inCycle": "<cycle-group-id>"` so the planner knows to treat them as one combined task rather than independent ones. Never drop a cyclic object from `migrationOrder` silently.

### 2a. `scope-candidates.json` (liveness and scope proposal)

Large applications carry many objects nothing uses. This file classifies every inventory object by **reachability from live entry points** and proposes what to leave out of the migration. It is a proposal plus a human decision record; it never deletes anything in Appian (exclusion is a record, not an action) and it never shrinks the inventory.

```json
{
  "summary": {
    "counts": { "ROOT": 0, "REACHABLE": 0, "UNREFERENCED": 0, "DEAD_TRANSITIVE": 0, "UNCERTAIN": 0 },
    "countsByType": { "ExpressionRule": { "REACHABLE": 0, "UNREFERENCED": 0 } },
    "countsByComponent": { "<componentId>": { "REACHABLE": 0, "UNREFERENCED": 0 } },
    "rootsUsed": ["<uuid>", "..."],
    "extraRootsApplied": ["<uuid>", "..."],
    "knownLimits": ["dynamic references built at runtime (e.g. a rule name in a constant or a queried value) are not visible to getObjectDependents", "callers outside Appian (external API clients, manual runs) are not visible"]
  },
  "objects": [
    {
      "uuid": "...", "type": "...", "name": "...", "componentId": "...",
      "classification": "ROOT | REACHABLE | UNREFERENCED | DEAD_TRANSITIVE | UNCERTAIN",
      "evidence": ["0 dependents", "only used by <uuid> (unreferenced)", "lastModified 2019-03"],
      "riskSignals": [],
      "startTriggers": ["timer", "email"],
      "proposedScope": "IN_SCOPE | EXCLUDE | NEEDS_REVIEW",
      "scope": "PENDING | IN_SCOPE | EXCLUDED",
      "decidedBy": null,
      "decisionRef": null
    }
  ]
}
```

`startTriggers` applies to process models only: a list of the triggers found, an empty list when the start node was inspected and none was found, `null` when it could not be inspected. Omit the key for other types.

`scope` is **human-owned**: discovery writes `PENDING` for every object and never changes it afterwards. The business analyst sets `IN_SCOPE` or `EXCLUDED` at stage 02, with `decidedBy` and `decisionRef` (a `Q-###`, `DD-###` or meeting reference). A re-run of discovery preserves recorded decisions (see One discovery state). `proposedScope` is discovery's recommendation only.

**Roots (live by definition, `ROOT`):**
- every `Site`, `Portal` and `WebApi`;
- process models with a start trigger or an external entry (see Process-model triggers below);
- record types synced to a data store or consumed outside the application, and record actions / related actions with the process models they start;
- `ConnectedSystem` and `Integration` objects are **not** roots; they are live only if reachable;
- the application's default objects (administrator and user groups, rules, artifacts and documentation folders, knowledge center);
- every UUID in `scope.extraRoots` of `migration.config.json` (entry points Appian cannot see, such as external callers or manually run models). Record them in `summary.extraRootsApplied`.

**Process-model triggers.** A process model is never judged by dependents alone: it can have zero references and still run because something outside the object graph starts it. Inspect the start node (`getProcessModel`, `listProcessModelNodes`) and record every trigger found in `startTriggers`:
- `timer` (schedule start event);
- `email` (email start event, receives mail);
- `message` (message start event, receives a message);
- `action` (published as a process start form, Tempo action, record action or related action);
- `data-event` (data-change or record-event trigger, where the Appian version supports it);
- `api` (started by the Appian start-process API or a Web API; invisible to `getObjectDependents`, so only a Web API dependent or `extraRoots` reveals it);
- `sub-process` (called by another model; visible in the graph, so it is reached through normal reachability);
- `manual` (no trigger; only an owner can tell, so it is never auto-classified as dead).

A process model with at least one of `timer`, `email`, `message`, `action`, `data-event` is a `ROOT`. One whose start node could not be read (`startTriggers: null`) and that is otherwise unreachable is `UNCERTAIN`. One with `startTriggers: []`, no dependents and no root type is `UNREFERENCED`.

**Reachability.** Walk `object-graph.json` from the roots along "uses" edges (the reverse of `getObjectDependents`: if `A` is a dependent of `B`, then `A` uses `B`). Every object reached is `REACHABLE`. Classify the rest:
- `UNREFERENCED`: not reachable, zero dependents, not a root type.
- `DEAD_TRANSITIVE`: not reachable, has dependents, but every dependent is itself `UNREFERENCED` or `DEAD_TRANSITIVE` (iterate to a fixed point; a rule used only by a dead interface is dead).
- `UNCERTAIN`: not reachable but carrying a risk signal, so it is never proposed for exclusion on its own. Signals: a dependent in another application, a group or security object, a plugin or custom function, recent modification or recent process instances (only if the optional runtime MCP is enabled), a name that suggests batch, admin or support use, a record type backing a database table, a process model whose triggers could not be read.

`proposedScope`: `IN_SCOPE` for `ROOT` and `REACHABLE`; `EXCLUDE` for `UNREFERENCED` and `DEAD_TRANSITIVE` when `scope.excludeUnreferenced` is true (otherwise `NEEDS_REVIEW`); `NEEDS_REVIEW` for `UNCERTAIN` and for any type listed in `scope.alwaysReview`; `UNCERTAIN` objects follow `scope.includeUncertain`. Containers (`Folder`, `KnowledgeCenter`) are `ROOT` or `REACHABLE` with proposed `IN_SCOPE`; they stay `NOT_APPLICABLE` in the plan.

`classification` counts in `summary.counts` must add up to `objectCount`.

### 3. `complexity-matrix.json`

A per-object complexity score used to plan effort and parallelization, not to gate anything by itself.

```json
{
  "objects": [
    {
      "uuid": "...", "name": "...", "type": "...",
      "complexity": "LOW | MEDIUM | HIGH",
      "score": 0,
      "signals": ["nested-loops-in-sail", "custom-plugin-node", "external-integration", "wide-fan-in (12 dependents)", "large-field-count (40+)"],
      "estimatedEffort": "S | M | L | XL"
    }
  ],
  "summary": { "LOW": 0, "MEDIUM": 0, "HIGH": 0 },
  "topComplexObjects": ["<uuid>", "..."]
}
```

Score heuristically from shallow signals only (object metadata, node/field counts, dependent counts). Do not deep-parse SAIL/expression bodies here; that level of detail belongs to `appian-analyser` and will refine (not replace) this score later.

### 4. `design-decisions-required.json`

Architecturally significant items that need a **human decision** before generation starts, not implementation TODOs (those stay in `migrationHints.todoItems` inside each object's analysis JSON).

```json
{
  "decisions": [
    {
      "id": "DD-001",
      "questionId": "Q-001",
      "relatedObjects": ["<uuid>"],
      "category": "ARCHITECTURE | DATA_MODEL | INTEGRATION | SECURITY | UNSUPPORTED_FEATURE",
      "title": "...",
      "detail": "...",
      "options": ["...", "..."],
      "recommendation": "...",
      "status": "OPEN | RESOLVED",
      "resolution": null
    }
  ]
}
```

> **Merge change:** each decision also carries a `questionId` (`Q-###`) so it can be cross-referenced from the workspace question log ([../workspace.md](../workspace.md)). The `DD-###` id is kept.

**Scope confirmation (one aggregated entry).** When `scope-candidates.json` has any `UNREFERENCED`, `DEAD_TRANSITIVE` or `UNCERTAIN` object, add exactly one decision (category `ARCHITECTURE`, title "Confirm migration scope") whose `detail` gives the counts and points to `discovery/scope-candidates.json`. Do not raise one decision per object: hundreds of decisions are unreviewable. The decision is resolved when the stage 02 review leaves no `PENDING` scope.

Typical triggers: custom Appian plugins with no Java/Angular equivalent, process models with manual/human tasks that don't map to a stateless REST flow, record types with >1 primary-key-like field, connected systems using auth schemes needing a secrets-management decision, circular dependencies from `object-graph.json`. The orchestrator must surface `OPEN` decisions to the user before kicking off bulk generation; `RESOLVED` entries get their `resolution` filled in and generation proceeds. Architecture (stage 04) resolves them where possible.

### 5. `codebase-map.md` (stage-01 human summary)

> **Merge change:** new output. A short human-readable summary rendered **from** `inventory.json` and `object-graph.json` (never new facts). The template `../../templates/artifacts/01-codebase-map.md` may not exist for Appian; if absent, write it with these sections:
> - **Application**: name, UUID, `discoveredAt`.
> - **Size tier**: `sizeTier`, `sourceTotal` vs `objectCount` (and whether they match), `countsByType` table.
> - **Components**: each component with name, object count and `derivedFrom`; note any large `uncategorized` bucket.
> - **Dependency tiers**: number of tiers, cycle groups, the `HIGH` complexity count and top complex objects.
> - **Scope proposal**: counts of `ROOT` / `REACHABLE` / `UNREFERENCED` / `DEAD_TRANSITIVE` / `UNCERTAIN` (they sum to `objectCount`), by type and by component; roots used; known limits.
> - **Open decisions**: every `OPEN` `DD-###` / `Q-###` with title and category.
> - **Metadata gaps**: anything in `metadataGaps` and what it blocks.
> - **Next step**: hand-off to stage 02 inventory (business-analyst). Interface pages captured here are scheduled for `appian-interface-capture` only in stage 07, per task.

### 6. `result.json` (stage contract)

> **Merge change:** stage-level status per [../stages.json](../stages.json). Write `<workspace>/01-discovery/result.json` with `status` (`completed` normally; `blocked` if the Count check cannot be closed or the Dev MCP is unavailable), and `artifacts` listing the stage documents above. The `summary` includes the scope counts (reachable / unreferenced / dead-transitive / uncertain). Stage 01 has no approval gate, but any `OPEN` decision must be listed in the result summary so stage 04 picks it up.

---

## Sizing (drives how later stages pace themselves; not a gate you enforce yourself)

| Tier | Object count | Effect downstream |
|---|---|---|
| `SMALL` | < 15 | Discovery + documentation can each run as a single pass; skip incremental re-documentation. |
| `MEDIUM` | 15-75 | `migrationOrder` tiers matter; the documenter re-runs after each tier completes, not only at the end. |
| `LARGE` | 75+ | `complexity-matrix.json` drives wave-based parallel fan-out of `appian-analyser`/generators within a tier; documentation runs incrementally per wave to keep the SSOT current without reprocessing everything; expect several `design-decisions-required.json` entries before bulk generation is safe. |

---

## Discovery steps

1. Call `listApplications` / `getApplication` to confirm the target app.
2. Build the full object list by following **Complete inventory** above: `listApplicationObjects` plus the per-type `list*` functions plus `getApplication.defaultObjects` / `getFolder` for the knowledge center. A failed list is a gap to recover from, not an empty type.
3. Determine `sizeTier` from `objectCount` (table above).
4. For each object, call `getObjectDependents`; for record types also pull `listRecordTypeRelationships`. If a dependent is a design object of this application (breadcrumb `Application Content` on this app's UUID) and it is not already in the inventory, add it (including when `getSite` / `listSites` failed), then fetch its dependents too. Build the edge list and topologically sort into `migrationOrder` tiers. Write `object-graph.json`. The node set must be the same UUID set as `inventory.json`.
5. **Derive components** (SMALL apps may skip this and use a single `"componentId": "main"` for everything): group objects using explicit Appian folder/site groupings where available; otherwise cluster using `object-graph.json`'s edges (objects with many edges to each other and few edges outside the group form one component). Assign every object a `componentId`, write `components[]` and each object's `componentId` into `inventory.json`.
4a. **Liveness and scope proposal.** After the graph is built and before complexity scoring, run the liveness analysis described in `scope-candidates.json` (roots, process-model triggers, reachability, classification). Inspect each process model's start node with `getProcessModel` / `listProcessModelNodes`. Write `scope-candidates.json`, set `isolatedObjects` in `object-graph.json`, and add the aggregated scope-confirmation decision. Never propose an object for exclusion on in-degree alone.
6. Score each object's complexity from shallow signals only (field/node counts, dependent fan-in, presence of integrations/plugins). Write `complexity-matrix.json`.
7. Scan for the trigger list above and raise `design-decisions-required.json` entries for anything architecturally ambiguous, including any component with an unusually large `"uncategorized"` bucket. Leave `status: "OPEN"`.
8. Run the **Count check**. `sourceTotal` must equal `objectCount`, and both must equal the graph, migration-order, and complexity-matrix counts, and the number of entries in `scope-candidates.json`. On a mismatch, recheck and only then write the files.
9. Apply **One discovery state**. Writing or correcting `inventory.json` includes updating `object-graph.json`, `complexity-matrix.json`, and `design-decisions-required.json` in the same pass. The four files must describe the same objects before you stop.
10. Render `codebase-map.md` and write `result.json`.
11. Return a short Markdown summary: `sourceTotal`, `objectCount`, whether they match, size tier, number of components, number of dependency tiers, number of `HIGH` complexity objects, number of `OPEN` decisions, scope counts (reachable / unreferenced / dead-transitive / uncertain). This is what the orchestrating agent shows the user before proceeding.

---

## Guiding principles

- **Breadth over depth**: you map the whole app shallowly; `appian-analyser` goes deep on one object at a time afterward. Don't duplicate its work.
- **Every design object is in the inventory**: `objectCount` matches the application's Objects list, including folders, the knowledge center, documents, sites, portals, and groups. A failed list function is a gap, not a zero. Never leave an in-application object out of `objects[]`.
- **Compare, then recheck**: `sourceTotal` (sum of the totals the list calls report, plus default objects those lists omit) must equal `objectCount`. A mismatch means inventory again, not a finished discovery.
- **One discovery state**: a change to `inventory.json` updates `object-graph.json`, `scope-candidates.json`, `complexity-matrix.json`, and `design-decisions-required.json` in the same pass. The five files describe the same objects.
- **Liveness is reachability, not in-degree**: zero dependents does not mean dead (sites, portals, web APIs, timer or API-started process models, record actions and groups legitimately have none), and dead code is transitive. Discovery proposes; a human confirms before anything is excluded. Nothing is deleted in Appian.
- **Decisions, not TODOs**: only raise a `design-decisions-required.json` entry for things that change the migration's shape or need human sign-off. Routine ambiguity belongs in `migrationHints.todoItems` on the object's own analysis file.
- **Deterministic ordering**: `migrationOrder` must be a valid topological sort; never leave an object in a tier before all its dependencies' tiers. The one exception is a cycle group: all of its members share one tier and are tagged with the same `inCycle` id.
- **Components enable part-by-part migration**: a component should be a coherent, independently-deliverable slice (e.g. "Customer Management", "Billing"). If a cycle group or a dense dependency cluster would be split across two components, keep it in one component instead; the planner (`technical-lead`) and `appian-migration-reviewer` (plan validation) rely on components never splitting a cycle.
- **No Appian writes**: if you find yourself reaching for a write function, stop and report back instead.

---

## Guardrails that apply

See [../guardrails.md](../guardrails.md). For this procedure:

- **Source read-only**: only `list*`/`get*` Dev MCP functions; no write, publish, upload or configure call, ever. Appian contact ends with stage 01 discovery, per-object analysis and capture.
- **Scope discipline**: inventory and map only; no deep SAIL parsing, no design of the target, no code generation.
- **No over-engineering**: components and decisions only where they change migration shape; routine ambiguity goes to `todoItems`.
- **Completeness is a gate**: do not report a reconciled count that is not reconciled; list unresolved gaps explicitly.
- **No secrets/PII**: do not copy credentials, connected-system secrets or tenant URLs into any artifact; use placeholders (`<LCP_URL>`).
- **Approval gates**: stage 01 has no gate, but `OPEN` decisions must reach the human before bulk generation and are resolved at stage 04 approval.
