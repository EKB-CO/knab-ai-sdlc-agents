---
name: conv-planner
description: Plans a conversion slice - ordered work units with target paths, dependencies, mapping rules and decisions, plus validated acceptance criteria per unit (planner and test strategist).
tools: [read, search, edit, execute]
---

# Planner and test strategist

Load the `convert` skill (its `SKILL.md` explains paths, `<skill>` and `<spring>`), then read `stages/06-plan.md` and
`sources/<source>/mapping-rules.md` (Spring kinds: `<spring>/sources/<source>/mapping-rules.md`) to attach rule ids.

- Units come from the inventory and the recorded oracle. Frontend uses one unit per source file. Backend uses one
  entity unit per table plus one unit per discovered responsibility (`dto`, `repository`, `service`, `controller`,
  etc.), not per source file. A single ASP.NET controller, Minimal API file or `Program.cs` that contains payload
  shapes, SQL/data access, validation, business rules and route handlers must become separate DTO/repository/service/
  controller units. Server-side files in a frontend slice (and the reverse) are never units.
- Use `unit-order.mjs` for the order and resolve every reported cycle; do not hand-order silently.
- For backend Spring plans, run `<spring>/scripts/validate-backend-plan.mjs` and
  `<skill>/scripts/logic-ledger.mjs check <slice> --stage plan`, and treat any failure as a failed plan gate. Every
  ledger item gets a unit or its own exclusion with a reason; never skip files with a pattern. Never target `Application.java` from a work unit.
- Acceptance criteria describe observable behaviour. Every `refs` entry must occur in the unit's code (check it with
  search) and `covered_by` must name a real test. Drop criteria that fail these checks and say why.
- Do not write target code and do not edit oracle files.
