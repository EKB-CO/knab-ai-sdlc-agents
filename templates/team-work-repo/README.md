# knab-team-work: example files (DRAFT for team discussion)

Small, consistent examples for the files described in `docs/TEAM_OPERATING_MODEL.md`. They are drafts to
discuss, not final schemas. All files use one fictional application (`loan-app`) and one shared application
(`shared-common`), and the same object UUIDs, so you can follow one object across files.

Follow `a1b2c3d4-0001-4000-8000-000000000005` (rule `LOAN_calculateEligibility`) through:
catalog, scope-map, slices (owned by slice SL-loan-app-001 = Jira PROJ-101, external in SL-loan-app-002 = PROJ-102), migration-map (migrated), and
discrepancies (DSC-0001 concerns the constant it uses).

## Files

| Example file | What it is | Who writes it | Design section |
|---|---|---|---|
| `portfolio/apps.json` | index of all applications and their code repos | maintainers and the architect, by PR | 3 |
| `portfolio/object-index.json` | cross-app lookup: UUID to owning app, status, target | **CI, generated** | 3, 7 |
| `apps/loan-app/_app/catalog.json` | every Appian object: UUID, type, name, owner app, usedBy, version hash, dependencies | **script, generated** from the export | 6, 7 |
| `apps/loan-app/_app/scope-map.json` | components keyed by entry-point UUID, with their object UUIDs and externals | script proposes; Anton, Alina, Eduardo approve | 6 |
| `apps/loan-app/_app/slices.json` | ticket-sized slices: stable slice id, owned objects, externals, waves, rounds, size, Jira keys (story, lane sub-tasks, related bugs and gaps) | slicer (id, scope); Jira script S3 (`jira` block); Eduardo and Anton approve | 5.1 |
| `apps/loan-app/_app/migration-map.json` | migration status per object, with targets and PR links | slicer (`planned`), `team-sync` (`in-progress`), **CI bot** (`migrated`) | 7 |
| `apps/loan-app/_app/reconciliation/discrepancies.json` | single log of discrepancies for R1 to R4 | agents through one script | 6, 8 |
| `apps/loan-app/_app/reconciliation/component-status.json` | state of R1 to R4 per component | **CI, generated** | 8 |
| `.../R1-discovery-vs-stories/coverage.json` | deterministic coverage of discovery vs stories | script | 6 |
| `.../R2-stories-vs-scenarios/coverage-matrix.json` | story to object to scenario to last result | script | 8 |
| `apps/loan-app/PROJ-101/lanes/java.md` | one lane's state for a ticket (front matter plus summary) | `team-sync finish` | 3 |
| `apps/loan-app/PROJ-101/handoffs/ba-to-qa-001.json` | handoff manifest at a stage boundary | `team-sync finish` | 4 |
| `../code-repo/.team-work.json` | in each code repo: where the team-work repo and app folder are | maintainers, once per repo | 3 |
| `../code-repo/contract.lock` | the contract version a code repo implements | architect and lanes, by PR | 3 |
| `../code-repo/.github/pull_request_template.md` | PR body with the machine-readable `migration` block (Appian, object UUIDs) | maintainers, once per repo | 7 |
| `../code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md` | same, code-to-code variant (unit ids, `lane: qa`, parity section) | maintainers, once per repo | 5.2, 7 |

## Reading rules

- **Generated files** (`catalog.json`, `object-index.json`, `component-status.json`, `status.md`) are never
  edited by hand. CI or a script rewrites them.
- **UUIDs are the key.** Everything cites Appian object UUIDs. A component is identified by the UUID of its
  entry point.
- **Hashes** (`sha256:...`) are shortened placeholders in these examples.
- `$comment` keys explain each file. Real files may keep or drop them, to be agreed.

## Open questions for the team

- Are the field names right, and is anything missing for your role?
- Should `migration-map.json` keep `externalRef` entries, or only the owner app's own map?
- One `discrepancies.json` per app (as here), or one per component?
- Do we want JSON Schemas (`*.schema.json`) next to the examples, to validate in CI?
