# Stage 06: Implementation plan (technical-lead; awaiting-approval)

Templates: [plan](../../templates/artifacts/06-plan.md), [task](../../templates/artifacts/06-task.md). Output: `06-plan/plan.md` and `06-plan/tasks/T-NNN-*.md`.

1. Delivery order: foundation (Gradle baseline per [gradle-baseline](../gradle-baseline.md), formatter, JaCoCo gate, test setup, local environment, CI, CRAP measurement) -> shared kernel and cross-cutting -> data layer with integration tests -> feature slices (domain logic + unit tests, then adapters + integration tests) -> parity tests -> IaC -> hardening and runbook inputs.
2. One file per task with `owner` (software-developer, qa-engineer, devops-engineer), real `depends_on` only, `wave` (topological level), `parallel` (advisory; execution is sequential), `traces` (`F`/`R`/`C`), a verifiable definition of done, `status: todo`.
3. Size tasks to finish in one agent session and leave the build green; split larger ones; do not create trivial ones.
4. Cover every component, feature, infrastructure item and test-matrix row with at least one task (coverage table in plan.md).
5. Validate: no cycles, no dangling dependencies, consistent waves and flags.
6. `plan.md` is an index; task files hold authoritative status. End `awaiting-approval`.

Do not plan work the architecture did not ask for or merge unrelated work to reduce task count.
