# Run state, files and gates

## Layout of `.conversion/<slice>/`

```text
run.json            kind, scope, target, per-stage status, gate list (template: templates/run.json)
intake.md           what the user asked, profile values proposed and confirmed, open questions
prerequisites.md    registries, runtimes, services, env vars, external hosts, each with a state
inventory.md|json   stack, unit candidates, dependency graph, routes or endpoints, data access, risks
handoff.json        files of the other side (server files in a frontend slice and the reverse)
oracle/             test assessment, baseline results, suite or contract, volatile fields, screenshots
decisions.md        one record per capability (see conv-decisions)
plan.json           ordered units (see conv-planning); test-plans/<unit>.json
units.json          per unit: status, attempts, target files, last errors
verify/ quality/ review/ final/   evidence per stage, raw logs trimmed to the failing part
metrics.json        measured values only; report.md is written from it
lessons.md          slice lessons (see conv-lessons)
gates/              oracle.md, decisions.md, final.md
```

Raw logs are large: keep the failing part and the command that produced it, not the whole output.

## Stage statuses

`pending`, `in_progress`, `passed`, `warned`, `failed`, `skipped`, `blocked`. Each non-pending status carries a
short `reason` code (`missing-input`, `tool-missing`, `below-target`, `needs-human`, `not-applicable`,
`oracle-unstable`, `gate-changes-requested`). `warned` means the stage finished with findings that stay visible in
the report; `failed` means a blocking check still fails; `skipped` needs a reason that a reader can verify.
A stage that recorded nothing is `skipped`, never `passed`.

## Units (`units.json`)

```json
{ "units": [ {
  "id": "u-cart-store", "status": "done",
  "target_files": ["apps/storefront-angular/src/app/store/cart-store.ts"],
  "attempts": [ { "n": 1, "change": "first draft", "signature": "TS2322 type mismatch", "errors": "..." } ]
} ] }
```

Unit status: `pending`, `in_progress`, `done`, `needs_human`, `skipped` (with reason). `attempts` is the repair
history; keep at most the last three change/error pairs in full, older ones by signature only.

## Gates

- Gate names: `oracle` (after the oracle stage), `decisions` (after decide, only when something was escalated: set
  `required: true` in `run.json` then), `final` (after report).
- Write `gates/<name>.md` from `templates/gate.md` with `status: awaiting-approval`, list the evidence to read and
  the open questions, tell the user, stop.
- `approved`: continue. `changes-requested`: read the reviewer comment, go back to the stage named in
  `stages.json` (`rework_to`), set it and every later stage to `pending`, and carry the comment into that stage.
  Oracle changes after approval are logged in `oracle/changes.md` with the reason and re-approved.
- Never approve on the user's behalf, even when asked in chat. Say what to edit and where.

## Git and files

- Target code goes to the folder in `run.json` `target.path` on branch `conv/<slice>`. Create the branch or a
  worktree at intake if the user agrees; otherwise work in the target folder and say so.
- Commit only when the profile has `git.commit_units: true`, one commit per converted unit, message
  `convert(<unit>): <approach>`, on the conv branch only. Never push.
- Do not touch files outside the target folder, `.conversion/<slice>/` and, for test ids and oracle test files, the
  working copy named in `oracle/README.md`.

## Resuming

A new session knows nothing. Read `run.json`, `intake.md`, the last stage's outputs and `units.json`, run
`conv-state.mjs next`, and continue. If `run.json` and the files disagree, trust the files, fix `run.json` and say so.
