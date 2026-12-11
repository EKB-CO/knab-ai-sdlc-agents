# Architecture map

| Layer | Responsibility |
|---|---|
| Local Copilot | Select native `.agent.md` expertise; discover/invoke relevant skills and supporting artifacts |
| Shared library | Lean roles, procedures, scoped instructions, portable references/templates and ownership-safe packaging |
| dmtools-dart | Selected Dart/QuickJS orchestration, job/config/tool surface; verify parity and provider route |
| Java DM.AI | Explicit alternative runtime/behavioral knowledge; Java/GraalJS-specific capabilities need separate verification |
| Agent packs | Runner configs, deterministic guards/actions, provider wrappers and output contracts |
| Actions/Jenkins | Approved stage dispatch/isolated execution, deterministic gates, artifacts and status reconciliation |
| GitHub | Source, exact PR identity, reviews and protection |
| Jira/Confluence | Project-selected lifecycle, requirements/decisions and durable handoffs |

A native custom agent is Markdown. A dmtools `Teammate`/`JSRunner` job is JSON
plus runtime/actions. The personal reference's "no agent Markdown" applies to
its job model, not native Copilot. Avoid conflating those surfaces.

Typical headless leg: eligibility/lock -> staged inputs -> configured provider
-> validated outputs -> authorized publication/transition -> lock release.
State is explicit tracker/SCM/artifact facts, not a shared chat session.
Scheduler reconciliation is deterministic and idempotent.

Reference implementations include Jira SM and GitHub-label machine loops.
Jira refinement and GitHub PR delivery may coexist with explicit ownership and
mapping; do not impose reference statuses, issue types or GitHub Issues.
Reference `localExecution` means execution inside an orchestration process,
not permission to install dmtools on a teammate's machine.

## Source-of-truth lookup

- Selected runtime: pinned README, instructions, config reader, CLI/job runner,
  JS bridge, pack resolver and command builder.
- Pack: pinned `dmtools-agents` configs, JS, validators, generated docs/snapshots
  and provider scripts. Verify generator/version contracts.
- Actions: pinned `dmtools-agentic-workflows` actual workflows and caller templates.
- Jenkins: actual job/pipeline and dispatch/status adapter; MCP tool presence
  alone is not lifecycle integration.
- Copilot: selected client documentation and observed actual native behavior.

fa ecosystem docs can inform design but do not impose a harness, failover queue,
session/memory format or token accounting on this native Copilot target.
Record immutable identities and claim confidence; do not infer completed
integration from matching directory names or planned contracts.
