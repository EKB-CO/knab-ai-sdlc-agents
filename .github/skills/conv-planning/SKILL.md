---
name: conv-planning
description: Turn a slice's inventory into ordered conversion work units with target paths, dependencies, attached mapping rules and decisions, then write validated acceptance criteria per unit. Use for the plan stage of any conversion slice.
---

# Planning

Stage `plan`. Inputs: `inventory.json`, `handoff.json`, `decisions.md`, `oracle/`. Outputs: `plan.json`,
`test-plans/<unit>.json`, an initial `units.json`. Plain bookkeeping first, judgement second.

## 1. Work units

Follow [work-units](references/work-units.md): one unit per source file (frontend), one entity unit per table plus
one backend unit per discovered responsibility (`dto`, `repository`, `service`, `controller`, etc.), not per source
file. A single Minimal API or `Program.cs` can produce many backend units. Each unit has `id`, `kind`, `source_files`,
`target_files` in target naming,
`depends_on`, `mapping_rules` (rule ids from the kind skill whose `when` facts match the unit), `decisions`
(capability keys the unit's imports touch) and `skip` with a reason for tests, tooling config, barrels, the entry
point, connection pools and ORM entity files.

A pipeline converts only its own side. Server files in a frontend slice (and the reverse) are never units; check them
against `handoff.json`. For a backend slice following a frontend slice, compare units with the frontend's
`handoff.json` and list gaps in `plan.json` under `handoff_gaps`.

## 2. Order

Write units into `plan.json`, then
`node <this skill>/scripts/unit-order.mjs .conversion/<slice>/plan.json --write` fills `order` with a dependency
order, ties and cycles broken by phase (utilities, api, store, hook, component, page, routing; or entity, dto,
repository, service, middleware, controller, global), then path. Read `cycles` in its output and break each by
splitting a unit or recording an interface; do not ignore them.

For backend slices (`node-spring`, `dotnet-spring`, `appian-spring`), also run
`node <this skill>/scripts/validate-backend-plan.mjs .conversion/<slice>/plan.json`. A non-zero result is a plan
failure, not a warning: split combined units, fix target package paths and rerun ordering/validation before exit.

## 3. Test plan

For each unit write 3 to 8 acceptance criteria in `test-plans/<unit>.json` following
[test-plan](references/test-plan.md). Criteria describe observable behaviour, not implementation. Each criterion's
`refs` must be identifiers that occur in the unit's code and `covered_by` must name an existing test or be null.
Drop invalid criteria and note why in `dropped`; if none survive, fix the errors once, then write the plan with an
`error` field and tell the user.

## 4. Exit

Mark `plan` `passed` when every non-skipped unit has an order position, a target path, rules, a test plan, and all
required validators pass. Create `units.json` with every unit `pending`. Stop; next stage `scaffold`.
