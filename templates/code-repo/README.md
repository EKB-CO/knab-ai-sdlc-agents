# Code repo templates (DRAFT for team discussion)

Templates for the backend (Java) and frontend (Angular) repositories of each migrated application.
They support the process in `docs/TEAM_OPERATING_MODEL.md`: the PR carries a machine-readable
`migration` block, and a bot in `knab-team-work` uses it to keep `migration-map.json` current, so that
later agents do not convert the same object twice.

## Files

| File | Copy to | Purpose |
|---|---|---|
| `.github/pull_request_template.md` | `.github/pull_request_template.md` of every repo that receives Appian work | PR body with the `migration` block (object UUIDs) |
| `.github/PULL_REQUEST_TEMPLATE/code-to-code.md` | `.github/PULL_REQUEST_TEMPLATE/` of every repo that receives .NET or React work (select with `?template=code-to-code.md`, or copy over the default in a code-to-code-only repo) | PR body with a `migration` block of unit ids, `lane: qa` for test-only PRs, and a behaviour-parity section |

## Commit convention (secondary, for traceability)

```text
<type>: <short summary>

Refs: PROJ-123
Objects: a1b2c3d4-..., e5f6a7b8-...
```

The PR body is the source of truth, not the commits, because squash merges can drop trailers.

## Code-to-code variant

Differences from the Appian template: `units:` with `unit`, `target`, `state` replaces `objects:` with UUIDs; unit ids
are `<kind>:<name>` (`flow:billing-example`, `shared-library:workflow-runtime`, `endpoint:POST /loans`); `lane`
may be `qa`; the check validates against `slices.json` only (no `catalog.json`; the unit is just the top-level entry point and the agent resolves the files it needs); the PR also
lists proving tests, reproduced quirks (`QK-`) and deviations (`DV-`). Lifecycle, bot and partial/complete rules are
the same as below. The id format is still to be confirmed (see guide section 5.2).

## Rules proposed

1. Every PR has exactly one `migration` block, with the ticket key, lane, component UUID, contract version
   and one entry per migrated object.
2. A required check fails the PR when the block is missing, malformed, or names a UUID that is not in
   the app's `catalog.json` (needs read access to `knab-team-work`).
3. The bot reacts to PR events, not to commits: ready for review sets `in-review`, merge with
   `state: complete` sets the target `migrated`, `partial` keeps it `in-progress`. QA parity (R4) later sets
   `verified`. A revert or failed parity sets `needs-rework`.
4. Status is kept per target (one per lane). An object is `migrated` only when every required lane is.
   Only the bot sets `in-review`, `migrated`, `verified` or `needs-rework`. A PR that sets them by hand in
   `migration-map.json` is rejected.
5. Branch names and PR titles start with the ticket key.
6. Objects owned by another slice or by a shared application are not listed. They are used through their contract.

## Questions for the team

- Is `complete` / `partial` enough, or do we need a third state (for example `needs-review`)?
- One block per PR, or may a PR for one ticket cover several slices?
- Should the frontend PR also list the backend contract objects it consumes?
- Who reviews the check that validates the block, and where does it live (library repo or each code repo)?
- Do we also need a `Refs:` trailer check on commits, or is the PR body enough?
