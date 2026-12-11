---
name: github-actions-sdlc-pipeline
description: Design or extend GitHub Actions factory integration, reusable workflow pins, dispatch/status contracts and Jenkins handoffs with Jira/Confluence/Copilot. Use for workflow bootstrap, trigger or permission changes; preserve explicit CI ownership and protected approval gates.
---

# GitHub Actions factory integration

1. Establish the project's tracker, Actions/Jenkins ownership, runtime, provider,
   exact revision checks, publishing identity and required human gates.
2. Read [pipeline design](references/pipeline.md) when drafting workflow/dispatch
   changes. Inspect actual pinned workflow/generator contracts; no invented inputs.
3. Prefer existing supported templates and thin callers with immutable pins.
   Keep project specifics in project configuration; no duplicate lifecycle loop.
4. Map minimum permissions/secret references and trusted-code boundaries. Do
   not reduce review requirements or accept agent labels as approval authority.
5. Provide configuration and authorized isolated headless verification steps.
   Do not install/run dmtools locally, enable schedules, dispatch live workflows,
   set secrets, change branch protection or merge without explicit authorization.

Output: stage/trigger ownership, scoped workflow proposal, pin/secret-name
requirements and exact-HEAD validation/rollout/rollback checklist.
