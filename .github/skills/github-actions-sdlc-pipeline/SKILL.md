---
name: github-actions-sdlc-pipeline
description: Design or extend the GitHub Actions factory integration (Linux runners, Jira, Copilot, dmtools-dart): the shipped knab reusable workflows, vendored vs referenced use, trigger/permission/pin contracts and Jenkins handoffs. Use for workflow changes or review; to install the pipeline into a repository use client-repo-onboarding.
---

# GitHub Actions factory integration

1. Establish the project's tracker, Actions/Jenkins ownership, runtime, provider,
   exact revision checks, publishing identity and required human gates.
2. Start from the shipped workflows: `.github/workflows/knab-jira-teammate.yml`, `knab-jira-sm.yml`,
   `knab-jira-rework-signal.yml` (reusable, Linux runners, bash only) with scripts in `scripts/pipeline/`
   and stub/runner templates in `templates/client-repo/`. Read [pipeline design](references/pipeline.md)
   for contracts and the two consumption modes. No invented inputs: read the workflow's `workflow_call` block.
3. Keep project specifics in the project: stubs, `.dmtools/config.js`, stack runners, ci-gate instruction.
   Managed vs seed ownership is defined in `client-repo-onboarding`; do not duplicate lifecycle loops.
4. Map minimum permissions/secret references and trusted-code boundaries. Do
   not reduce review requirements or accept agent labels as approval authority.
5. Provide configuration and authorized isolated headless verification steps.
   Do not install/run dmtools locally, enable schedules, dispatch live workflows,
   set secrets, change branch protection or merge without explicit authorization.
   Jenkins is not covered by the shipped workflows; design it separately.

Output: stage/trigger ownership, scoped workflow proposal, pin/secret-name
requirements and exact-HEAD validation/rollout/rollback checklist.
