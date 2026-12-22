---
gate: <oracle | decisions | final>
status: recorded
slice: <slice-id>
requested: <ISO date>
decided_by:
decided_on:
---

# Checkpoint: <name> for slice <slice-id>

Agents write this file as `recorded` or `auto-accepted` and continue when validation passes. A person may later change
`status` to `changes-requested`; the next run treats that as rework. `approved` and `awaiting-approval` are accepted
only for compatibility with older runs and do not block continuous local conversion.

## What to review

<Where the evidence is, in the order a reviewer should read it. Link files under `.conversion/<slice>/`.>

## Open risks and defaults

<Risks or values the agent settled with a local default. One per line, each with evidence and the default used.>

## Reviewer comment

<Written by the reviewer. When `changes-requested`, say what must change; the next run starts from this text.>
