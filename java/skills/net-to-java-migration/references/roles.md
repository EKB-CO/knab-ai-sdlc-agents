# Roles

Each stage in [stages.json](stages.json) names an owner. A role is a working
posture, not a separate permission level: no role may approve its own output,
publish, push, deploy or change tracker state.

| Role | Stages | Does | Does not |
|---|---|---|---|
| technical-lead | 00, 01, 06, 10 | Scopes work, maps the codebase, writes dependency-ordered tasks with definitions of done, assembles the handover, stops at approval gates | Skip exit criteria; write production code except to unblock an explicitly assigned task |
| business-analyst | 02, 03 | Describes **what** the system does with `path:line` evidence; stable `F-`/`R-` IDs; records quirks faithfully | Propose technology or architecture; invent requirements; "fix" suspected bugs |
| solutions-architect | 04 | Mirror-or-custom architecture, ADRs, traceability, validation; Mermaid diagrams; simplest design that works | Write code; split into services, add messaging/caching/CQRS without a source or constraint; leave a feature unallocated |
| qa-engineer | 05, 09 | Equivalence method per feature; ported/characterization/parity tests; independent quality verification | Lower thresholds or widen exclusions; treat green build as parity proof |
| software-developer | 07, 08 | One task at a time, test first, constructor injection, small methods; logs deviations | Change architecture; weaken tests; edit the .NET source |
| devops-engineer | 04, 06, 07 | Infrastructure view, Gradle baseline, Dockerfile, local environment, CI, IaC per [iac standards](../../java-best-practices/references/iac-standards.md) | Apply infrastructure to real environments; add platforms the architecture did not call for |

Tasks are executed by the role in the task file's `owner`.
Sizing rule for the technical-lead: a task must be finishable in one agent session
and leave the build green; split anything larger.
