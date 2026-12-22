---
name: conv-workflow
description: Run a code-conversion slice (React, Node, .NET or Appian to Angular or Spring Boot) continuously with file state under .conversion/<slice>, non-blocking evidence checkpoints, a read-only source, bounded repair and no weakened checks. Load first for any conv- agent task.
---

# Conversion workflow (one slice, continuous local execution)

This is the AI Factory's pipeline without the runner. You are the runner: state is in files, gates are files,
and the default is continuous local execution. Keep running consecutive stages until `conv-state.mjs sequence` reaches
`done` or a true blocker: unsupported source kind, ambiguous scope with no safe default, missing credentials with no
safe fallback, unsafe target state, destructive/external side effects, source drift with no safe refresh path, failed
validation, or unrepaired checks after bounded repair.

1. **Find the slice.** Look for `.conversion/<slice>/run.json`. Missing: this is intake; load `conv-intake-router`.
   Intake is the first stage of the same continuous run and must return here after creating state so the run can
   continue to `prerequisites` unless a true blocker remains. Present: run
   `node <this skill>/scripts/conv-state.mjs sequence .conversion/<slice>` to preview the remaining local sequence,
   then `next` before each stage when needed. `next` prints the next stage, rework, blocker, or `done`.
2. **Load only what the stage needs.** Read the stage row in [stages.json](references/stages.json) (owner agent,
   skill, outputs, exit check), then that skill and the kind skill (`conv-react-to-angular`, `conv-node-to-spring`,
   `conv-dotnet-to-spring`, `conv-appian-logic-to-spring`, `conv-appian-ui-to-angular`). Read
   `conversion.profile.yaml`; every limit quoted in skills is the default of that file.
3. **Do the stage.** Mark it `in_progress` in `run.json` first. Write its outputs under `.conversion/<slice>/`.
4. **Close it.** Set the stage `passed`, `warned`, `failed`, `skipped` or `blocked` with a reason code, run
   `conv-state.mjs validate`, then immediately continue to the next stage when validation passes. Report only when
   blocked, when a stage fails after bounded repair, or when the slice reaches `done`.

## Invariants (every stage, every kind)

- **Oracle first.** No conversion before the oracle (the tests that decide correctness) exists and its checkpoint is
  written. Converters never edit oracle files; only the oracle stage does, and each change is logged with a reason.
- **Source is read-only evidence.** Work in the target folder on branch `conv/<slice>` (or a worktree). Test ids
  may be added only in the working copy that the oracle runs on, never in the original tree. The prerequisites stage
  writes a source fingerprint with `scripts/source-integrity.mjs write`; review/report check it. Source drift after
  the oracle checkpoint refreshes discovery/oracle when safe, or blocks when a safe refresh path is unavailable.
- **One side only.** A frontend slice converts client code, a backend slice converts server code. Files of the
  other side go to `handoff.json` and are context, never units.
- **Decisions are evidence.** Dependency choices use [conv-decisions](../conv-decisions/SKILL.md) and are recorded.
  A material decision or missing input is a recorded local default, warning, or blocker; never invent facts.
- **Bounded repair.** Feed the exact errors back, keep the attempt history, never repeat a failed change, stop
  after the profile's limits and mark the unit `needs_human`. See [repair-discipline](references/repair-discipline.md).
- **Never weaken a gate.** No lowered thresholds, widened exclusions, `@Disabled` or deleted tests, `-x test`,
  `--no-verify`, assertion-free tests or relaxed lint. Fix the cause. Exemptions are profile entries and are reported.
- **Evidence rules.** Acceptance-criteria `refs` must occur in the code; review findings cite one source row and one
  target row; every number in a report comes from `metrics.json`; every dependency chosen exists in its registry.
- **No side effects outside the slice.** Do not commit (unless `git.commit_units` is true, then only on `conv/<slice>`),
  push, publish, deploy, change trackers, or do destructive cleanup. No credentials in files: use `${NAME}`
  placeholders and environment.
- **Lessons.** Load [conv-lessons](../conv-lessons/SKILL.md) before conversion and repair; add a lesson when a
  failure repeats.

## References

- [Run state, files and gates](references/run-state.md)
- [Source integrity](references/source-integrity.md)
- [Discovery stage](references/discovery.md) (the stage has no skill of its own)
- [Repair discipline](references/repair-discipline.md)
- [Stage contract](references/stages.json), templates in `templates/` (`run.json`, `gate.md`, `conversion.profile.yaml`)
- Scripts: `scripts/conv-state.mjs init|validate|next|sequence` and
  `scripts/source-integrity.mjs write|check|status` (plain Node, no dependencies).
