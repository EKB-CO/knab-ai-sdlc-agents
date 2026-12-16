# Architecture validation

Mark each item `pass`, `fail` (with the fix) or `n/a` (with the reason).

## Completeness
- [ ] Every feature (F-###) is allocated to at least one component.
- [ ] Every requirement (R-###) is allocated (if stage 03 ran).
- [ ] Every Appian entry point (site, portal, web API, scheduled process) has a place in the design.
- [ ] Every data store, connected system and integration is covered.
- [ ] Scope register reviewed (`appian/discovery/scope-candidates.json`): no `PENDING` scope, and no `EXCLUDED` object is referenced by an `IN_SCOPE` one. The mapping covers `IN_SCOPE` objects only.
- [ ] Every unsupported Appian capability and every `OPEN` design decision has a decision or an explicit labelled default.

## Constraints and requirements
- [ ] Each constraint in the config is honoured and its effect documented.
- [ ] Non-functional requirements (security, performance, availability) are addressed.
- [ ] Appian group to role mapping is defined once (security matrix) and used by Angular guards and Spring Security.

## Consistency
- [ ] Component dependencies are acyclic and follow the layering rule.
- [ ] Technology choices agree with `target.*` in the config (Java 21, Gradle, Angular).
- [ ] Every non-trivial decision has an ADR.

## Simplicity
- [ ] Each pattern, abstraction layer and interface is justified (problem, simpler alternative, why it fails).
- [ ] No service split, messaging or caching without a source behaviour or a constraint.
- [ ] No optimisation without a measured need.

## Testability
- [ ] Testability requirements from `references/gates.md` are satisfied by the design.

## Infrastructure
- [ ] `infrastructure.md` covers runtime, data, secrets, environments and CI.

## Findings
| ID | Finding | Severity | Resolution |
|---|---|---|---|
