## Code conversion (conv- kit)

This repository may contain slices of an application that are being converted with the
knab-ai-conversion-kit. State of each slice is in `.conversion/<slice>/run.json`.

- To convert a chunk, use the `conv-lead` agent (`/agent` in Copilot CLI). It runs until the slice is
  done or blocked. The `convert` skill loads on demand; do not paste it into prompts.
- The original source is read-only evidence. Converted code goes to the target path in `run.json`.
- Files in `.conversion/<slice>/gates/` are evidence checkpoints. A person sends a run back by setting
  `status: changes-requested` in one of them.
- Do not weaken a quality gate, edit oracle tests or invent numbers for a report.
- Stack choices live in `conversion.profile.yaml`. Fill its `architecture` block before the first run. Project-owned instructions in this file win over the kit.
