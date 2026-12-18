# Preventing duplicate work: migration map, shared apps, statuses

## Facts versus state

| File | Nature | Content |
|---|---|---|
| `catalog.json` | derived and immutable per export hash | UUID, type, name, `owningApp`, `usedBy: [app_1, app_2]`, object version hash |
| `migration-map.json` | mutable state | UUID -> target artifact, repo, version, contract, ticket, status |

Keeping them apart means a status change never invalidates caches keyed on the catalog hash.

## Lookup before converting (deterministic, not by agents guessing)

```mermaid
flowchart TD
  S["Agent is about to convert object UUID"] --> L{"Look up UUID in migration-map.json"}
  L -- "migrated or verified" --> M1["Do not convert. Generate a dependency on the target contract and cite the target artifact"]
  L -- "in-progress or in-review" --> M2["Do not convert. Add blocked_by link, code against the contract or a mock"]
  L -- "planned in this slice or needs-rework" --> C
  L -- "planned in another slice" --> M2
  L -- "unmapped, owned by another app" --> M3["Do not convert here. Raise a ticket for the owning app"]
  L -- "unmapped, owned by this app" --> C{"team-sync start registers in-progress in migration-map.json (direct push to main)"}
  C -- "push rejected, fresh lookup shows someone registered it first" --> M2
  C -- "pushed" --> M4["Convert, then record target, version and contract in the map"]
  M4 --> W{"Semantic duplicate check (backstop)"}
  W -- "similar logic under a different UUID" --> H["Report as a discrepancy for a human"]
  W -- "none" --> OK["Done"]
```

A semantic duplicate check is a backstop only. It catches a copy of an expression rule with a
different UUID in another app. Report it as a discrepancy. Do not auto-merge.

## Shared applications (an Appian application used by several others)

**The problem.** In Appian, one application ("shared common") often holds objects that several other
applications use. Example: the integration `COMMON_getCustomer` is called by `loan-app` and by `other-app`.
If each application migrated everything it references, this integration would be converted twice, and the
two copies would drift apart.

**The solution in four steps** (the diagram follows the example):

1. The object is **owned by one application**, here `shared-common`. Its catalog entry says `owningApp`.
2. It is **migrated once**, into the `shared-common` module of `appian-backend` and `appian-frontend`. Its
   public API (a Java interface, and an OpenAPI file plus a mock where Angular calls it) is versioned, for
   example `v1.2`.
3. Each consuming application **does not convert it**. It marks it `external: shared-common@v1.2` in its own
   `migration-map.json` and calls it through the contract. Teams can start before the common service is done,
   by coding against the mock.
4. The generated `portfolio/object-index.json` shows every object's owner and status, so any agent can look
   up "is this already migrated, and where" without reading other applications' folders.


- The common app has its own folder in `knab-team-work` and its own module in each of the two Appian code
  repos. It migrates first, or in parallel with a published API and mock, so consumers do not wait.
- Because everything is in one repo, a consumer looks the object up in the generated `object-index.json`.
  What is recorded is the **version of the common service and contract** that an app implements
  (`external: shared-common@v1.2` and `contract.lock`). A bump is an explicit change, which keeps runs
  reproducible. A mismatch with the current contract is tracked as a discrepancy, not enforced
  (see "Contract first" in [Repositories and files](02-repositories-and-files.md)).
- A component in an app's scope map may contain objects owned by common. Mark them
  `external: common@<version>`. The reconciler treats them as dependencies and checks the contract.
  It does not report them as missing from the app's own stories.
- **Version drift:** the same UUID can exist in two apps at different Appian version ids. Record the
  version hash in the map. When a common object changes, `usedBy` gives the impact list.

## Who updates `migration-map.json`

Later agents rely on this file to skip work that is already done, so its status must come from evidence,
not from an agent saying "done". The writers are split by transition:

The bot reacts to **pull request events, not to individual commits**. A branch full of WIP commits proves
nothing, squash merges collapse them anyway, and per-commit updates would flood `main` with bot commits.
Only a merged PR that passed review and the Jenkins gates is evidence.

| Status | Meaning | Writer | Event |
|---|---|---|---|
| `planned` | in a slice, nothing started | slicer, via `team-sync` | slices approved |
| `in-progress` | someone is working on it | the agent starting the work, via `team-sync` | work started (the claim; see [Working in a session](03-working-in-a-session.md)) |
| `in-review` | PR open and ready for review | **CI bot** | PR ready for review |
| `migrated` | merged and gates green | **CI bot** | PR merged with `state: complete` (records target path, version, contract, PR link) |
| `verified` | QA parity passed (R4) on dev | **CI bot** | R4 pass in `component-status.json` |
| `accepted` | UAT passed on test | **CI bot** | UAT sign-off recorded for the component ([After migration](07-after-migration.md)) |
| `needs-rework` | reverted, or parity failed | **CI bot** | revert, or R4 failure linked to the object |
| `reopened` | a Bug or Gap ticket names a `verified` or `accepted` object | `team-sync start --lane fix`, via script | fix work started on a linked ticket |
| `blocked`, `external` | waiting, or owned by another app | agent or reconciler, via script | in a PR |
| `out-of-scope` | will not be migrated: dead, replaced or decommissioned | BA and architect, via PR (reason and approver required) | scope decision, for example on an `unreferenced` object |
| `deferred` | will be migrated in a later round | BA and architect, via PR (`round` required) | scope decision |

