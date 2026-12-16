---
applyTo: ".conversion/**"
---

`.conversion/<slice>/` is the state of one conversion slice. It is the only memory between sessions.
Keep `run.json` truthful: set a stage `in_progress` before you start it and `passed`, `warned`,
`failed`, `skipped` or `blocked` (with a reason) when you stop. Run
`node <conv-workflow skill>/scripts/conv-state.mjs validate <slice dir>` after editing it.

Gate files under `gates/` are written as `awaiting-approval` and decided by a person. Never set
`approved` or `changes-requested` yourself, and never edit oracle files (`oracle/`) outside the
oracle stage. Never put credentials, tokens or personal data in this folder; use `${NAME}`
placeholders. Load the `conv-workflow` skill for the rules.
