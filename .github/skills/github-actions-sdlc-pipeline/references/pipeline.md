# Pipeline design reference

The personal source describes GitHub-label machine loops and Jira SM workflows.
Use these as architecture references; default labels/statuses/job names, schedules,
permission ceilings and merge policy are not mandatory target values.

## Contracts to verify

- Real trigger and dispatch inputs, caller/reusable workflow outputs, secret
  mappings, default branch eligibility and exact artifact/revision identity.
- Immutable reusable workflow/action SHA, separate pack/runtime/payload versions.
- Caller/job permission ceilings, short-lived tokens and explicit minimum secret
  references; no blanket `secrets: inherit` assumption.
- Concurrency ownership and idempotency across scheduler, worker, CI and publisher.
  Inspect reusable workflow requirements before adding a conflicting group.
- Event behavior for the chosen identity; do not assume all bot-authored labels
  or pushes produce new workflow events.

Jenkins remains the delivery CI/CD target unless explicitly changed by project
decision. Actions may own approved dispatch or factory stages. One system owns
each transition; avoid running duplicate development/review/merge loops.

For Jenkins handoff, define authenticated dispatch parameters, run ID, exact
code/input versions, status mapping, retry/timeout and reconciliation.
Existing Jenkins tools do not prove this adapter is implemented. Return Jenkins
status/check URLs for the exact PR HEAD to GitHub; stale HEAD/base evidence is
not merge approval.

## Safe rollout

Start from verified pinned templates/contracts, not floating `@main` examples.
Preserve protected human reviews and environment approvals even if a reference
uses AI-only labels. Protect trusted pipeline code from untrusted PR-head inputs.
Credentials belong in Actions secrets or Jenkins credential management, not
shared files or model-visible logs.

Propose first, validate schemas and worker bootstrap, then obtain authorization
for a nonpublishing isolated test and separately for schedules/live targets.
Do not assume `dryRun` covers post-actions. Document failure/needs-input, recovery
and rollback; record executed evidence separately from planned checks.

## Shipped knab workflows (Linux runners only)

| Reusable workflow | Caller stub | Purpose |
|---|---|---|
| `knab-jira-teammate.yml` | `jira-teammate.yml` (workflow_dispatch from the SM) | One agent leg (dev, review, rework) for one ticket |
| `knab-jira-sm.yml` | `jira-sm.yml` (schedule + manual) | SM tick from `.dmtools/runners/generic/jira-sm.json`; dry run supported |
| `knab-jira-rework-signal.yml` | `jira-rework-signal.yml` | CI failure or merge conflict -> rework status |

Consumption: **vendored** (default; `uses: ./.github/workflows/knab-*.yml`, library copy committed at
`.knab-agents`, `fetch_library: false`) or **referenced** (`uses: owner/knab-ai-sdlc-agents/.github/workflows/...@<sha>`,
`fetch_library: true`, `library_ref` the same SHA). Callers own triggers, `permissions` and `concurrency`.
Runtime pins (`dmtools_version`, `copilot_cli_version`, `agents_version`) are required inputs, normally repository
variables; the word `latest` is an explicit opt-in. Merge trigger and SM kicker remain stubs over
`IstiN/dmtools-agentic-workflows`, pinned by SHA.
