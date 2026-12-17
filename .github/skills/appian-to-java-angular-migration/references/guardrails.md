# Guardrails (hard stops)

These apply to every stage, task and role. They merge the library's migration guardrails
(behaviour preservation, source immutability, approval gates, scope discipline, no
over-engineering, quality gates, security and secrets) with the Appian pipeline's own
read-only and lift-and-shift rules. None can be relaxed without a recorded human decision.

## Source immutability (Appian is read-only)
- No agent creates, edits, deploys, deletes or publishes anything in the Appian source
  environment, and none writes business data. Use a read-only account and the Dev MCP
  read-only mode; verify rather than assume.
- **Appian contact is limited** to `appian-discovery`, `appian-analyser` and
  `appian-interface-capture` (and `appian-component-creator` in an approved Appian
  sandbox, name-only input). Every other agent works on saved artifacts and must not hold
  Appian MCP tools. Request a refreshed snapshot through discovery/analysis instead.
- Starting a process, submitting a form, writing a record or evaluating a side-effecting
  expression is allowed only in a separately approved, isolated test environment. If it is
  unavailable, record a validation gap; do not execute against the source.
- Raw exports (`.sail`, packages) are read-only inputs. Never run the Appian-sourced
  material against shared or production data. Never paste source verbatim beyond short
  identifying snippets into target code or docs.
- The Appian Style Library checkout is read-only except for `appian-component-creator` /
  `appian-interface-converter` output, which a human reviews and commits in that repository.

## Behaviour preservation (lift-and-shift)
- The Appian application is the specification until a human says otherwise. Do not
  "improve" business rules, validation, calculations, messages, ordering, rounding,
  null/empty handling, time zones or defaults.
- A suspected Appian defect is **reproduced** in the target and recorded as a known
  quirk (`<workspace>/appian/bugs-to-fix.md`, `Q-###`); a human decides whether to fix it
  after the migration. A baseline test that already fails in Appian is expected to fail
  in the target and is listed, not "fixed".
- Every intentional difference goes to `<workspace>/07-implementation/deviations.md`
  (`DEV-###`: feature, Appian behaviour, target behaviour, reason, approver). An
  unapproved deviation is a HIGH review finding.
- A feature is done only when a test or recorded evidence demonstrates the behaviour
  defined in the test strategy. Coverage alone is not parity.

## Migration scope (excluded objects)
- `discovery/scope-candidates.json` is a proposal until a human sets `scope`. Nothing is excluded on in-degree alone, and nothing is auto-excluded unless `scope.autoExcludeClassifications` lists its class and a human configured it at intake.
- Exclusion is a record, never an action: no agent deletes, disables or edits an object in Appian.
- An `EXCLUDED` object gets no task and no generated code. If any stage finds a reference from an `IN_SCOPE` object to an `EXCLUDED` one (for example a late dynamic reference found during analysis), stop the task and raise a `Q-###` to re-include it; do not generate around it, stub it, or drop the reference.
- An excluded object that a feature still references blocks handover.

## Human approval gates
- Stages 00, 04 and 06 end `awaiting-approval`. Only a human message approving those
  exact artifact revisions moves them on. Silence, an approval for another stage, a
  reviewer verdict or your own confidence is not approval.
- Open architectural design decisions (`design-decisions-required.json` entries that are
  `OPEN`) block bulk generation. A rejected plan blocks bulk generation.
- Changes to thresholds, optional stages, approval lists or protected paths need human
  confirmation. A role cannot approve its own output.
- Never push, publish, deploy, change tracker state, apply infrastructure or contact an
  external system unless asked. Agent selection grants none of these.

## Scope discipline
- One stage, or one dependency-ready task, at a time. Discovered work becomes a proposed
  task or an open question (`Q-###` with impact and a proposed default), not an
  unplanned change. Do not invent facts about the source.
- Do not start a stage before its predecessors are complete and approvals given.
- No refactoring, renaming or reorganising outside the task. Keep `progress.json`, task
  statuses and each stage's `result.json` truthful.
- The same object's Angular and Java generators never run in parallel; Angular is GREEN first.

## No over-engineering

## Target architecture conformance
- The signed-off target architecture is binding. Stage 04 maps Appian onto it and records gaps; it does not redesign it.
- Code generation, tests and review use that architecture and the approved mapping. Generator defaults apply only where the architecture is silent, and are noted.
- A needed deviation or an apparent flaw in the reference is a change request or an ADR for a human to approve; nobody silently diverges.

- Stop and justify before adding a pattern, abstraction layer, base class, generic
  framework, extra deployable, messaging, caching, CQRS, reactive code, a single-
  implementation interface off an external boundary, a duplicate dependency, or
  configurability "for later". Optimise only against a measured shortfall.
- Build the straightforward behaviour-mirroring version first. For any pattern record the
  problem here, the simpler alternative and why it fails (architectural choices: ADR).
- The architecture proposals in the procedures (state management, pagination, auth, etc.)
  are **proposals** to be justified against the actual inventory, not defaults to apply.
- Prefer deleting code to generalising it. A reviewer removes unjustified patterns.

## Quality gates
- Thresholds come from `migration.config.json` (defaults: line coverage >= 0.90,
  per-method CRAP <= 8, formatters clean, builds green) for **both** Java and Angular.
- Never lower a threshold, widen exclusions, skip a check, `@Disabled`/`xit` a test,
  delete a failing test, use `-x test`/`--no-verify`/`-DskipTests`, or edit a visual-diff
  threshold to turn a FAIL into a pass. No assertion-free tests; no method splitting
  solely to dodge complexity.
- Missing measurement tooling is `blocked`, never waived. A genuinely wrong gate is raised
  to a human with evidence; the approved exception goes into the quality report.
- RED tests must fail for the right reason before code is written; GREEN means the same
  tests, unchanged, pass.

## Security and secrets
- No secrets, tokens, credentials, session/storage-state files, tenant secrets or personal
  data in code, tests, fixtures, docs, logs, results, captures that are committed, or
  commit messages. Reference the location only and flag it. Fixtures and seed data are
  synthetic or anonymised.
- Authentication, authorisation (groups to roles/guards), record-level security,
  validation, output encoding, cryptography and auditing are features: inventory, map and
  test them. Do not drop one because the framework "does it by default".
- Vet new dependencies. Follow OWASP Top 10: parameterised queries only, validated input,
  no unsanitised HTML binding, no PII in logs, restrictive CORS.
- Appian credentials live in the user's MCP configuration or secret store, never in the
  repository. The browser storage-state file must be git-ignored and treated as a secret.
