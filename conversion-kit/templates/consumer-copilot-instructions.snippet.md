## Code conversion (conv- kit)

This repository may contain slices of an application that are being converted with the
knab-ai-conversion-kit. State of each slice is in `.conversion/<slice>/run.json`.

- To convert a chunk, use the `conv-lead` agent (`/agent` in Copilot CLI). It runs one stage at a time
  and stops at every gate. Its skills load on demand; do not paste them into prompts.
- The original source is read-only evidence. Converted code goes to the target path in `run.json`.
- A person approves gates by editing `.conversion/<slice>/gates/*.md`. Agents never do.
- Do not weaken a quality gate, edit oracle tests or invent numbers for a report.
- Stack choices live in `conversion.profile.yaml`. Project-owned instructions in this file win over the kit.
