---
name: convert
description: Convert an application, whole or in part, to Java or Angular with proven equivalence - Node.js (Express, Fastify, NestJS), ASP.NET Core / .NET or Appian logic to Spring Boot on Java 21, and React or Appian SAIL interfaces to Angular. Use when asked to convert, port, migrate or resume a conversion slice, when a repository has a .conversion/ folder, and for any conv- agent task. Records the original's behaviour first, then converts unit by unit and replays that behaviour on the result.
---

# Convert (continuous local execution)

This is the AI Factory's pipeline without the runner. You are the runner: state is in files, gates are files,
and the default is continuous local execution. Keep running consecutive stages until `conv-state.mjs sequence` reaches
`done` or a true blocker: unsupported source kind, ambiguous scope with no safe default, missing credentials with no
safe fallback, unsafe target state, destructive/external side effects, source drift with no safe refresh path, failed
validation, or unrepaired checks after bounded repair.

**Paths.** `<skill>` is this skill's base directory: the folder that contains this file (`.github/skills/convert` in a
repository, `~/.copilot/skills/convert` for a user install). Replace it with the real path in every command. Paths that
start with `stages/`, `sources/`, `targets/`, `references/`, `scripts/` or `templates/` are relative to it.
`<spring>` is the `java-spring-conversion` skill in the folder next to this one. For the `*-spring` kinds, everything
under `sources/<source>/` and `targets/spring/` is there, never in `<skill>`. If it is not installed, a Spring slice is `blocked` (`tool-missing`).
`<source>` is the folder of the slice's kind in the table below.

## Run a slice

1. **Find the slice.** Look for `.conversion/<slice>/run.json`. Missing: start with [intake](stages/01-intake.md), the
   first stage of the same continuous run. Present: run `node <skill>/scripts/conv-state.mjs sequence .conversion/<slice>`
   to preview the remaining stages, then `next` before each stage. `next` prints the next stage, rework, blocker or `done`.
   A folder with `app.json` is a big application: `next` also names the slice ([app-backlog](references/app-backlog.md)).
2. **Load only what the stage needs.** Read the stage row in [stages.json](references/stages.json) (owner agent,
   instructions, outputs, exit check), then that stage file and the kind's `overview.md`. Read
   `conversion.profile.yaml`; every limit quoted in this skill is the default of that file.
3. **Do the stage.** Mark it `in_progress` in `run.json` first. Write its outputs under `.conversion/<slice>/`.
4. **Close it.** `node <skill>/scripts/conv-state.mjs close .conversion/<slice> <stage> --status <status> [--reason <code>]`
   with `passed`, `warned`, `failed`, `skipped` or `blocked`. It refuses a finished stage whose outputs or checkpoint are
   missing, whose replay tested older code, or whose differences are not explained: produce the evidence, never fake it.
   Then immediately continue to the next stage. Report only when
   blocked, when a stage fails after bounded repair, or when the slice reaches `done`.

## Stages

[01 intake](stages/01-intake.md) · [02 prerequisites](stages/02-prerequisites.md) · [03 discovery](stages/03-discovery.md) ·
[04 oracle](stages/04-oracle.md) · [05 decide](stages/05-decide.md) · [06 plan](stages/06-plan.md) ·
[07 scaffold](stages/07-scaffold.md) · [08 convert](stages/08-convert.md) · [09 verify](stages/09-verify.md) ·
[10 quality](stages/10-quality.md) · [11 review](stages/11-review.md) · [12 final-verify](stages/12-final-verify.md) ·
[13 report](stages/13-report.md)

## Kinds: what to load for the source and the target

