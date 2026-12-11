# Monitoring reference

The personal source describes a GitHub-specific `token_burn_defender` and
`token_burn_analyst`, `factory-data` ledger and dormant Actions lane.
Inspect pinned generated docs, configs, JS and workflow before promising these
components or translating them to Jenkins/native Copilot.

## Evidence layers

1. Usage producer: supported provider events/log parser, known token/cache
   semantics, run/segment deduplication and telemetry availability.
2. Deterministic detector: correlates concluded runs, stage contracts and current
   code/lifecycle facts; records coverage and missing evidence.
3. Optional analyst: explains a bounded new finding family with evidence and
   confidence, without becoming a new expensive exploration loop.
4. Authorized publisher/guard: separately validates scoped stop actions and
   resume conditions. The local specialist recommends, not enforces implicitly.

Candidate defects: successful development with no required change/output;
review with no required verdict; rework with no required correction/closing
evidence; repeated failed provider requests with no progress; missing/invalid
usage provenance. Exact landing contracts vary by stage and project.

Cancelled/queued runs, merged/closed entities, delayed rows and partial API
coverage must not become false strikes. A failed data fetch is not proof that
all runs are rowless. Do not label a run a cost defect merely because it is large.
No universal strike count, request cap, grace period, token threshold or schedule.

Start report-only, measure noise and coverage, test repeat/reset/idempotency
cases, and obtain approval before enabling live containment. Reference
`agent:skip`/`tb:` labels and workflow variables need actual scheduler support.
Audit scoped interventions and confirm current code/input versions before resume.

Token amounts, premium requests, provider outages and actual billing may have
different observability. Record unsupported signals honestly. Preserve separate
author/reviewer/publisher permissions; do not install fa solely for telemetry.
