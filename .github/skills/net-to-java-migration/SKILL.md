---
name: net-to-java-migration
description: Run a bounded .NET-to-Java migration stage locally or on an approved headless worker, preserving behaviour and source immutability with Gradle, parity evidence and human gates. Use for migration intake, discovery, inventory, design, planning, implementation or handover.
---

# .NET to Java migration

1. Establish the consumer repository, requested stage/task, source boundary,
   writable target/artifact roots and approved project decisions. Do not migrate
   this shared library or the reference toolkit. Use
   [the configuration seed](templates/project.config.json) only in the consumer;
   defaults are proposals until intake is approved.
2. Read the requested row in [the stage contract](references/stages.json) and
   applicable consumer instructions. Load [semantic parity](references/parity.md)
   only for discovery, design, tests or implementation. Do not eagerly load
   every stage's knowledge.
   Then load only what the stage needs from the on-demand knowledge:
   the stage playbook `references/stages/<id>-<name>.md` (procedure, exit checks;
   artifact templates in `templates/artifacts/`); [guardrails](references/guardrails.md)
   for every stage; [mapping](references/mapping.md) and
   [pitfalls](references/pitfalls.md) when choosing Java technology or porting
   logic; [conventions](references/conventions.md) (IDs, traceability, statuses);
   [roles](references/roles.md); [Gradle baseline](references/gradle-baseline.md)
   for the foundation task; [CRAP measurement](references/crap-measurement.md)
   for stage 09.
3. Work one stage or one dependency-ready task at a time. A headless stage 07
   invocation executes the approved plan sequentially, one dependency-ready
   task at a time, and completes only when every task is done. Requirements stage 03
   is optional; disabling it does not disable feature traceability. Every
   implementation task needs an owner, dependencies, acceptance criteria and
   explicit test/parity evidence. Sequential execution is the supported default.
4. Use Java 21/Spring Boot only when confirmed at intake; use the consumer's
   Gradle Wrapper, not Maven. Preserve existing build conventions. Coverage
   must reach 90% and measured per-method CRAP must not exceed 8. An approved
   Gradle-compatible CRAP measurement is required: missing evidence is blocked,
   not waived, and `crap4java` is not bundled.
5. Produce the stage artifacts and `result.json` described by
   [the execution contract](references/execution.md). Stages 00, 04 and 06 end
   `awaiting-approval`, never `completed`. Stop after the requested work;
   only a human can approve those exact artifact revisions.
6. Validate output with the bundled offline Node script. A valid blocked result
   reports a blocker; it is not completion. Failed quality/parity checks create
   scoped remediation tasks, never automatic approval or endless rework.

Local use and headless execution share this same self-contained skill. The
[headless adapter](references/headless.md) implements native selection, bounded
invocation, prerequisite/receipt checks, protected-content digests and retry
archives. CI supplies pinned executables, read-only mounts and independent
verification/human receipts. Do not
run dmtools locally, dispatch jobs, or copy the local-only factory setup agent
into the worker catalog.
