# Run state, files and gates

## Layout of `.conversion/<slice>/`

```text
run.json            kind, scope, target, per-stage status, gate list (template: templates/run.json)
source-fingerprint.json
                    SHA-256 source baseline from scripts/source-integrity.mjs; no file contents
intake.md           requested scope, profile values/defaults used, open risks
prerequisites.md    registries, runtimes, services, env vars, external hosts, each with a state
inventory.md|json   stack, unit candidates, dependency graph, routes or endpoints, data access, risks
handoff.json        files of the other side (server files in a frontend slice and the reverse)
ledger.json         backends: every endpoint, function, message, table, job and rule of the source, and where it went
oracle/             test assessment, baseline results, suite or contract, volatile fields, screenshots
decisions.md        one record per capability (see stages/05-decide.md)
plan.json           ordered units (see stages/06-plan.md); test-plans/<unit>.json
build.json          which target code the current jar was built from (scripts/replay.py build)
units.json          per unit: status, attempts, target files, last errors
verify/ quality/ review/ final/   evidence per stage, raw logs trimmed to the failing part
metrics.json        measured values only; report.md is written from it
lessons.md          slice lessons (see references/lessons.md)
gates/              oracle.md, decisions.md, final.md (non-blocking evidence checkpoints by default)
```

`run.json` `source.mode` is `app` (everything under `source.path`) or `part` (the files in `source.scope`); `app` names the
queue a slice belongs to. A big application has its own folder with `app.json` and `report.md`: see
[app-backlog](app-backlog.md).

Raw logs are large: keep the failing part and the command that produced it, not the whole output.

## Stage statuses

`pending`, `in_progress`, `passed`, `warned`, `failed`, `skipped`, `blocked`. Each non-pending status carries a
short `reason` code (`missing-input`, `tool-missing`, `below-target`, `needs-human`, `not-applicable`, `derived-contract`,
`oracle-unstable`, `gate-changes-requested`). `warned` means the stage finished with findings that stay visible in
the report; `failed` means a blocking check still fails; `skipped` needs a reason that a reader can verify.
A stage that recorded nothing is `skipped`, never `passed`. `oracle`, `convert`, `verify`, `final-verify` and `report`
cannot be skipped. `conv-state.mjs` checks the outputs, checkpoints and replay evidence of every finished stage, and for
backends the logic ledger and the structure and style of the Java code, so `next` is `blocked` until they hold.

## Source integrity

The prerequisites stage creates `.conversion/<slice>/source-fingerprint.json` with:

```sh
node <skill>/scripts/source-integrity.mjs write .conversion/<slice> --source <source path>
```

The artifact records file paths, sizes, hashes, ignored generated directories and a root hash. It never stores source
contents or secret values. Later stages check it with:

```sh
node <skill>/scripts/source-integrity.mjs check .conversion/<slice> --source <source path>
```

`run.json.source_integrity.status` is `unknown`, `clean`, `drift`, `missing` or `skipped`; update
`last_checked` and `reason` whenever a check is made. Drift before discovery means refresh discovery. Drift after the
oracle checkpoint means return to discovery/oracle when safe, or block when no safe refresh path exists.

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

## Gates and checkpoints

- Checkpoint names: `oracle` (after the oracle stage), `decisions` (after decide, only when a risk was recorded:
  set `required: true` in `run.json` then), `final` (after report).
- Write `gates/<name>.md` from `templates/gate.md` with `status: recorded` or `auto-accepted`, list the evidence and
  open risks, then continue. These files are evidence checkpoints, not human-approval blockers.
- `approved` and `awaiting-approval` are accepted for compatibility with older runs and do not block continuous local
  conversion. `changes-requested` is still meaningful when a person manually edits a gate file: read the reviewer
  comment, go back to the stage named in `stages.json` (`rework_to`), set it and every later stage to `pending`, and
  carry the comment into that stage.
- Oracle changes after a checkpoint are logged in `oracle/changes.md` with the reason.

## Git and files

- Target code goes to the folder in `run.json` `target.path` on branch name `conv/<slice>` when a branch is already
  available or explicitly authorized. Otherwise record the branch name and work in the target folder without switching.
- Commit only when the profile has `git.commit_units: true`, one commit per converted unit, message
  `convert(<unit>): <approach>`, on the conv branch only. Never push.
- Do not touch files outside the target folder, `.conversion/<slice>/` and, for test ids and oracle test files, the
  working copy named in `oracle/README.md`.

## Resuming

A new session knows nothing. Read `run.json`, `intake.md`, the last stage's outputs and `units.json`, run
`conv-state.mjs next`, check the source fingerprint when the source path is available, and continue. If `run.json` and
the files disagree, trust the files, fix `run.json` and say so.
