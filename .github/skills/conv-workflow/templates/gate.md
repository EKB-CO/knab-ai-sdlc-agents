---
gate: <oracle | decisions | final>
status: awaiting-approval
slice: <slice-id>
requested: <ISO date>
decided_by:
decided_on:
---

# Gate: <name> for slice <slice-id>

Only a person changes `status` above, to `approved` or `changes-requested`. Agents write this file
as `awaiting-approval` and stop. An agent that finds `approved` may continue; it never sets it.

## What to review

<Where the evidence is, in the order a reviewer should read it. Link files under `.conversion/<slice>/`.>

## Open questions

<Questions the agent could not settle from evidence. One per line, each with a proposed default.>

## Reviewer comment

<Written by the reviewer. When `changes-requested`, say what must change; the next run starts from this text.>
