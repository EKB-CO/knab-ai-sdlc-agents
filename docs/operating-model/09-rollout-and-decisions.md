# Rollout, savings and decisions

## Token and speed savings

| Technique | Effect |
|---|---|
| Role profiles ([Roles and profiles](01-roles-and-profiles.md)) | fewer agent and skill descriptions loaded per session |
| Tiered context (`status.md`, summary, details) | the agent reads only what its ticket needs |
| Hash-keyed ledgers and change mode | finished units are reused; only changed inputs are redone |
| Deterministic layer first (catalog, coverage, lookup) | most comparison and dedup work costs no tokens |
| Handoff packets (manifest plus one-page summary) | the next role does not re-derive context |
| Model tiering | cheaper model for extraction and inventory passes, stronger model for architecture and review |
| Decisions as files, not transcripts | knowledge survives across people and machines |

## Rollout plan

| Step | Deliverable | Needs |
|---|---|---|
| 1 | `catalog.json` generator, schemas for scope map, migration map and discrepancy | A1, A2, A6, B1, B2 |
| 2 | `knab-team-work` repo from a template, `team-sync` skill (start check, publish, Jira comment), ticket and lane templates, CI validator and generator, CODEOWNERS, `.team-work.json` for code repos | [Repositories and files](02-repositories-and-files.md), [Working in a session](03-working-in-a-session.md) |
| 3 | `reconciler` agent, tested on a small Appian sample | A3 to A5 |
| 3b | Slicing: slicer, `slices.json`, context packs, Jira creation from slices, commit conventions | S1 to S5 |
| 4 | `portfolio/` registry, `object-index.json` and lookup step in converter agents | B3 to B7 |
| 4b | QA reconciliation: coverage matrix, failure routing, parity roll-up, QA lane assignment | A9 to A13 |
| 5 | Role profiles in the install scripts (done: `.github/profiles/`, `-Profile` / `--profile`) | [Roles and profiles](01-roles-and-profiles.md) |
| 5b | Fix lane, Gap records, extra statuses, completeness check, UAT recording | C1 to C8 ([After migration](07-after-migration.md)) |
| 5c | Jira setup: issue types, labels, components, link types | [Jira setup](08-jira.md) |
| 6 | Pilot on one application, then retrospective | all |

The ids (A1, S3, C4, ...) are defined in [Improvements to build](reference/improvement-ids.md); the work per person
is in [BACKLOG.md](../BACKLOG.md).

## Phasing and staffing

Start with Appian only, then add a code-to-code stream, then decide how to split people. Build only what the current
phase needs; do by hand what is not built yet.

| Phase | Work | Target | Tooling needed | Done by hand |
|---|---|---|---|---|
| 1 | One small Appian application, all roles | about 2 weeks | catalog and scope map (A1, A2), `knab-team-work` repo and ticket folders, lane files, Appian PR template, reconciler layer 1, role profiles | `team-sync`, status files, slicing review, QA coverage matrix |
| 2 | In parallel: one Appian application (M size) and one .NET REST API module | time-boxed after phase 1 | phase 1 tooling plus `team-sync` start/finish, slicer (S1), CI generator for status and `migration-map.json`; for .NET the [code-to-code PR template](../../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md), unit ids and the `net-to-java-migration` skill config | `object-index.json` (not needed for one project per source) |
| 3 | Split resources across all streams (more Appian, more .NET, React) | after the phase 2 retrospective | decided from phase 1 and 2 measurements | |

- **Phase 1 is the pilot.** It tests the whole Appian chain on a small application: discovery and BA analysis,
  reconciliation, slicing, Java and Angular PRs, QA parity. Anything that blocks the pilot is fixed first.
- **Phase 2 shows whether the two streams interfere.** Different people work on different sources, so they share no
  code; what can clash is people and review capacity (same Java and Angular engineers, architect and QA). Record who
  worked on which stream and how often someone had to switch.
- **Measure in phases 1 and 2** so phase 3 is a decision from numbers: elapsed days per stage, hours waiting for a
  human gate, tokens or agent runs per ticket, rework after QA parity, number of discrepancies, idle time per role.
- **Phase 3 inputs.** Per role: load per stream, which stage is the bottleneck, and whether a person can follow one
  project from start to end (preferred, it avoids lost context). React projects need the Angular engineers for the
  frontend and Java or Node expertise for the backend; decide that split only after phase 2.

What a simulated .NET to Java run showed is in [First test run gaps](reference/test-run-gaps.md).

## Decisions needed from the team

1. ~~One `knab-team-work` repo for all applications?~~ **Decided: yes.** No client rule requires separation, and the
   client does not need the repo after migration (archive or delete it then).
2. Does `appian-discovery` already write object UUIDs, or only names?
3. Who is the single allocator for `KI-` and `RK-` codes: CI or the BA owner?
4. Who signs off the scope map: Eduardo alone, or Eduardo plus Anton and Alina?
5. Is GitHub confirmed for client artifacts, or do client rules require Azure DevOps or SharePoint?
6. Can the conversion run state (`.conversion/<slice>/`) be pointed at the ticket folder in `knab-team-work`?
7. How is the contract versioned and recorded: tags in `knab-team-work`, or a published package?
8. ~~Can a CI bot write generated files to `main`?~~ **Decided: yes**, because the repo holds no migrated code. Limit
   the bot to the generated paths.
9. **Decided: phased start.** Phase 1 is one small Appian application (about 2 weeks). Phase 2 is one M-size Appian
   application plus one .NET REST API module in parallel. Resources are split after phase 2 (see
   [Phasing and staffing](#phasing-and-staffing)).
10. Which .NET REST API module is the phase 2 candidate, and who owns it (a Java engineer, with the architect for the
    contract)?
11. **Decided: one Java repo and one Angular repo for all Appian applications**, one module per application.
    Non-Appian sources get their own repos.
12. **Decided: source applications are frozen.** No source releases during the migration, so no source-change process
    is needed. An emergency change in a source app is raised as a Gap.
13. **Decided: `knab-team-work` is kept** after the migration for bug fixing and gap rounds.
14. **Decided: environments are dev, test and prod.** Test is UAT, and client acceptance happens there.
15. **Decided: backups** are Mindia for Eduardo, Ievgen for Alina and Aykui for Anton.
16. Jira: is the project company-managed or team-managed, and who has Jira admin rights? This decides what can be set
    up ([Jira setup](08-jira.md)).
17. How is a unit id written for .NET and React, and which separator avoids invalid file names
    ([Other sources](04-delivery-flow.md#other-sources-net-and-react))?
