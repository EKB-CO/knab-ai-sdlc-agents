# Stage 02: Feature inventory (business-analyst)

Templates: [feature](../../templates/artifacts/02-feature.md), [inventory](../../templates/artifacts/02-inventory.md). Output: `02-inventory/inventory.md` plus one `<work-unit>.md` per work unit.

For each work unit in order:
1. Read the code **fully**, from entry points through domain, data access and integrations.
2. Identify features: distinct, user- or system-visible capabilities (API operation, workflow, batch job, handler, report, cross-cutting behaviour). Group entry points that implement one capability; split when rules or actors differ.
3. Record each feature with rules (every conditional that changes an outcome), validations, calculations, state changes, side effects, error and security behaviour, citing `path:line`.
4. Note data touched. Note quirks and suspected defects as such; do not correct them.
5. Capture cross-cutting features once and reference them.
6. Record open questions with impact and proposed default.

Then build the index and run the completeness check: every codebase-map entry point maps to a feature; every source file maps to a feature or is a listed orphan (dead/generated/config) with a reason; IDs unique. Summarise counts, biggest/riskiest features, questions.

Describe behaviour, not code structure ("an order is accepted only when stock is available", not "Service calls Repo"). Do not mention Java or target architecture. Record trivial CRUD briefly. Exit: completeness check passes; every feature has source references and a `confirmed`/`ambiguous` status.
