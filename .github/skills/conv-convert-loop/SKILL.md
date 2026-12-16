---
name: conv-convert-loop
description: Convert the planned units of a slice one by one in dependency order with a context pack, mapping rules, per-unit compile and lint checks, bounded repair and per-unit status in units.json. Use for the convert stage and for reworking units after verify or review.
---

# Convert loop

Stage `convert`. Frontend slices use `conv-frontend-converter`, backend slices `conv-backend-converter`; both follow
this loop. Prerequisites: oracle gate `approved`, decisions settled, target scaffolded and building.

## Loop

1. Read `plan.json` (`order`), `units.json`, the profile and `lessons.md`. Pick the first unit in order that is
   `pending` and whose dependencies are `done`. A dependency that is `needs_human` is replaced by its recorded
   signature and noted in the unit's attempts; do not block the whole slice on it.
2. Build the **context pack** ([context-pack](references/context-pack.md)) and read the rule texts the unit lists from the
   kind skill's `references/mapping-rules.md`. Read the real converted files of dependencies, not what you remember.
3. Write the target file(s) as whole files, following [unit checks](references/unit-checks.md) for answer rules.
4. Run the unit check (compile and lint of just this unit). On failure enter the repair loop of
   [repair-discipline](../conv-workflow/references/repair-discipline.md) up to `steps.convert.fix_rounds` (5).
5. Record the result in `units.json` (`done` with target files, or `needs_human` with the last attempt and errors).
   Commit only if `git.commit_units` is true: `convert(<unit>): <approach in a few words>`, on the conv branch.
6. When all units of a route are done (frontend), run that route's oracle tests against the target as described in
   [conv-verify-triage](../conv-verify-triage/SKILL.md) (incremental check, one fix round).
7. Continue until no pending unit remains, or stop cleanly when the session is getting long: `units.json` is the
   checkpoint, so say "resume to continue" and name the next unit.

## Rules

- Keep behaviour identical to the source, including texts, order of elements, requests, status codes and edge cases.
  Where the source looks wrong, reproduce it and list it in `.conversion/<slice>/quirks.md`; never fix silently.
- Convert only the unit's own side and only the unit's files. A needed change in another unit is recorded in the
  unit's attempts and raised to the planner, not edited in place.
- Import converted code only from the paths in the context pack. Never create placeholder or alternative copies of a
  class or component. Never leave `TODO` stubs to make a build pass.
- Keep every `data-testid` exactly (frontend). Never weaken lint, compiler or null-safety settings to pass.
- Use the decisions: a pinned package is used, a `builtin` or `own_code` choice is not replaced by a library.
- No secrets in code or tests. Configuration reads the same environment names as the source, with the same defaults.
- Unit finished means: unit check passes, file formatted by the project's formatter, status recorded.

## References

- [Context pack](references/context-pack.md)
- [Unit checks and answer rules](references/unit-checks.md)
