# Guardrails (hard stops)

These apply to every stage and task. They restate and extend the rules in
`SKILL.md`; none can be relaxed without a recorded human decision.

## Behaviour preservation
The .NET code is the specification until a human says otherwise.
- Do not "improve" business rules, validation, calculations, messages, ordering,
  rounding, time-zone handling or defaults.
- A suspected .NET bug is **reproduced** in Java and recorded as a quirk (`Q-###`);
  a human decides whether to fix it.
- Every intentional difference goes to `07-implementation/deviations.md`:
  ID, feature, .NET behaviour, Java behaviour, reason, approver. Unapproved
  deviations are findings.
- A feature is done only when a test demonstrates the behaviour defined in the
  test strategy. See [pitfalls](pitfalls.md) and [parity](parity.md).

## Source immutability
- Never edit, move, reformat, delete or commit files under the configured source path.
- Never run, build, restore or test the .NET system, here, in a scratch copy or in a
  container: no `dotnet` command. It does not run on macOS or Linux; read it as text.
  Observed behaviour comes only from recordings the consumer supplies.
- Do not paste source files verbatim into Java comments or docs beyond short
  identifying snippets.

## Human approval gates
- Stages 00, 04, 06 end `awaiting-approval`. Silence, an approval for another
  stage, or your own confidence is not approval.
- Changes to thresholds, optional stages or approval lists need human confirmation.
- Blocked on a decision only a human can make: record it as a blocker; never guess.

## Scope discipline
- One stage or one dependency-ready task at a time. Do only what it defines;
  discovered work becomes a proposed task or open question.
- Do not start a stage before predecessors are complete and approvals are given.
- No refactoring, renaming or reorganising outside the task.
- Missing information: open question with impact and proposed default; do not invent facts.
- A task is `done` only when every definition-of-done item is verified.

## No over-engineering
Stop and justify before introducing any of: a design pattern, abstraction layer,
base class or generic framework; multiple deployables, messaging, event sourcing,
CQRS, caching, reactive code or custom thread management; an interface with one
implementation not on an external boundary; a dependency the framework/JDK
already covers; configurability "for later"; performance work without a measured
shortfall against a stated requirement.
- Build the straightforward behaviour-mirroring version first.
- For any pattern write one sentence: problem here, simpler alternative, why it
  fails. Architectural choices need an ADR.
- Prefer deleting code to generalising. A reviewer removes unjustified patterns.

## Quality gates
- Coverage and CRAP thresholds come from the approved configuration (defaults:
  line coverage >= 0.90, per-method CRAP <= 8). Formatter clean, build green.
- Never lower a threshold, widen exclusions, skip a check, add `@Disabled`, delete
  a failing test, or use `-x test`/`--no-verify` to pass a gate.
- Do not game metrics: no assertion-free tests, no splitting methods only to dodge
  complexity. Fix the cause. A genuinely wrong gate is raised to a human and the
  approved exception recorded in the quality report.
- Missing measurement tooling is `blocked`, never waived.

## Security and secrets
- No secrets, tokens, credentialed connection strings, keys or personal data in
  code, tests, docs, logs, results or commits. If found in the .NET source,
  reference the location only and flag it. Test data is synthetic.
- Authentication, authorisation, validation, output encoding, cryptography and
  auditing are features: inventory, map and test them. Do not drop a control
  because the Java framework "does it by default" without verifying.
- Do not weaken cryptography; replacing deprecated algorithms needs an approved deviation.
- Vet new dependencies for maintenance and known vulnerabilities. Follow OWASP Top 10.
