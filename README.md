# knab-ai-sdlc-agents

Shared team capability library for daily software delivery and migrations. Any
team member can use any role: a business analyst can use developer expertise,
and a Java developer can use business analyst or solution architect expertise.
Role selection does not grant approval, merge, deployment, or credential authority.

## Start here

- [Architecture and implementation plan](docs/IMPLEMENTATION_PLAN.md): agreed
  design, native skill-loading fix, Jenkins integration, phases, and release gates.
- [Team onboarding and usage guide](docs/TEAM_GUIDE.md): local integration,
  role switching, safe handoffs, headless requests, and troubleshooting.

Exactly two execution modes are planned: interactive GitHub Copilot Desktop/CLI,
and the headless dmtools-dart AI SDLC factory invoking Copilot CLI on Jenkins.
GitHub hosts source, pull requests, and reviews; Jenkins owns pipelines and CI/CD.
**Team members do not install or run dmtools locally.** Local work uses Copilot
Desktop/CLI directly; factory execution and reproduction stay on Jenkins.

The planned catalog also includes **`ai-sdlc-factory-agent`**, with focused skills
for factory design, authoring, Jenkins integration, context engineering,
operations, governance, and token/spend observation. It provides expertise;
dmtools/Jenkins retain deterministic orchestration and execution authority.

## Current status

This checkout contains shared instruction Markdown under `instructions\common`
and `instructions\java`, plus
`skills\java\java-best-practices\SKILL.md`. Existing consumer integration uses a
`.knab-agents` checkout and dmtools `cliPrompts` file injection. That is **not**
native skill discovery or progressive context loading.

These documents describe the target and work still required. This documentation
change does not implement role agents (including the factory specialist), a
native installer, runtime fixes, a release, or Jenkins jobs.
**Java builds use Gradle**, through the committed
Gradle Wrapper. Existing Java instructions also contain an opinionated Azure
target; it is not a universal project default.

The target materializes a pinned shared payload into each project's native
`.github\agents`, `.github\skills`, and scoped `.github\instructions` locations,
without overwriting project-owned instructions. Project requirements,
architecture, build commands, gates, and tracker configuration remain in the
consumer repository.

No custom YAML profiles or composition parser are needed: select native agents
(including a lean Java developer entrypoint) that use shared skills and scoped
instructions. Local payload identity does not require a headless runtime lock.