| Kind | Source | Source detail | Target |
|---|---|---|---|
| `node-spring` | [node](../java-spring-conversion/sources/node/overview.md) | [inventory](../java-spring-conversion/sources/node/inventory.md), [oracle](../java-spring-conversion/sources/node/oracle.md), [capabilities](../java-spring-conversion/sources/node/capabilities.md), [rules](../java-spring-conversion/sources/node/mapping-rules.md) | spring |
| `dotnet-spring` | [dotnet](../java-spring-conversion/sources/dotnet/overview.md) | [inventory](../java-spring-conversion/sources/dotnet/inventory.md), [oracle](../java-spring-conversion/sources/dotnet/oracle.md), [capabilities](../java-spring-conversion/sources/dotnet/capabilities.md), [rules](../java-spring-conversion/sources/dotnet/mapping-rules.md), [MongoDB](../java-spring-conversion/sources/dotnet/mongo-to-postgres.md) | spring |
| `appian-spring` | [appian-logic](../java-spring-conversion/sources/appian-logic/overview.md) | [inventory](../java-spring-conversion/sources/appian-logic/inventory.md), [oracle](../java-spring-conversion/sources/appian-logic/oracle.md), [capabilities](../java-spring-conversion/sources/appian-logic/capabilities.md), [rules](../java-spring-conversion/sources/appian-logic/mapping-rules.md), [schema](../java-spring-conversion/sources/appian-logic/schema-from-datatypes.md), [processes](../java-spring-conversion/sources/appian-logic/process-to-bpmn.md), [rule cases](../java-spring-conversion/sources/appian-logic/rule-cases.md) | spring |
| `appian-angular` | [appian-ui](sources/appian-ui/overview.md) | [inventory](sources/appian-ui/inventory.md), [oracle](sources/appian-ui/oracle.md), [capabilities](sources/appian-ui/capabilities.md), [rules](sources/appian-ui/mapping-rules.md), [upstream](sources/appian-ui/upstream.md) | angular |
| `react-angular` | [react](sources/react/overview.md) | [inventory](sources/react/inventory.md), [oracle](sources/react/oracle.md), [capabilities](sources/react/capabilities.md), [rules](sources/react/mapping-rules.md) | angular |

Targets: [spring](../java-spring-conversion/targets/spring/overview.md) with [layout](../java-spring-conversion/targets/spring/layout.md),
[code style](../java-spring-conversion/targets/spring/code-style.md) and [Gradle baseline](../java-spring-conversion/targets/spring/gradle-baseline.md); [angular](targets/angular/overview.md) with
[scaffold detail](targets/angular/scaffold.md).

## Invariants (every stage, every kind)

- **The request sets the scope.** Never convert less than asked. Whole application means every endpoint, function, rule
  and job; the [logic ledger](references/logic-ledger.md) counts them, and a backend cannot reach `done` with a gap.
- **Business exact, HTTP native** (backends). Routes, status codes, JSON, rules and messages match the original; what the
  framework decides about HTTP is Spring's normal behaviour, listed in the report, never imitated in code.
- **Oracle first.** No conversion before the oracle (the tests that decide correctness) exists and its checkpoint is
  written. Converters never edit oracle files; only the oracle stage does, and each change is logged with a reason.
- **A .NET original is never started, built or tested**, here or in a container: no `dotnet` command. Its contract comes
  from recordings or the code (`<spring>/sources/dotnet/oracle.md`).
- **Source is read-only evidence.** Work in the target folder on branch `conv/<slice>` (or a worktree). Test ids
  may be added only in the working copy that the oracle runs on, never in the original tree. The prerequisites stage
  writes a source fingerprint with `scripts/source-integrity.mjs write`; review/report check it. Source drift after
  the oracle checkpoint refreshes discovery/oracle when safe, or blocks when a safe refresh path is unavailable.
- **One side only.** A frontend slice converts client code, a backend slice converts server code. Files of the
  other side go to `handoff.json` and are context, never units.
- **Decisions are evidence.** Dependency choices use [05-decide](stages/05-decide.md) and are recorded.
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
- **Lessons.** Load [lessons](references/lessons.md) before conversion and repair; add a lesson when a
  failure repeats.

## References

- State: [run state, files and gates](references/run-state.md), [source integrity](references/source-integrity.md),
  templates in `templates/` (`run.json`, `gate.md`, `conversion.profile.yaml`, [decision record](templates/decision-record.md),
  [gate](templates/gate.md))
- Intake, oracle: [detection](references/detection.md), [test assessment](references/test-assessment.md),
  [oracle gates](references/oracle-gates.md), [external recording](references/external-recording.md)
- Decide, plan: [scoring](references/scoring.md), [work units](references/work-units.md), [test plan](references/test-plan.md)
- Convert: [context pack](references/context-pack.md), [unit checks](references/unit-checks.md), [seed lessons](references/seed-lessons.md)
- Verify, quality: [record and replay](references/replay.md), [contract compare](references/contract-compare.md), [triage](references/triage.md),
  [quality gates](references/quality-gates.md), [test authoring](references/test-authoring.md)
- Review, report: [context review](references/context-review.md), [API and security review](references/api-security-review.md),
  [report format](references/report-format.md)
- Scripts (Node 20+ and Python 3.9+, no dependencies): `scripts/conv-state.mjs init|close|validate|next|sequence|reset`,
  `scripts/source-integrity.mjs write|check|status`; the others are named in the stage that runs them.
