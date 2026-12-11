# Patterns and safeguards

| Pattern | Use when | Required safeguard |
|---|---|---|
| Sequential | Next stage consumes approved previous output | Versioned exit contract and accountable transition owner |
| Router/dispatcher | Task type determines relevant worker | Deterministic eligibility and verified target config |
| Fan-out/fan-in | Independent items can run separately | Bounded concurrency, isolated writes, join checks for every required output |
| Reviewer/rework | Implementation needs independent critique | Independent context/permissions, exact revision, repeat-finding and no-progress guards |
| Hierarchical | Epic/story decomposition has real dependencies | Traceability and bounded work-item creation with approval |
| Human-in-the-loop | Material decisions or risk need authority | Structured question, artifact/version/resume key, no stale approvals |
| Watchdog | Lost events or stuck runs need reconciliation | Level-triggered state check, idempotency, scoped recovery and audit |

Reference SM rules, label names, workflow inputs and fa subagent semantics are
implementation-specific. Inspect pinned `dmtools-agents` rule/config sources and
selected provider before promising exact parameters. Do not add fa or another
platform merely to reproduce a reference pattern.

The outer lifecycle should re-derive state deterministically from current facts.
LLM decomposition inside a task does not authorize publishing or stage advancement.
Each transition needs a lock, guaranteed controlled release and stale-lock
recovery that first checks active runs. Two writers cannot own the same branch/
files concurrently.

A useful flow: requirements -> architecture -> approved plan -> scoped developer
slice -> deterministic CI -> independent review -> rework if needed -> protected
merge/handover. Project policy determines which human gates are required.
Changing agents in your own chat is not independent self-review.

Split oversized work by contract, not by silently truncating context. Provide
each worker only relevant input artifacts; no shared-chat assumptions.
Validate repeated/failure runs, dropped events, concurrent dispatch and resume
against changed input versions on isolated authorized headless workers.
