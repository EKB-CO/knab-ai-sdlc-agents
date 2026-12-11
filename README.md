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

Two execution modes: local interactive GitHub Copilot Desktop/CLI, and the
headless factory on approved CI workers. GitHub hosts source, PRs and reviews;
the factory specialist supports GitHub Actions and Jenkins integration with
explicit stage ownership. Jenkins remains the delivery CI/CD target.
**Team members do not install or run dmtools locally.**

## First native agent

**[ai-sdlc-factory-agent](.github/agents/ai-sdlc-factory-agent.agent.md)** is
implemented as a local-only Copilot entrypoint for any team member to design,
configure, extend or diagnose the headless factory using DM.AI knowledge,
GitHub Actions/Jenkins, Jira, Confluence and Copilot.

It uses **[dmtools-dart](.github/skills/dmtools-dart/SKILL.md)** by default and
**[dmtools-java](.github/skills/dmtools-java/SKILL.md)** for an explicitly
requested Java runtime switch/comparison. Its complete **13-skill catalog** has
demand-loaded references; selecting the agent does not load every skill.
This agent must not be selected by headless runners.

| Factory task | Native skill |
|---|---|
| Architecture and ownership | [dmtools-factory-architecture](.github/skills/dmtools-factory-architecture/SKILL.md) |
| Runner/pack/action authoring | [dmtools-agent-authoring](.github/skills/dmtools-agent-authoring/SKILL.md) |
| Security and governance | [ai-sdlc-security-governance](.github/skills/ai-sdlc-security-governance/SKILL.md) |
| Progressive loading and context | [ai-context-engineering](.github/skills/ai-context-engineering/SKILL.md) |
| Native asset scaffolding | [agent-repo-scaffolding](.github/skills/agent-repo-scaffolding/SKILL.md) |
| Stage/worker orchestration | [agentic-orchestration-patterns](.github/skills/agentic-orchestration-patterns/SKILL.md) |
| Actions/Jenkins pipeline integration | [github-actions-sdlc-pipeline](.github/skills/github-actions-sdlc-pipeline/SKILL.md) |
| Operations and recovery | [factory-ops-troubleshooting](.github/skills/factory-ops-troubleshooting/SKILL.md) |
| Jira/Confluence/GitHub mappings | [sdlc-tracker-integrations](.github/skills/sdlc-tracker-integrations/SKILL.md) |
| Usage without required results | [token-burn-monitoring](.github/skills/token-burn-monitoring/SKILL.md) |
| Usage/cost rollups | [token-spend-tracking](.github/skills/token-spend-tracking/SKILL.md) |

The spend skill includes an offline Python report script and synthetic tests.
It has no network or dmtools dependency; missing metrics/prices remain explicit,
and calculated token cost is not actual provider billing.

Open this repository in Copilot Desktop and select the agent in the picker,
or start `copilot` here and select it through `/agent`. Restart/reload the
client after adding native files if necessary. Then give an ordinary task:

```text
Design the factory setup for our GitHub repository with Jenkins delivery gates,
GitHub Actions integration, Jira lifecycle and Confluence handoff artifacts.
Use dmtools-dart and Copilot. Save the proposed configuration and validation plan.
Do not run dmtools locally, dispatch jobs or publish external changes.
```

To use this agent in another project, place its `.agent.md` file and complete
13-skill bundle in that project's native `.github` locations, preserving
existing files. A library checkout alone is not discovery in another project.
Do not copy this local-only agent into a headless worker catalog. No installer
is delivered yet; client discovery/invocation must be checked in the chosen client.

## Folder structure

```text
.github\
  agents\ai-sdlc-factory-agent.agent.md
  skills\
    dmtools-dart\SKILL.md
    dmtools-dart\references\runtime-setup.md
    dmtools-java\SKILL.md
    dmtools-java\references\runtime-setup.md
    <11-focused-skills>\SKILL.md
    <11-focused-skills>\references\...
    token-spend-tracking\scripts\...
    token-spend-tracking\fixtures\ledger.json
    java-best-practices\SKILL.md
  instructions\
    common.instructions.md
    java.instructions.md
    native-assets.instructions.md
    common\scope_and_git_hygiene.md
    java\*.md                    demand-loaded supporting guides
docs\                           implementation plan and team guide
migrations\net-to-java\          future direction-specific knowledge
migrations\react-to-angular\
specs\                          future artifact contracts
```

The future-content directories contain README scope notes, not implemented
procedures, installers or validators.

Technical stack knowledge belongs in relevant skills' demand-loaded references.
There are no separate `stacks` or `adapters` directories; headless provider
integration changes belong in dmtools-dart and its effective wrappers.

## Current status

All shared agents, skills and instructions now live under `.github`; the old
root `skills` and `instructions` trees have been moved. There are 13 factory
skills plus the native
[java-best-practices](.github/skills/java-best-practices/SKILL.md) stack skill.
The short native instruction files are separate from long demand-loaded guides;
see [instruction layout](.github/instructions/README.md).

Legacy consumers referencing removed root paths must update their integration.
Their existing `.knab-agents` checkout/`cliPrompts` file injection is **not**
native discovery; do not repair it by stuffing the moved skill bodies into prompts.
Include linked supporting files when copying native bundles, and preserve
consumer-owned instructions. This move does not change external runner configs.

The first native agent and its 13 skills are now source files in this repository.
Other role agents, runtime fixes, an installer/release and CI jobs remain pending.
No dmtools runtime or live factory pipeline has been installed or executed.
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
