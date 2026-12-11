---
name: agentic-orchestration-patterns
description: Choose minimal sequential, router, fan-out/fan-in, reviewer/rework or human-in-the-loop patterns for a headless AI SDLC factory. Use when coordinating stages or workers, preventing shared-write conflicts or defining deterministic state, locks and handoffs.
---

# Factory orchestration patterns

1. Draw stages and real prerequisites before choosing workers. Keep lifecycle
   state in explicit tracker/SCM/artifact facts and deterministic orchestration.
2. Read [patterns and safeguards](references/patterns.md) to choose the smallest
   pattern that satisfies the task; do not spawn agents merely for ceremony.
3. Assign one transition owner, versioned input/output contracts, idempotency,
   lock/recovery behavior and accountable approval for each edge.
4. Separate writers and independent reviewers. Bound rework/retries/parallelism
   using project evidence. Missing material decisions produce blocked/needs-input.
5. Produce scoped configs/design and a headless test plan. The local factory
   specialist is not the scheduler or a headless worker; no local dmtools runs.

Output: dependency/state diagram, stage/worker ownership, handoff/approval
contracts, concurrency safeguards and failure/resume validation.
