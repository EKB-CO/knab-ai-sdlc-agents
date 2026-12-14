# Stage 04: Architecture (solutions-architect; awaiting-approval)

Templates: [architecture](../../templates/artifacts/04-architecture.md), [ADR](../../templates/artifacts/04-adr.md), [validation](../../templates/artifacts/04-validation.md). Output: `architecture.md`, `infrastructure.md`, `traceability.md`, `validation.md`, `adr/ADR-NNN-*.md`.

1. Mode: `mirror` keeps the .NET logical architecture (layers, modules, boundaries, data model, API contracts) in idiomatic Java (ADR-001). `custom`: apply each constraint, stating what it forces; the rest still mirrors the source.
2. System context (Mermaid). Components `C-###` with responsibility, contract, owned data, dependencies, realised `F`/`R`, Java package and .NET origin.
3. Technology mapping from [mapping](../mapping.md); prefer framework built-ins.
4. Data design: schema ownership, reuse or migration of the existing database, transactions, Flyway/Liquibase approach.
5. External contracts keep paths, payloads, status codes, error format and auth unless a requirement changes them; list integrations with failure behaviour.
6. Cross-cutting: security mapping, validation, errors, logging/observability, configuration/secrets, time and locale.
7. Infrastructure view with devops-engineer: what must exist and why; no IaC yet.
8. One ADR per non-trivial decision (context, options including the plain one, decision, consequences).
9. Traceability: every `F`/`R` maps to a `C`; no unmapped items without an explicit risk and decision.
10. Validate with the checklist and fix failures before closing.

Apply the no-over-engineering guardrail. Idiomatic means Java conventions, not a new structure. End `awaiting-approval`. No production code or IaC here.
