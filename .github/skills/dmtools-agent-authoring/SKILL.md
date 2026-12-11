---
name: dmtools-agent-authoring
description: Author or extend headless dmtools runner JSON, inherited packs, pre/post actions and output contracts for the AI SDLC factory. Use when adding a leg, changing prompt assembly or editing project factory configuration. Design locally with Copilot; validate dmtools execution only on approved CI workers.
---

# dmtools agent authoring

A native Copilot agent is not a dmtools job: `.agent.md` selects expertise;
runner JSON and deterministic actions define headless execution. The factory
specialist remains local-only and must not be selected as a worker.

1. Establish runtime (Dart by default), requested stage, input/output contract,
   project configuration and approved pack revision. Read nearest existing
   runner and inherited effective configuration before adding a variant.
2. For inheritance, prompt/action or JS changes, read
   [authoring reference](references/authoring.md) on demand.
3. Keep shared pack behavior product-agnostic; project names, gates, statuses and
   secrets references belong in project configuration. Preserve existing callers
   and output shapes. Do not create YAML profiles or a competing orchestrator.
4. Use a small runtime bridge, not `SKILL.md` bodies in `cliPrompts`. Required
   native skill invocation and permissions need real provider-route verification.
5. Add focused tests and deterministic output validation using the target repo's
   patterns. Provide worker-side test/reproduction steps; do not run dmtools locally
   or dispatch jobs without authorization.

Output: scoped runner/action changes, effective inheritance/prompt map, input/
output contract, focused tests and an explicit CI validation/approval handoff.
