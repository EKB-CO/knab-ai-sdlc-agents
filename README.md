# knab-ai-sdlc-agents

Shared team capability library for daily software delivery and migrations. Any
team member can use any role: a business analyst can use developer expertise,
and a Java developer can use business analyst or solution architect expertise.
Role selection does not grant approval, merge, deployment, or credential authority.

## Start here

- [Architecture and implementation plan](docs/IMPLEMENTATION_PLAN.md): agreed
  design, native skill-loading fix, Jenkins integration, phases, and release gates.
- [Team onboarding and usage guide](docs/TEAM_GUIDE.md): example-driven user-level
  or repository-only setup, project context, agent usage and troubleshooting.

## Quick start

1. Clone this library and install it, for all your projects (`user`) or for one project (`repository`):

   ```bash
   library="$HOME/repos/knab-ai-sdlc-agents"
   git clone https://github.com/Ilyankova-CO/knab-ai-sdlc-agents.git "$library"

   bash "$library/scripts/install-local-assets.sh" user
   # or, for one project:
   bash "$library/scripts/install-local-assets.sh" repository "$HOME/repos/payments-service"
   ```

   On Windows use `scripts\install-local-assets.ps1` ([commands](docs/TEAM_GUIDE.md#3-choose-where-to-install-agents-and-complete-skill-folders)).
2. Open your **application** repository, start `copilot`, and pick an agent with `/agent`.
3. Describe the work in plain words.

| I want to... | Agent |
|---|---|
| Change or fix Java code | `java-developer` |
| Review a Java pull request | `java-reviewer` ([needs extra files locally](docs/TEAM_GUIDE.md#which-java-agent-do-i-use)) |
| Convert Node, .NET or Appian logic to Spring Boot, or React to Angular | `conv-lead` |
| Migrate .NET to Java with human approval between stages | `net-to-java-migration` |
| Migrate Appian to Java and Angular with human approval between stages | `appian-to-java-angular-migration` |
| Analyse an Appian application and write user stories | `appian-inventory-coordinator`, then `appian-stories-coordinator` |
| Design the headless factory | `ai-sdlc-factory-agent` |

The assets are in two folders, `.github/` (shared) and `java/` (Java team). The installer combines them, so you run one
command. To update, pull this library and run the same command again. Example prompts for Java work:
[team guide](docs/TEAM_GUIDE.md#which-java-agent-do-i-use).

## How it runs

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
requested Java runtime switch/comparison. Its complete **14-skill catalog** has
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

To use this agent across projects, install its `.agent.md` file and complete
14-skill bundle under your home `.copilot\agents` and `.copilot\skills`.
Alternatively, use one project's `.github\agents` and `.github\skills`.
Keep project-specific skills/instructions/specs in the project and preserve
existing files. A library checkout alone is not discovery in another project.
Headless mode never copies this local-only agent. Use the
[team guide's copy scripts](docs/TEAM_GUIDE.md) for personal or repository scope;
client discovery/invocation must still be checked in the chosen client.

## Java and Spring module

The Java team owns the Java and Spring agents and skills, including `java-spring-conversion`, the Spring side of the
conversion kit. They live in [`java/`](java/README.md); the installers combine that folder with `.github/`.
See [which Java agent to use](docs/TEAM_GUIDE.md#which-java-agent-do-i-use) and
[what belongs to the module and how to change it](docs/JAVA_MODULE.md).

## Appian-to-Angular capability

The `appian-component-creator` and `appian-interface-converter` agents and the
`appian-style-library` skill convert Appian SAIL to Angular inside a project that
contains the Appian Style library. See the [guide](migrations/appian-to-angular/README.md).

## Appian-to-Java+Angular migration pipeline

The `appian-to-java-angular-migration` agent and skill run the full SDLC (stages 00-10) for migrating an
Appian application: read-only Appian evidence agents (`appian-discovery`, `appian-analyser`,
`appian-interface-capture`), independent `appian-migration-reviewer`, `angular-developer` plus
`java-developer`, and the generic role agents `business-analyst`, `solutions-architect`, `technical-lead`,
`qa-engineer`, `devops-engineer` under shared guardrails, approval gates and quality gates. See the
[usage guide](migrations/appian-to-java-angular/README.md) and the
[merge analysis](docs/APPIAN-PIPELINE-MERGE.md). Interactive only; not copied by headless mode.

## Appian BA analysis capability

The `appian-inventory`, `appian-inventory-coordinator`, `appian-stories-coordinator` and
`appian-verification-coordinator` agents (plus their subagents) and the `appian-ba-analysis` skill
produce the technology-neutral inventory, Known Issue registry, user stories and independent
verification of an Appian application before migration. Interactive team use only; not copied by
headless mode. See the [guide](migrations/appian-ba-analysis/README.md). It is deliberately
separate from the migration pipeline above: both analyse the same source to give the team
different angles, with no shared artifacts.

## Appian migration QA

The interactive [`appian-qa-testing` skill](migrations/appian-qa-testing/README.md)
starts at the BA S8 release. Its `appian-qa-*` agents design and independently
review BDD cases, bind one independently reviewed Playwright suite to Appian
and Java/Angular, and
prepare execution and traceability reports. QA hands source discrepancies back
to BA for reconciliation. The local assets are excluded from headless installs.

## .NET-to-Java migration capability

The native `net-to-java-migration` agent and self-contained skill now provide
migration stages, bundled contracts/templates, semantic parity guidance and
offline tooling. See the [migration guide](migrations/net-to-java/README.md).
Local installers include them automatically. The bundled
[headless adapter](java/skills/net-to-java-migration/references/headless.md)
generates a standalone nonpublishing Teammate job and implements bounded native
invocation, prerequisite/approval-receipt checks, source safeguards and retry
archives. Its mock integration is verified; real provider/CI execution, protected
mounts and independent project checks remain consumer-owned.

## Three layers: library, repository, runner wiring

| Layer | Where | Owns |
|---|---|---|
| Shared library (this repo) | Locally: user level (`~\.copilot`) via `install-local-assets`. In CI: **headless mode** | Reusable agents, skills, instructions for every project |
| Repository `.github` | Committed in the consumer repo; used locally and headless | Repo-specific agents, skills, instructions (for example a CI-gate rule) |
| `.dmtools` | Committed in the consumer repo | Runner/pipeline wiring only: runners, `config.js`, small headless-runtime prompt, scripts |

### Headless mode

```bash
bash scripts/install-local-assets.sh headless PROJECT_PATH [--exclude NAME]... [--dry-run]
```

```powershell
& scripts\install-local-assets.ps1 -Scope Headless -RepositoryPath PROJECT_PATH [-Exclude NAME,...] [-DryRun]
```

CI runs this after cloning the library, so a headless leg sees the same native
`.github` layout a developer has locally; no skill body is pasted into prompts.
It copies the whole catalog (agents, skills, instructions from `.github` and `java`) into `PROJECT/.github`
except entries in [`.github/headless-excluded.txt`](.github/headless-excluded.txt)
(the local-only `ai-sdlc-factory-agent`, its 14 factory skills and library-maintenance
notes) and any `--exclude` names (for example `net-to-java-migration`). It never parses
agents to resolve skills.

- **Repo wins.** If the project already tracks a same-named path, that path is skipped
  and reported as a warning; it is never overwritten. An untracked foreign file at a
  destination is also left alone.
- **No git noise.** Copied paths go into a managed block of `.git/info/exclude`, so a
  `git add .` never stages them.
- **Persistent workspaces.** `.github/.knab-headless-manifest` records what was copied
  and the library revision; the next run removes copies that are no longer wanted
  (excluded or removed from the library) and replaces the rest.

## Pipeline for client repositories

The library also ships the headless pipeline: reusable GitHub Actions workflows
(`.github/workflows/knab-*.yml`, Linux runners only), CI scripts (`scripts/pipeline/`), runner and stub
templates (`templates/client-repo/`, stacks `java` and `angular`) and an ownership-safe installer
(`scripts/install-pipeline.ps1|.sh`). Use it vendored (copied into the repo) or referenced (called from this
repo at a pinned SHA). The local `ai-sdlc-factory-agent` can drive it through the `client-repo-onboarding`
skill. See the [client onboarding guide](docs/CLIENT_ONBOARDING.md). Jenkins is not covered yet.

## Folder structure

```text
.github\
  agents\ai-sdlc-factory-agent.agent.md
  agents\appian-component-creator.agent.md    Appian palette component -> Angular analog
  agents\appian-interface-converter.agent.md  Appian interface -> Angular example
  agents\appian-to-java-angular-migration, appian-discovery, appian-analyser,
         appian-interface-capture, appian-migration-reviewer, angular-developer,
         business-analyst, solutions-architect, technical-lead, qa-engineer,
         devops-engineer             Appian-to-Java+Angular pipeline (interactive)
  agents\appian-inventory, appian-inventory-coordinator, appian-stories-coordinator,
         appian-verification-coordinator, plus 12 subagents (appian-inventory-*,
         appian-stories-*, appian-verify-*)   Appian BA analysis (interactive,
                                     independent of the pipeline above)
  agents\conv-lead, conv-*            conversion kit: Node, .NET, Appian, React sources
  headless-excluded.txt              assets headless mode does not copy
  skills\
    dmtools-dart\SKILL.md
    dmtools-dart\references\runtime-setup.md
    dmtools-java\SKILL.md
    dmtools-java\references\runtime-setup.md
    <11-focused-skills>\SKILL.md
    <11-focused-skills>\references\...
    token-spend-tracking\scripts\...
    token-spend-tracking\fixtures\ledger.json
    convert\SKILL.md, stages\, sources\, targets\, references\, scripts\   conversion kit
    appian-style-library\SKILL.md
    appian-style-library\references\...
    appian-to-java-angular-migration\SKILL.md, references\..., templates\...
    appian-ba-analysis\SKILL.md, agents\, tools\, docs\   inventory, stories, verification
  instructions\
    common.instructions.md
    native-assets.instructions.md
    common\scope_and_git_hygiene.md
java\                           Java team module, installed together with .github
  agents\net-to-java-migration.agent.md
  agents\conv-backend-converter.agent.md
  agents\java-developer.agent.md      headless-capable dev/rework worker
  agents\java-reviewer.agent.md       headless-capable read-only PR reviewer
  skills\java-best-practices\SKILL.md, references\...
  skills\java-lint\SKILL.md, scripts\...   Spotless, Checkstyle and Error Prone on changed files
  skills\java-spring-conversion\SKILL.md, targets\spring\, sources\..., scripts\...
  skills\java-appian-generation\SKILL.md   Java step of the Appian to Java + Angular migration
  skills\net-to-java-migration\SKILL.md, references\..., templates\..., scripts\...
  instructions\java.instructions.md, testing.instructions.md
  instructions\java\*.md         demand-loaded supporting guides
docs\                           implementation plan and team guide
scripts\                        Windows/macOS local copy scripts and offline tests
conversion-kit\                 conversion guides, container and verifier
migrations\net-to-java\          migration usage and integration guide
migrations\appian-to-angular\    Appian SAIL to Angular usage guide
migrations\appian-to-java-angular\  Appian migration pipeline guide
migrations\appian-ba-analysis\   Appian inventory, stories, verification guide
migrations\react-to-angular\
specs\                          future artifact contracts
```

The React-to-Angular and specs directories contain scope notes, not implemented
procedures or validators.

Technical stack knowledge belongs in relevant skills' demand-loaded references.
There are no separate `stacks` or `adapters` directories; headless provider
integration changes belong in dmtools-dart and its effective wrappers.

## Current status

All shared agents, skills and instructions now live under `.github`, the Java ones under `java`; the old
root `skills` and `instructions` trees have been moved. There are 14 factory
skills plus the native migration capability and
[java-best-practices](java/skills/java-best-practices/SKILL.md) stack skill.
The Java skill is self-contained for personal or repository installation.
The short native instruction files are separate from long demand-loaded guides;
see [instruction layout](.github/instructions/README.md).

Legacy consumers referencing removed root paths must update their integration.
Their existing `.knab-agents` checkout/`cliPrompts` file injection is **not**
native discovery; do not repair it by stuffing the moved skill bodies into prompts.
Include linked supporting files when copying native bundles, and preserve
consumer-owned instructions. This move does not change external runner configs.

The factory and migration agents and their native skills are now source files
in this repository.
Local sync scripts support previews, identical-copy skips, ownership-checked
updates and conflict refusal. Pull the latest shared source, then rerun the chosen
scope; a Git pull alone does not refresh installed copies.
Other role agents, runtime fixes, release management/rollback and CI jobs remain pending.
No dmtools runtime or live factory pipeline has been installed or executed.
**Java builds use Gradle**, through the committed
Gradle Wrapper. Existing Java instructions also contain an opinionated Azure
target; it is not a universal project default.

Recommended local setup uses shared user-level agents/skills and project-specific
`.github\skills`, scoped `.github\instructions`, and specs; repository-only
installation is also supported. Each Jenkins run fetches the latest requested
project/shared source, records the resolved revisions and materializes a fixed
worker snapshot for that run, excluding the local-only factory agent.
Never overwrite project-owned instructions. Project requirements,
architecture, build commands, gates, and tracker configuration remain in the
consumer repository.

No custom YAML profiles or composition parser are needed: select native agents
(including a lean Java developer entrypoint) that use shared skills and scoped
instructions. Local payload identity does not require a headless runtime lock.
