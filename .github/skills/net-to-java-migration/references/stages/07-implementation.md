# Stage 07: Implement tasks (task owner)

Output: Java code/tests under the target path, IaC under its approved path, `07-implementation/deviations.md`, execution log per task. Headless full-stage runs execute the approved plan sequentially; local runs do one task.

1. **Select:** the lowest-numbered `todo` task whose dependencies are all `done`; never two in progress. None ready but tasks remain: report the blocker and stop.
2. **Understand first:** read the task and everything it traces to (features, requirements, component, ADRs, test-matrix rows), the .NET code for those features **completely** (every rule and error path), and the existing Java to reuse rather than duplicate.
3. **Implement:** small steps, test first for business rules. Port faithfully using [pitfalls](../pitfalls.md); never improve behaviour. Add `*IT` for boundaries. Follow [java-best-practices](../../../java-best-practices/SKILL.md) and the guardrails. QA tasks: failing tests from implementation defects are never weakened; record the defect and a fix task. DevOps tasks: follow the IaC standards, validate with check commands, never apply to real environments.
4. **Verify** (Gradle Wrapper): `spotlessApply` then `spotlessCheck`; `./gradlew build` (tests, coverage verification); scoped CRAP measurement on changed methods when an approved tool exists. Fix at the cause.
5. **Close:** walk the definition of done item by item and tick only what you verified; otherwise leave `blocked` with the reason. Fill the execution log; log deviations; propose tasks for discovered work.

Do not touch anything outside the task, change the architecture (escalate with evidence), or mark done on a red build, skipped check or unchecked box.
