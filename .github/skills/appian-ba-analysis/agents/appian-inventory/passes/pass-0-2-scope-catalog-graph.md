# Passes 0–2: scope, catalog, dependency graph

Read this file before Pass 0. Also read `catalogs/object-types.md` (the type walk) and `docs/appian-reference/export-xml-encoding.md` (how the export encodes objects). Look up other reference entries only when you meet them.

**Division of labor.** Scripts produce counts, the UUID → name index, the dependency graph and orphans. You review them, explain them and fill the semantic fields. Never count by hand.

## Pass 0: scope and baseline counts

1. Identify the application(s): name, prefix, Appian version (MCP version info; for an export `META-INF/MANIFEST.MF`), export date, UUID, description. Set `sourceRun.appCode` (the `<APP>` of ids and file names, from `project.json`). If several sources of different age exist, record each version; `source.appianVersion` is set per object in Pass 1 (mixed versions inside one application are expected).
2. Build the **expected object list** from the authoritative listing: the MCP application contents first (primary source); where MCP cannot list a type, use the export (`export.log` + file scan + the application's associated-objects list) and record the gap. Count by type. Only read-only MCP tools are allowed (agent rule 13).
3. **Reconcile the three sources** (see `object-types.md` §3). List each difference with a resolution. Associated objects that were not exported go to `unresolvedReferences` (with a `reason`) and a candidate issue.
4. List out-of-package artifacts (`object-types.md` §2).
5. Write `work/run.json` (input file hashes, Appian version, agent version, passes done, guides read) and `work/pass0.json` with `sourceRun` and a `baseline` section: counts per type. The final inventory must match, or explain every difference. The assessment memo goes into `sourceRun.limitations` ("assessment logic will be added after human review; running without this logic").

## Pass 1: object catalog

**Walk `catalogs/object-types.md` one type at a time**, in batches of 15-30 objects (smaller for process models, which carry more logic):
1. Enumerate instances of the type by its discriminator (the script gives the list).
2. For each object capture the common fields plus the type's "Capture" column. A short purpose (1–3 sentences), inputs/outputs, and the business rules it contains as short register entries. Never paste full SAIL code.
3. Write `work/pass1-<type>.json` and update `progress.md` (type, count done/total, remaining).
3a. **Subtype and counts.** After merging the batches, run `tools/inv_subtypes.py <inventory.json>`. It writes `subtype` (the kind of each object) and the derived `counts` block (what it holds inside: pages, fields, nodes, rule inputs, fan-in, fan-out) from `details` and the graph. Review the result against `catalogs/object-types.md` §1a: set every `UNKNOWN` (or raise a candidate issue with an owner); a subtype you deduced carries `basis.subtype = "interpreted"`. If something is not readable from the package (for example record type user filters), say so in `sourceRun.limitations`.
4. A type with zero instances is recorded as `0`. That proves it was checked.
5. Anything matching no catalog row is an `unknown` item with a candidate issue.

Also capture for every object: security (role map with groups; MCP runs always call `getObjectSecurity`, the export wins for roles when both exist; unreadable roles leave `security` empty and raise a candidate issue), and `source` with `origin`, `appianVersion` and `versionId`. **`status` is derived by script** (`active` or `unreferenced`: nobody references the object and it is not an entry point); you do not write it, and for every `unreferenced` object the Coordinator raises a candidate issue with source `scope-undecided`. There is no scope decision, disposition or complexity field: the inventory documents the application as it is. Raw file paths and MCP calls are recorded in `work/sourceManifest.json` by the parser scripts, not in the inventory.

**Provenance and source priority (per object).** Set `source.origin` (`mcp` | `export` | `out-of-package`), `source.appianVersion` and `source.versionId` (MCP `versionId` or the export `<versionUuid>`). Read each fact from MCP first. A fact that exists only in export files is taken from the export; when two exports differ, the **more recently produced or updated application's behavior wins** and the older one's difference is **kept and labelled legacy**: add a string to `sourceRun.legacyNotes` (prefixed `legacy: OBJ-0001:` when it concerns one object). Never discard an older-version specific; the client's real applications may be old. If MCP and export disagree, record both, trust MCP for the live behavior, and raise a candidate issue (source `source-conflict`) when the difference could change behavior.

Mask secrets (`***MASKED***`) and record their location. Resolve every reference to object name + type (rule 4). Unresolved ones are listed explicitly (shared/common apps, system objects, other environments).

If several applications share objects, inventory the in-scope app fully and list shared objects as external dependencies with their source app name.

## Pass 2: dependency graph

- Record every reference as a `dependencies` edge (`from`, `to`, `kind`, `locationRef`, `occurrences`). **`locationRef` is a plain reference** (`line 246`, `node: Send email`, or `n/a`) with the number of `occurrences`; never a code fragment. `precedents` and `dependents` are the two ends of the same edges and are **derived by script**; you do not write them.
- Classify each edge: `calls-rule`, `uses-constant`, `uses-type`, `queries-entity`, `writes-entity`, `deletes-entity`, `calls-integration`, `uses-connected-system`, `starts-process`, `subprocess`, `task-form`, `start-form`, `record-action`, `site-page`, `assigned-to-group`, `security-group`, `alert-group`, `uses-document`, `uses-plugin`, `uses-db-object`, `other` (keep `other` rare and explain it).
- Separate **Appian system functions** (`SYSTEM_SYSRULES_*`, `a!*`, `fn!*`): do not add them to the graph, but count usage per function. Plugin functions/components/smart services are graph nodes (type `plugin`).
- Find **entry points** (start forms, site pages, record actions, scheduled processes, Web APIs, email triggers, **links and buttons that start a process**, event consumers) and **orphans** (objects not reachable from any entry point). Orphans are listed as they are; whether they are still needed is a candidate issue (source `scope-undecided`), not a decision of yours.
- Dependency layers (topological levels) come from the script graph when needed; you do not compute them by hand.
- Cycles in the dependency graph (not in process flow, see 3d) are listed as findings.
