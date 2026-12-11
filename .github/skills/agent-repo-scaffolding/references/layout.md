# Layout and ownership

Local Copilot assets:

```text
.github\
  agents\<name>.agent.md
  skills\<name>\
    SKILL.md
    references\...
    templates\...
    scripts\...
  instructions\*.instructions.md
  copilot-instructions.md           project-owned, preserve
<project-artifacts>\                requirements/ADRs/handoffs
<shared-payload-manifest>\          revision/checksums/owned files
```

Separately, CI maintainers may track `.dmtools` runners/configs/gates, trusted
Actions/Jenkins pipeline files and a headless runtime lock in the same repo.
Those files are not installed/executed as part of local Copilot onboarding.
Do not expose the local-only factory agent as a headless worker.

Use native agent metadata verified for the selected Copilot client; do not copy
reference `readOnly`, `modelRole` or tool names from another harness. Skill
frontmatter needs a unique folder-matching name and task-oriented description.
Keep procedures short and references one level away when possible.

Shared library content is product-agnostic. Product requirements, cloud/build
choices, gate tasks, tracker statuses and job IDs stay in project artifacts.
Java source builds use Gradle. No custom profile/parser/composition schema.

Classify files as managed, seed/manual or explicitly owned marked blocks.
Dry-run changes, fail on conflicts/missing dependencies, preserve licenses,
and do not delete unowned files. Minimal sync is not a competing orchestrator.

Deterministic scripts need clear schemas, nonzero invalid-input exits, tests,
explicit write scope and no network/credential side effects by default.
Follow the target's toolchain instead of importing reference dependencies.
Upstream templates/generators are lookup candidates, not permission to copy
unlicensed code or proof their flags/stubs work in the selected runtime.
