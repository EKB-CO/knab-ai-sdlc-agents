# Architecture validation

Mark each item `pass`, `fail` (with the fix) or `n/a` (with the reason).

## Completeness
- [ ] Every feature (F-###) is allocated to at least one component.
- [ ] Every requirement (R-###) is allocated to at least one component (if stage 03 ran).
- [ ] Every external entry point from the codebase map has a place in the design.
- [ ] Every data store and external integration is covered.
- [ ] Every unsupported or risky .NET technology has a decision.

## Constraints and requirements
- [ ] Each constraint in `migration.config.json` is honoured, and its effect is documented.
- [ ] Non-functional requirements (security, performance, availability) are addressed.
- [ ] External API contracts are preserved or deviations are approved.

## Consistency
- [ ] Component dependencies are acyclic and follow the layering rule.
- [ ] Technology choices agree with `target.*` in `migration.config.json`.
- [ ] Every non-trivial decision has an ADR.

## Simplicity
- [ ] Each pattern, abstraction layer and interface is justified (problem, simpler alternative, why it fails).
- [ ] No component, service split or messaging was added without a source or a constraint.
- [ ] No optimisation or caching was added without a measured need.

## Infrastructure
- [ ] `infrastructure.md` covers runtime, data, secrets, environments and CI for the chosen design.

## Findings
| ID | Finding | Severity | Resolution |
|---|---|---|---|
