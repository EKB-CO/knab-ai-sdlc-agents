# Stack plug-ins for verification

What a story must cover depends on the technology stack of the source application, so the verification agents load the checks of **one stack** per application from `agents/verification/stacks/<stack>/`. The coordinator and the verifiers contain nothing stack-specific.

| Stack | Folder | State |
|---|---|---|
| Appian | `appian/` | Filled in (coverage matrix generated from the workbook, `stack.md`) |
| .NET | `dotnet/` | Not started. Out of scope for now |
| Node.js and React | `nodejs/` | Not started. Out of scope for now |

## What a stack folder contains

1. `coverage-matrix.json`: per story type, per back-end section, the level FULL, PARTIAL, GAP or NOT NEEDED, with a note. Generated from `docs/story-coverage-matrices.xlsx` (one sheet per stack); regenerate it by script, never by hand.
2. `stack.md`: the mandatory sections per story type, the forbidden terms, how GAP cells are read, the object type words, and how to trace a fact to source for that stack.

## Adding a stack

1. Add the sheet to the workbook and fill it.
2. Generate `coverage-matrix.json` for the new stack.
3. Write `stack.md` for it from the Appian one.
4. Add its inventory agents (the inventory is stack-specific too) and its source manifest rules.
5. Nothing else changes: the coordinator selects the folder from the `stack` recorded in the inventory's `sourceRun`.

If the stack has no folder, the coordinator stops and reports "no stack plug-in". It never falls back to another stack's checks.

## Regenerating the Appian matrix

Run `python -E tools/build_stack_matrix.py docs/story-coverage-matrices.xlsx agents/verification/stacks/appian/coverage-matrix.json` (`-E` because the script needs `openpyxl`; see `tools/README.md`). The output is deterministic, so a second run changes nothing; the file header says it is generated. The generator is written by the tools worker (`docs/V3-CONTRACT.md` section 4.2); if it is missing, keep the committed file and report that it could not be regenerated.