A `partial` PR keeps the object at `in-progress`. A PR closed without merging returns the object to
`in-progress` (or `planned` if no one continues).

**For deduplication, only `planned` (in this slice), `needs-rework` and `reopened` allow converting.** Every
other status means "do not convert", so `in-review` already protects an object before its merge. `migrated`,
`verified` and `accepted` are separate because merged code is not yet validated. `verified` closes the
development ticket and `accepted` closes the component.

**Status per target.** An object may need a backend and a frontend part (for example a record type with a
Java entity and an Angular model). Each entry in `targets[]` has its own `lane` and `status`, and the
object lists its `requiredLanes`. The object's status is derived from them: it is `migrated` only when every
required target is. Otherwise Java merging first would mark an object done while Angular has not started.

The `in-progress` entry is registered at the start by `team-sync start`, not by the bot: a bot reacting to a draft PR
comes too late to stop two people starting the same object ([Working in a session](03-working-in-a-session.md)).

A CI rule rejects any human or agent PR that sets `in-review`, `migrated`, `verified` or `needs-rework` by
hand. Only the bot may. This works because every code PR carries an agreed, machine-readable template.

```mermaid
flowchart LR
  PR["Code PR in backend or frontend repo, with migration block"] --> CK{"Required check: block present and valid?"}
  CK -- "no" --> BL["PR cannot merge"]
  CK -- "yes" --> RV["PR ready for review: bot sets in-review"]
  RV --> MG["Merge and Jenkins gates green"]
  MG --> JB["knab-team-work job (scheduled poll), one at a time"]
  JB --> UP["Bot sets target status: complete means migrated, partial stays in-progress"]
  UP --> OB["Object status derived from its required targets"]
  OB --> IX["CI regenerates object-index.json"]
  IX --> LK["Next agent's lookup sees the new status"]
  QA["QA parity R4 pass"] --> VF["Bot sets verified"]
  VF --> IX
```

## Agreed PR template

`.github/pull_request_template.md` in every backend and frontend repo; code-to-code work uses
`.github/PULL_REQUEST_TEMPLATE/code-to-code.md` ([Other sources](04-delivery-flow.md#other-sources-net-and-react)). The PR body
is the source of truth, because squash merges can drop commit trailers.

````markdown
## Ticket
PROJ-123

## Migration
```yaml
migration:
  ticket: PROJ-123
  app: loan-app                   # Appian application = module in appian-backend / appian-frontend
  lane: java                      # java | angular | fix
  round: 1                        # 1 = first migration; 2+ = gap round ([After migration](07-after-migration.md))
  fixes: []                       # Bug or GAP ids this PR closes, for example [GAP-012]
  component: a1b2c3d4-...         # entry-point UUID
  contract: v1.2                  # contract.lock version this PR implements; optional, a mismatch is tracked, never blocks
  objects:
    - uuid: a1b2c3d4-...
      target: src/main/java/com/knab/app/LoanService.java
      state: complete             # complete | partial
    - uuid: e5f6a7b8-...
      target: src/main/java/com/knab/app/LoanRules.java
      state: partial
```

## Notes
What was done, what remains, open questions.
````

**Commit convention** (secondary, for traceability in the code history):

```text
<type>: <short summary>

Refs: PROJ-123
Objects: a1b2c3d4-..., e5f6a7b8-...
```

**Rules**

- A required check in each code repo fails the PR when the migration block is missing, malformed, or names
  a UUID that is not in the `catalog.json` of the app named by `app:`. It also fails when the diff changes the
  module of an app that the block does not name. This needs read access to `knab-team-work` (a read-only
  token or GitHub App).
- `state: complete` for an object's target sets that target `migrated`. `partial` keeps it `in-progress`
  and records what is done.
- The bot job runs one at a time (a concurrency group), so two merges never update the file together. Start
  with a scheduled poll of PR events from the code repos (a delay of a few minutes, harmless because
  `in-review` already blocks conversion). A dispatch event from the code repo is faster but needs a token
  there, so no write token for `knab-team-work` lives in the code repos in the first version.
- Each update links the PR, the target path and the version, so a later agent can cite it as the existing
  implementation.
