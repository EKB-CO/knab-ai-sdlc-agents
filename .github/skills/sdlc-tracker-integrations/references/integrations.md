# Integration mapping

| System | Project-owned facts to record |
|---|---|
| Jira | Work-item types/statuses, acceptance/solution/question fields, ownership and allowed transitions |
| Confluence | Space/page identifiers, artifact versions, publication permissions and approved templates |
| GitHub | Repository/base/HEAD, PR linking, review/protection, check contexts and publisher identity |
| Actions/Jenkins | Approved dispatch target/parameters, run IDs, status mapping, retry/timeout/reconciliation |

The reference pack uses `DEFAULT_TRACKER`, tracker-specific prompts, SCM adapters,
`.dmtools/config.js` mappings and `sm_*_triggered`/approval labels. These are
inspection pointers, not mandatory states or proof of Dart/Java tool parity.
Use supported tracker/SCM abstraction rather than hardcoding GitHub calls where
the task must remain vendor-independent.

Verify field visibility and auth against actual tool schemas. Jira statuses
may differ from reference `Backlog`, `In Review` or `In Rework`; adapt project
queries/transitions, do not force a new workflow. Confluence content is a
versioned artifact source, not guaranteed URL expansion inside `cliPrompts`.
Fetch only needed approved content through supported integration and stage it
with provenance. Keep secrets in CI credential management.

Each transition needs current state/version, eligibility, lock/idempotency key,
validated outputs, accountable authority and release/recovery behavior.
Check active runs before clearing a stale lock; missing material answers return
structured needs-input with artifact/version/resume identity.

GitHub issue labels can coordinate a reference loop, but GitHub Issues is not
required. A label is not independent review or protected merge authority.
Jenkins checks must identify the exact PR HEAD; never merge on stale head/base.
Adding Jenkins trigger tools does not establish dispatch/state reconciliation.
ADO/GitLab capabilities are optional project needs, not mandatory integrations;
verify their provider-specific gaps rather than inventing GitHub-equivalent checks.
