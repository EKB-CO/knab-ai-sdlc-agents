# Reference: improvements to build (ids)

**Improvements to build**

| # | Improvement | Owner (proposed) |
|---|---|---|
| S1 | `slicer` script and agent (extend `conv-planner`) and the `slices.json` schema. First check how the existing conversion kit defines a slice for Appian. | Maintainers, Eduardo |
| S2 | Context-pack generator that writes `scope.md` with a size budget | Maintainers |
| S3 | Script that creates or updates Jira epics, stories and lane sub-tasks from `slices.json`, writes scope and links to Jira one way, writes the keys and `syncedHash` back into the `jira` block, and runs the nightly drift check | Anton, Maintainers |
| S4 | Agreed PR templates (migration block, drafts: [Appian](../../../templates/code-repo/.github/pull_request_template.md), [code to code](../../../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md)) and commit convention, with the required check in each code repo | Maintainers, Java and Angular leads |
| S5 | Bot job in `knab-team-work` that reads merged PRs and updates `migration-map.json` and `object-index.json` | Maintainers |

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| A1 | `catalog.json` generator (script) and schema | Alina |
| A2 | `scope-map.json` schema and one-time agreement process | Anton, Alina, Eduardo |
| A3 | Add UUID and component (entry-point UUID) tagging to the discovery and analyser outputs. Confirm first whether `appian-discovery` already writes UUIDs or only names. | Alina |
| A4 | Add `scope` and `objects` fields to story schema and story writers | Anton |
| A5 | `reconciler` agent and skill, with the layer 1 script | Maintainers |
| A6 | `discrepancies.json` schema and decision log | Maintainers |
| A7 | Reconciliation gate in the QA scenario writer (`appian-qa-*`) | QA |
| A8 | Jira link from discrepancy to the ticket it blocks | Anton |

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| B1 | Add `owningApp`, `usedBy` and version hash to the catalog schema | Alina |
| B2 | `migration-map.schema.json` and the lookup script | Maintainers |
| B3 | Lookup step added to the converter agents (`appian-component-creator`, `appian-interface-converter`, `conv-*-converter`) and to the Java and Angular developer agents | Maintainers, Java and Angular leads |
| B4 | `portfolio/` registry and generated `object-index.json` (extend the existing Portfolio Index and `appian-verify-cross-application`) | Eduardo, Anton |
| B5 | Contract-first publishing for common apps (OpenAPI plus mock) | Eduardo |
| B6 | `external:` marker in the scope map and reconciler handling | Maintainers |
| B7 | Semantic duplicate backstop reporting into `discrepancies.json` | Maintainers |

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| A9 | Coverage matrix script (R2) and scenario tagging with component and UUIDs | QA |
| A10 | Failure-to-discrepancy routing in `appian-qa-failure-analyst` | QA |
| A11 | Parity roll-up per component into `component-status.json` and `status.md` (R4) | QA |
| A12 | Reuse of scenarios for objects owned by a common app | QA, Eduardo |
| A13 | QA lane file and component assignment in `team-sync` (replaces reliance on local locks) | Maintainers |

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| C1 | `team-sync start --lane fix` and the `reopened` status; `team-sync release` / `--reassign` | Maintainers |
| C2 | Gap types, `round`, `origin` and `rootCause` in the discrepancy schema | Maintainers, Anton |
| C3 | `accepted`, `reopened`, `out-of-scope` and `deferred` in the `migration-map` schema; bot reading UAT results | Maintainers |
| C4 | `completeness` script per application (Appian catalog; code-to-code entry-point enumeration) | Maintainers, Alina |
| C5 | Slicer extra roots for active objects that no entry point reaches; scope decisions for `unreferenced` objects | Alina, Eduardo |
| C6 | Promotion rule dev to test in Jenkins and the UAT record | Alen (promotion), QA (UAT record) |
| C7 | Defect classes in `appian-qa-failure-analyst` and the regression-scenario rule | QA |
| C8 | Non-functional parity checklist per application | Eduardo, QA |
