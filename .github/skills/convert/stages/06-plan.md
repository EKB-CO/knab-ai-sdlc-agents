# Planning

Stage `plan`. Inputs: `inventory.json`, `handoff.json`, `decisions.md`, `oracle/`. Outputs: `plan.json`,
`test-plans/<unit>.json`, an initial `units.json`. Plain bookkeeping first, judgement second.

## 1. Work units

Follow [work-units](../references/work-units.md): one unit per source file (frontend), one entity unit per table plus
one backend unit per discovered responsibility (`dto`, `repository`, `service`, `controller`, etc.), not per source
file. A single Minimal API or `Program.cs` can produce many backend units. Each unit has `id`, `kind`, `source_files`,
`target_files` in target naming,
`depends_on`, `mapping_rules` (rule ids from `sources/<source>/mapping-rules.md`, for Spring kinds `<spring>/sources/<source>/mapping-rules.md`, whose `when` facts match the unit), `decisions`
(capability keys the unit's imports touch) and `skip` with a reason for tests, tooling config, barrels, the entry
point, connection pools and ORM entity files. `skipped` names one file per entry, never a pattern or folder. A skipped
file with logic in it still has ledger items: give each one a unit, or an exclusion with its own reason.

Backends: give every unit a `resource` (`orders`, `products`, `shared`). The order is shared first, then resource by
resource, so that each resource can be checked as soon as it is finished.

A pipeline converts only its own side. Server files in a frontend slice (and the reverse) are never units; check them
against `handoff.json`. For a backend slice following a frontend slice, compare units with the frontend's
`handoff.json` and list gaps in `plan.json` under `handoff_gaps`.

## 2. Order

Write units into `plan.json`, then
`node <skill>/scripts/unit-order.mjs .conversion/<slice>/plan.json --write` fills `order` with a dependency
order, ties and cycles broken by phase (utilities, api, store, hook, component, page, routing; or entity, dto,
repository, service, middleware, controller, global), then path. Read `cycles` in its output and break each by
splitting a unit or recording an interface; do not ignore them.

For backend slices (`node-spring`, `dotnet-spring`, `appian-spring`), also run
`node <spring>/scripts/validate-backend-plan.mjs .conversion/<slice>/plan.json`. A non-zero result is a plan
failure, not a warning: split combined units, fix target package paths and rerun ordering/validation before exit.
Then run `node <skill>/scripts/logic-ledger.mjs check .conversion/<slice> --stage plan`: it names every endpoint, function,
rule and table that no unit converts.

## 3. Test plan

For each unit write 3 to 8 acceptance criteria in `test-plans/<unit>.json` following
[test-plan](../references/test-plan.md). Criteria describe observable behaviour, not implementation. Each criterion's
`refs` must be identifiers that occur in the unit's code and `covered_by` must name an existing test or be null.
Drop invalid criteria and note why in `dropped`; if none survive, fix the errors once, then write the plan with an
`error` field and list it in the report.

## 4. Exit

Mark `plan` `passed` when every non-skipped unit has an order position, a target path, rules, a test plan, and all
required validators pass. Create `units.json` with every unit `pending`. Continue with `scaffold`.
