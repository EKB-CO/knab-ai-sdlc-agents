# Workspace conventions

Artifacts live under `<workspace>/<id>-<name>/` (workspace from `migration.config.json`).
Stage directories: `00-intake`, `01-discovery`, `02-inventory`, `03-requirements`,
`04-architecture`, `05-test-strategy`, `06-plan`, `07-implementation`, `08-format`,
`09-quality`, `10-handover`. Each stage also writes `result.json` (see
[execution](execution.md)). Artifact templates are in `../templates/artifacts/`.

Where this document and the consumer's approved configuration disagree, the
configuration and [stage contract](stages.json) win.

## Identifiers
`WU-###` work unit, `F-###` feature, `R-###` requirement, `C-###` component,
`ADR-###` decision, `T-###` task, `Q-###` open question. IDs are unique,
zero-padded, never reused and never renumbered. Every artifact cites the upstream
IDs it derives from: a task cites `F`/`R`/`C`, a component cites `F`/`R`, a
requirement cites `F`.

## Statuses
- Stage result: `completed`, `awaiting-approval`, `blocked`, `skipped` (per contract).
- Task: `todo`, `in-progress`, `blocked`, `done`.
- Parity: `proven`, `proven-with-deviation`, `unproven`.

## Writing artifacts
- Markdown, written for a reader who has not seen the conversation. Short and factual.
- Mark assumptions `assumption:` and inferred facts `inferred`. Unknowns become
  open questions (`Q-###`) with impact, proposed default and an owner.
- Diagrams are Mermaid. Update artifacts in place; leave no stale copies.
- Cite `path:line` for every claim about source behaviour.

## Hand-off between stages
A stage treats earlier artifacts as the source of truth. If one is wrong or
incomplete, record the issue and route back to the owning stage; do not silently
work around it. Re-running an earlier stage invalidates downstream artifacts that
depend on it: list them as possibly stale.
