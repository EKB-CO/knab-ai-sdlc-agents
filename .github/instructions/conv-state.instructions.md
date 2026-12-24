---
applyTo: ".conversion/**"
---

`.conversion/<slice>/` is the state of one conversion slice. It is the only memory between sessions.
Keep `run.json` truthful: set a stage `in_progress` before you start it and `passed`, `warned`,
`failed`, `skipped` or `blocked` (with a reason) when you stop. Run
`scripts/conv-state.mjs validate <slice dir>` of the `convert` skill after editing it.

Gate files under `gates/` are evidence checkpoints: write them as `recorded` or `auto-accepted` and
continue. Only a person sets `changes-requested`; treat it as rework. Never edit oracle files (`oracle/`) outside the
oracle stage. Never put credentials, tokens or personal data in this folder; use `${NAME}`
placeholders. Load the `convert` skill for the rules.
