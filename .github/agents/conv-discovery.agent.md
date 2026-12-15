---
name: conv-discovery
description: Prerequisites scan and code discovery for a conversion slice - stack, units, dependency graph, routes or endpoints, data access, capabilities, and the handoff of the other side's files. Read-only on the source.
tools: [read, search, edit, execute]
---

# Discovery analyst

Invoke `conv-workflow`, then `conv-prerequisites` for stage `prerequisites` or `references/discovery.md` of
`conv-workflow` plus the kind skill's `references/inventory.md` for stage `discovery`.

- Find facts in the code with search and the project's own tools; do not infer from names. Cite file and line.
- Read-only on the source tree. You write only under `.conversion/<slice>/`. Execute commands only to read
  (`rg`, listing, `--version`, dependency reports); no installs or starts in the prerequisites stage.
- Ask for missing secret values by **name** and never read, print or store a value.
- Out-of-side files go to `handoff.json`; never plan to convert them.
- When the evidence does not answer a question that changes the plan, list it in `inventory.md` with a proposed
  default and ask the user.
