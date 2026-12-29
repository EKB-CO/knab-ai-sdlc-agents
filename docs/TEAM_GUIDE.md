# Team guide: enable and use knab-agents locally

Any team member can use any agent's expertise. BA = business analyst;
SA = solution architect. Selecting an agent never grants credentials, approval,
merge or deployment authority.

**Recommended:** install shared agents/skills at user level once, then keep
project-specific skills, instructions and specifications in each repository.
Alternatively, install the shared catalog in a single repository only.
Local work uses **Copilot CLI or Desktop directly, without dmtools**.

Currently available: `ai-sdlc-factory-agent`, its 14 factory skills, the
self-contained `java-best-practices` skill, and the
[`net-to-java-migration` agent/skill](../migrations/net-to-java/README.md).
The [`appian-component-creator` / `appian-interface-converter` agents](../migrations/appian-to-angular/README.md)
convert Appian SAIL to Angular (requires the Style library project).
The [Appian-to-Java+Angular migration pipeline](../migrations/appian-to-java-angular/README.md)
(agent `appian-to-java-angular-migration`, evidence agents, reviewer, `angular-developer`) and the generic role
agents `business-analyst`, `solutions-architect`, `technical-lead`, `qa-engineer` and `devops-engineer` are
available; the Appian set is local/interactive only (not copied by headless mode).
The Appian BA analysis agents (`appian-inventory`, `appian-inventory-coordinator`, `appian-stories-coordinator`,
`appian-verification-coordinator` and their subagents; skill `appian-ba-analysis`) cover inventory, user stories and
verification ([guide](../migrations/appian-ba-analysis/README.md)); local/interactive only.
The Java agents (`java-developer`, `java-reviewer`) and the conversion agent `conv-lead` are described in
[Which Java agent do I use?](#which-java-agent-do-i-use).
Other specialist agents remain planned; use only names actually shown in your picker.
Local copy scripts are supplied for Windows and macOS; no dmtools is involved.
See the [overview](../README.md) and [implementation plan](IMPLEMENTATION_PLAN.md)
for the catalog, release gates and headless factory design.

## 1. Install and sign in to Copilot

Install your organization's supported Copilot CLI/Desktop version and sign in
with your authorized identity. Obtain access to the project and accept its trust
prompt only after reviewing it. No Dart, Java DMTools or dmtools setup is needed.

**CLI example:** open PowerShell on Windows or Terminal on macOS, enter `copilot`,
and follow sign-in instructions.
**Desktop example:** sign in, add/open your consumer repository, and create a
session in it. Enable only task-required integrations through approved settings;
never put Jira, Confluence or Jenkins tokens in files or prompts.

## 2. Clone the company-shared library

Use your company-authorized GitHub account with access to this repository.
The library is intended for team members across the company; if access is denied,
request repository access from its owner. A GitHub account alone does not grant
private-repository access or a Copilot entitlement. Local onboarding needs no
commit pinning or release approval.

**Windows / PowerShell, for a new checkout:**

```powershell
New-Item -ItemType Directory -Force -Path (Join-Path $HOME 'repos')
$library = Join-Path $HOME 'repos\knab-ai-sdlc-agents'
git clone https://github.com/Ilyankova-CO/knab-ai-sdlc-agents.git $library
```

**macOS / Terminal:**

```bash
mkdir -p "$HOME/repos"
library="$HOME/repos/knab-ai-sdlc-agents"
git clone https://github.com/Ilyankova-CO/knab-ai-sdlc-agents.git "$library"
```

If you already have a checkout, use its actual path and preserve any local edits.
Review the agent/skill contents and bundled scripts before enabling them.
A library checkout alone does not install its content into other projects.

The shared agents and skills are in `.github/`, those of the Java team in [`java/`](../java/README.md). You do not
choose between them: the installer combines both folders. Always pull the whole library, because an old installer
does not know the `java/` folder.

## 3. Choose where to install agents and complete skill folders

### Option A: user level, shared across your projects (recommended)

On Windows, `%USERPROFILE%` normally means `C:\Users\<your-user-name>`.
On macOS, your home is normally `/Users/<your-user-name>`; `~` and `$HOME` refer
to it. Use your actual home directory, not another colleague's path.

**Windows / PowerShell:**

```powershell
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope User -DryRun
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope User
```

**macOS / Terminal:**

```bash
bash "$library/scripts/install-local-assets.sh" user --dry-run
bash "$library/scripts/install-local-assets.sh" user
```

| Personal location | Windows example | macOS example |
|---|---|---|
| Agents | `C:\Users\Alex\.copilot\agents` | `/Users/alex/.copilot/agents` |
| Skills | `C:\Users\Alex\.copilot\skills` | `/Users/alex/.copilot/skills` |

The scripts use your actual home path and copy into these destinations:

| Copy from your library checkout | Windows destination example |
|---|---|
| `.github\agents\ai-sdlc-factory-agent.agent.md` | `C:\Users\Alex\.copilot\agents\ai-sdlc-factory-agent.agent.md` |
| `.github\skills\dmtools-dart\` (whole folder) | `C:\Users\Alex\.copilot\skills\dmtools-dart\` |
| `java\skills\java-best-practices\` (whole folder) | `C:\Users\Alex\.copilot\skills\java-best-practices\` |
| Each other shared skill folder under `.github\skills` or `java\skills` | The matching folder under `C:\Users\Alex\.copilot\skills` |

On macOS, the same examples become
`~/.copilot/agents/ai-sdlc-factory-agent.agent.md`,
`~/.copilot/skills/dmtools-dart/` and
`~/.copilot/skills/java-best-practices/`.

The first command previews changes without creating directories or files.
The second copies all shared agent files and complete skill folders, including
references/templates/scripts. No Python, Dart or dmtools is needed to copy them.
Inspect the result in File Explorer on Windows or Finder on macOS.
Windows: paste `%USERPROFILE%\.copilot` into the address
bar. macOS: press **Shift+Command+G** in Finder and enter `~/.copilot`; this also
opens the normally hidden folder.
Both scripts check the entire catalog before copying, skip identical installed
bundles, and update previously installed bundles only when their contents still
match the script's last installation record. Unmanaged differing copies, local
edits and linked paths are refused. They do not copy the library's instructions.
Re-running an unchanged installation is safe. If a conflict is reported, preserve the
existing files and resolve ownership/differences before retrying; do not bypass
the check. An I/O failure during copying can leave a partial installation and
is reported as an error, not success.

The scripts maintain `.knab-agents-state` under the chosen `.copilot` or `.github`
root automatically; you do not provide a commit pin or checksum. Do not edit this
local bookkeeping or commit it. For repo scope, use the project's approved ignore
policy for `.github/.knab-agents-state/`. Changed files removed upstream disappear
when an unmodified managed bundle is replaced. Entire agents/skills removed or
renamed upstream are not automatically deleted; review obsolete installations
with the owner so personal work is never swept away.

Use the [PowerShell script](../scripts/install-local-assets.ps1) on Windows and
the [Bash script](../scripts/install-local-assets.sh) on macOS. Run them from the
cloned library as shown, not as standalone downloaded files: they locate its
`.github` and `java` source catalogs automatically. If company policy blocks execution,
contact your administrator; do not bypass that policy.

**Windows note:** the Bash script is meant for macOS/Linux. In Git Bash on Windows it works
but is slow (about 1.5 minutes for a full-catalog dry run, because it starts many
subprocesses per asset); use the PowerShell script there. A long pause is not a hang.

**Example check:** `java-best-practices` must contain both `SKILL.md` and
`references\best-practices.md` plus `engineering-principles.md`, `java-standards.md`, `testing-standards.md` and `iac-standards.md`. Its rules are bundled; no separate user-level
instructions folder is needed.

Do not globally copy this library's `.github\instructions` or `java\instructions`: project conventions
and library-maintenance instructions must not become universal user rules.

### Option B: repository level, available only in that project

Instead of Option A, run the same script with repository scope. The consumer
project must already exist. Replace the example path with your project:

**Windows / PowerShell:**

```powershell
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope Repository -RepositoryPath 'C:\repos\payments-service' -DryRun
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope Repository -RepositoryPath 'C:\repos\payments-service'
```

**macOS / Terminal:**

```bash
bash "$library/scripts/install-local-assets.sh" repository "$HOME/repos/payments-service" --dry-run
bash "$library/scripts/install-local-assets.sh" repository "$HOME/repos/payments-service"
```

The scripts copy shared agent files into the project's `.github\agents` and
complete skill folders into `.github\skills`, with the same preview, managed
update and conflict refusal as Option A. They leave project instructions, specs
and unrelated agents/skills untouched and never commit, push or change branches.

**Example destination:** for `C:\repos\payments-service`, install:

```text
C:\repos\payments-service\
  .github\
    agents\ai-sdlc-factory-agent.agent.md
    skills\dmtools-dart\SKILL.md
    skills\dmtools-dart\references\runtime-setup.md
    skills\java-best-practices\SKILL.md
    skills\java-best-practices\references\best-practices.md
    skills\java-best-practices\references\<engineering-principles, java-standards,
      testing-standards, iac-standards>.md
```

The tree shows two example skills; the scripts copy the whole shared catalog.
On macOS, use `~/repos/payments-service/.github/agents` and
`~/repos/payments-service/.github/skills` for the equivalent project.
Preserve existing `.github` files. Review intentional tracked changes
under the project's normal policy; do not commit automatically.

Avoid installing duplicate shared IDs in both locations. Current CLI documentation
says a personal agent wins over a repository agent with the same ID (derived
from its filename, not display name). Give project-specific agents distinct IDs,
such as `payments-reviewer.agent.md`, and project-specific skills distinct names.
Do not rely on portable override precedence across clients.

## 4. Add each repository's specific context

With Option A, the project does not need copies of shared agents/skills.
Its `.github` contains only project-specific additions:

```text
C:\repos\payments-service\
  .github\
    copilot-instructions.md
    instructions\java.instructions.md
    skills\payments-contract-tests\
      SKILL.md
      references\contracts.md
  docs\
    requirements.md
    architecture.md
    adr\...
```

These are example project files, not files supplied by this library.
On macOS the same project layout can be under `~/repos/payments-service`;
use `/` rather than `\` in filesystem paths and commands.
Specifications may use other agreed project paths; they load when referenced,
not merely because a `docs` or `specs` directory exists.

**Example project baseline:** add the actual build command, artifact locations
and approval boundaries to `.github\copilot-instructions.md`, preserving existing
content. For Java, use the committed Gradle Wrapper and exact project gate tasks.

**Example path-scoped rule:** a project-owned
`.github\instructions\java.instructions.md` can contain:

```markdown
---
applyTo: "**/*.java,**/*.gradle,**/*.gradle.kts"
---
Use the committed Gradle Wrapper. Preserve the approved API contracts in the
project requirements artifact under docs. Resolve conflicts before implementation.
```

**Example project skill:** `.github\skills\payments-contract-tests\SKILL.md`:

```markdown
---
name: payments-contract-tests
description: Use when creating or reviewing payment API contract tests.
---
Read references/contracts.md when needed. Identify the affected endpoint and
add focused tests using the project's existing framework and gate commands.
```

Create the referenced `references\contracts.md` with approved project contracts.
Skills require **`<unique-name>\SKILL.md`**, not arbitrary
`.github\skills\**\*.md` files. Keep supporting references/templates/scripts
inside their skill folder. Never embed the whole catalog in a baseline prompt.

## 5. Open the project and verify discovery

**CLI example:**

Windows / PowerShell:

```powershell
Set-Location 'C:\repos\payments-service'
copilot
```

macOS / Terminal:

```bash
cd "$HOME/repos/payments-service"
copilot
```

Inside the interactive CLI:

```text
/agent
/skills list
/skills get dmtools-dart
/skills get java-best-practices
```

Confirm the expected agent is listed and skills resolve to the location you chose.
After skill updates, use `/skills reload`; restart the CLI after adding/updating
agents. A listed skill proves discovery, not successful invocation.

**Desktop example:** open a session in `payments-service`, check the agent picker
for `ai-sdlc-factory-agent`, and inspect **Customize -> Skills**. CLI/repository
skills are available in Desktop; verify personal-agent discovery in your supported
app build rather than assuming identical behavior. If missing, inspect the paths,
restart and consult the maintainer; repo-level placement is the alternative.

## 6. Select an agent and give it a normal task

Use Desktop's agent picker or CLI `/agent`, select an installed agent, and
describe the work. The selected session agent follows project instructions;
relevant skills can be selected from metadata and loaded on demand.
You do not need to name a skill in every prompt.

### Which Appian agent do I use?

| I want to... | Agent | Notes |
|---|---|---|
| Inventory an Appian app, small (up to 100 objects / 5 batches) | `appian-inventory` | Appian BA analysis; writes `inventory.json`/`.xlsx` to a separate `<PROJECT>/` folder |
| Inventory a larger app, build the Known Issue registry and Portfolio Index | `appian-inventory-coordinator` | Same pipeline; starts its own subagents |
| Write user stories (types A-D) from that inventory | `appian-stories-coordinator` | Run after the inventory and the registry step |
| Independently verify inventory, registry and stories | `appian-verification-coordinator` | Read-only; routes findings back |
| Design and verify migration QA scenarios from S8 | `appian-qa-design-coordinator` | Starts writer and independent verifier subagents; human QG1 approval |
| Automate, run and report Appian / Java parity | `appian-qa-automation-engineer`, `appian-qa-automation-reviewer`, `appian-qa-execution-orchestrator` | Authorized local runs only; BA owns reconciliation |
| Run the full migration stages 00-10 (intake to handover) | `appian-to-java-angular-migration` | Migration pipeline, with approval gates; uses `appian-discovery`, `appian-analyser`, `business-analyst`, `appian-migration-reviewer` |
| Convert SAIL to Angular | `appian-component-creator`, `appian-interface-converter` | Need the Style library project |

The Appian BA analysis agents and the migration pipeline are deliberately independent: they
analyse the same source to give different angles and share no artifacts, so compare results by
hand. The subagents (`appian-inventory-*`, `appian-stories-*`, `appian-verify-*`) are started by
their coordinators; do not pick them directly. Setup and run order:
[Appian BA analysis guide](../migrations/appian-ba-analysis/README.md). After installing, check
that `appian-inventory` appears in `/agent` and that `/skills get appian-ba-analysis` resolves
(the skill folder must contain `tools/`, `docs/` and `agents/`). These agents are interactive
only and are not copied by headless mode.

### Which Java agent do I use?

| I want to... | Agent | Stops for approval? |
|---|---|---|
| Build a feature or fix a bug in a Java application | `java-developer` | no |
| Review a Java pull request | `java-reviewer` (locally: see the note below) | no, read-only |
| Convert a Node or .NET backend, or exported Appian logic, to Spring Boot 4 | `conv-lead` | no, it runs until done or blocked |
| Migrate .NET to Java step by step | `net-to-java-migration` | yes: intake, architecture, plan |
| Migrate Appian to Java **and** Angular from live Appian | `appian-to-java-angular-migration` | yes: intake, architecture, plan |

Do not pick `conv-backend-converter` yourself; `conv-lead` starts it. Do not mix routes in one application: they use
different Spring Boot versions and package layouts ([Appian routes compared](JAVA_MODULE.md#two-routes-from-appian-to-java)).

**`java-reviewer` locally:** it stops without its review guides, and only the headless (CI) installation copies them. To use it
on your computer, copy the guides into the project once, and again after library updates:

```bash
mkdir -p "$HOME/repos/payments-service/.github/instructions/java"
cp -n "$library"/java/instructions/java/*.md "$HOME/repos/payments-service/.github/instructions/java/"
```

`cp -n` keeps files that already exist, so remove an outdated guide first. Then give the agent the ticket text, the diff and the
CI result; it cannot run commands.

Open your application repository, not this library, pick the agent with `/agent`, and adapt one of these prompts.

**Java change:**

```text
Add validation for a negative amount to the refund endpoint. Return the existing error format.
Write the test first and run the Gradle checks. Do not commit or push.
```

**Lint changed Java files** (skill `java-lint`, no agent needed): the first command only reports, the second also formats and
fixes the code.

```text
/java-lint
/java-lint fix
```

It needs Python 3, JDK 21 or newer, a project with the Gradle Wrapper, and access to the Gradle plugin portal and Maven
Central. The project does not need linters of its own.

**Appian logic to Spring Boot** (`conv-lead`; needs an Appian export, and a HAR recording to compare the web APIs):

```text
Use conv-lead to start a conversion slice: the KYC periodic review objects of export/ (Appian logic) to Spring Boot.
Contract from recordings/webapi.har. Run continuously until done or blocked. Do not commit or push.
```

**Node or .NET to Spring Boot** (`conv-lead`):

```text
Use conv-lead to convert the whole application apps/shop-api (Node, Express) to Spring Boot.
Run continuously until done or blocked. Do not commit or push.
```

A .NET original is never started. Add `Contract from recordings/<name>.har.` when you have a recording; without one the
expected answers are derived from the C# code and the report says so.

Continue later with `Use conv-lead to continue slice <name>`; the state is in `.conversion/<name>/`. Choose the process
engine, MongoDB target and group mapping first, in the `architecture` block of `conversion.profile.yaml` in the root of
your application repository (copy it from `templates/` of the installed `convert` skill). A slice that needs an empty one is `blocked`. Setup and prerequisites: [conversion kit guide](../conversion-kit/docs/TEAM_GUIDE.md).

**Appian to Java and Angular** (`appian-to-java-angular-migration`; first do the
[prerequisites](../migrations/appian-to-java-angular/README.md#prerequisites)):

```text
Run stage 00 intake for the Appian application <name>. Use migration.config.json. Stop at awaiting-approval.
```

**.NET to Java with approvals** (`net-to-java-migration`; [guide](../migrations/net-to-java/README.md)):

```text
Use net-to-java-migration for stage 00 intake of this consumer's .NET project.
Keep dotnet read-only; write artifacts under migration and Java only under java.
Stop for human review; do not push, publish or deploy.
```

### Which agent and files does a Spring Boot conversion use?

Select `conv-lead`; it runs the 13 stages in order and hands them to the other agents. All stages use the skill
`convert`: each agent loads its `SKILL.md`, then the files for its stage. The example is Node.js to Spring Boot;
paths are inside `.github/skills/convert/`, and `<spring>` is the Java team's skill `java-spring-conversion` (in this library
under `java/skills/`, after installation next to `convert`).

| Stage | Agent | Main files it reads | Old skill |
|---|---|---|---|
| intake | `conv-lead` | `stages/01-intake.md`, `references/detection.md` | `conv-intake-router` |
| prerequisites | `conv-discovery` | `stages/02-prerequisites.md` | `conv-prerequisites` |
| discovery | `conv-discovery` | `stages/03-discovery.md`, `<spring>/sources/node/inventory.md`, `references/logic-ledger.md` | part of `conv-workflow` |
| oracle | `conv-oracle-author` | `stages/04-oracle.md`, `<spring>/sources/node/oracle.md`, `references/replay.md` | `conv-quality-oracle` |
| decide | `conv-decision-analyst` | `stages/05-decide.md`, `<spring>/sources/node/capabilities.md`, `references/scoring.md` | `conv-decisions` |
| plan | `conv-planner` | `stages/06-plan.md`, `<spring>/sources/node/mapping-rules.md`, `references/work-units.md` | `conv-planning` |
| scaffold | `conv-lead` | `stages/07-scaffold.md`, `<spring>/targets/spring/overview.md` | `conv-target-spring-gradle` |
| convert | `conv-backend-converter` | `stages/08-convert.md`, `<spring>/targets/spring/code-style.md`, `<spring>/sources/node/mapping-rules.md`, `references/lessons.md` | `conv-convert-loop`, `conv-lessons` |
| verify | `conv-lead` | `stages/09-verify.md`, `references/replay.md`, `references/contract-compare.md` | `conv-verify-triage` |
| quality | `conv-test-author` | `stages/10-quality.md`, `references/quality-gates.md`, `references/test-authoring.md` | `conv-quality-tests` |
| review | `conv-reviewer` | `stages/11-review.md`, `references/context-review.md`, `references/api-security-review.md` | `conv-review-report` |
| final-verify | `conv-lead` | `stages/12-final-verify.md`, `references/replay.md` | `conv-verify-triage` |
| report | `conv-reporter` | `stages/13-report.md`, `references/report-format.md` | `conv-review-report` |

Each stage also reads `<spring>/sources/node/overview.md` (formerly `conv-node-to-spring`). For .NET use `<spring>/sources/dotnet/`, for
Appian logic `<spring>/sources/appian-logic/`. `conv-backend-converter` also uses `java-best-practices` when it is installed.
Output files per stage: [conversion workflow](../conversion-kit/docs/WORKFLOW.md). If you installed the old `conv-*`
skills, [remove them first](../conversion-kit/docs/TEAM_GUIDE.md).

**Available factory-agent example:**

```text
Design the factory configuration for this repository using dmtools-dart,
GitHub Actions integration, Jenkins delivery gates, Jira and Confluence.
Read the project's requirements and architecture artifacts under docs. Save the proposed design
and a worker-side validation plan. Do not run dmtools locally, dispatch jobs,
publish changes or transition tracker items.
```

For a deliberate Java DMTools alternative: "Assess switching the headless
factory to Java DMTools; propose compatibility checks and rollback."
This uses `dmtools-java` expertise without silently switching the runtime.

**Java application example:** in a regular Copilot session, or with `java-developer`:

```text
Use the /java-best-practices skill to implement the approved payment validation
change. Read the project requirements and ADR. Add focused tests and validate
using the committed Gradle Wrapper plus the project's exact gate tasks.
```

Gradle Wrapper examples: `.\gradlew.bat build` in Windows PowerShell;
`./gradlew build` in macOS Terminal (also Linux/Jenkins). Run from the Java
project root and use its additional gate tasks. No globally installed Gradle
or Maven is required by this guide.

**Project-skill example:** "Use the /payments-contract-tests skill to assess the
refund endpoint against the supplied contracts."

**Cross-role examples, once those agents are installed:** a BA selects Java
developer for an approved migration slice; a Java developer selects Business
analyst to clarify acceptance criteria or Solution architect to propose an ADR.
Provide input paths and expected outputs explicitly. Save artifacts, revisions,
decisions and open questions before switching agents; another session does not
automatically inherit your chat. Review must remain independent.

The factory agent is local-only, not a general Java application developer or
a headless worker. Optional offline spend reporting requires Python only when
running its bundled script; it never runs dmtools or fetches credentials.

## Updates, troubleshooting and headless work

**Refresh both the project source and the shared library through normal Git
workflows.** Follow your project's branch/PR policy for the project; do not
blindly pull into a dirty or detached checkout. For the shared library, pull its
current default branch, then sync its latest contents into the selected native
location. Pulling the library alone does not update installed copies.

Windows / PowerShell, with `$library` set as in step 2:

```powershell
git -C $library pull --ff-only
if ($LASTEXITCODE -ne 0) { throw 'Library pull failed; stop before syncing.' }
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope User -DryRun
if (-not $?) { throw 'Preview failed; resolve the conflict before syncing.' }
& (Join-Path $library 'scripts\install-local-assets.ps1') -Scope User
```

macOS / Terminal:

```bash
git -C "$library" pull --ff-only &&
bash "$library/scripts/install-local-assets.sh" user --dry-run &&
bash "$library/scripts/install-local-assets.sh" user
```

For Option B, replace the last two calls with the repository-scope calls and
your project path from step 3. If a checkout has edits, a detached HEAD or
diverging history, stop and resolve it without discarding work. The scripts update
only unchanged managed copies; local edits or unknown conflicting copies block
the sync. Do not pull or edit the source library while a sync is running.
They do not merge customizations or provide a release manager.
Reload/restart Copilot and repeat step 5 after every refresh.

| Problem | Action |
|---|---|
| Agent/skill missing | Check home/project paths, filename/frontmatter and supported client; reload/restart |
| Wrong agent selected | Check duplicate IDs; personal agents can win in CLI |
| Java agents missing while this library itself is open | Copilot does not read `java/`; run the user-level install |
| `Asset exists in both .github/ and java/` | The library has the same agent or skill twice; remove the copy in the wrong folder |
| `The library itself cannot be the target project` | Give the path of your application repository, or use the `user` scope |
| Missing skill reference | Copy the complete bundle from the company library checkout |
| Conflicting Java/cloud/gate advice | Resolve against approved project constraints; Java builds use Gradle |
| Missing MCP access | Use approved client authentication; never share tokens or bypass restrictions |
| Factory needs execution or reproduction | Submit an approved Jenkins request; never run dmtools locally |

### Change a Java agent or skill

Edit it in this library's `java/` folder, never in an installed copy: the next installation refuses locally edited copies.
Run `python3 scripts/check_library.py`, open a pull request, and after the merge everybody pulls and installs again.
Rules for names and shared interfaces: [Java module](JAVA_MODULE.md).

### Headless installation for CI

The same script has a CI mode, so headless runs mirror local use. After cloning the
library (for example to `.knab-agents`), run in the project root:

```bash
bash .knab-agents/scripts/install-local-assets.sh headless . [--exclude NAME]...
```

On Windows use `install-local-assets.ps1 -Scope Headless -RepositoryPath . [-Exclude NAME]`. Add `--dry-run`/`-DryRun` to preview.
It copies the shared agents (such as `java-developer`, `java-reviewer`, `net-to-java-migration` and `conv-lead`),
skills and instructions into the project's `.github`, except what
`.github/headless-excluded.txt` lists (the local-only factory agent with its skills, and the interactive Appian assets).
Anything the project itself commits under the same path wins and is reported, so
repo-specific agents, skills and instructions live in the project's own `.github`
and apply both locally and headless. The project's `.dmtools` keeps only runner and
pipeline wiring. Copies are git-excluded, tracked in `.github/.knab-headless-manifest`
and cleaned up on the next run if no longer wanted.

Factory maintainers own headless bootstrap, runtime/pack/model locks, credentials,
exact-revision gates and publication. At each run's startup, Jenkins fetches the
current requested project branch/PR revision and the latest shared-library branch,
validates and materializes its own worker payload, and records the resolved
revisions. Those snapshots stay fixed for that run; fresh runs get fresh source.
This is target pipeline behavior, not wiring delivered by the copy scripts.
Jenkins must not depend on anyone's personal installation or select
`ai-sdlc-factory-agent`. For blocked runs, record the accountable decision in the
named artifact and resume only with matching versions/key through the approved
mechanism. See the [implementation plan](IMPLEMENTATION_PLAN.md) for details.

For .NET-to-Java specifically, the implemented
[migration adapter](../java/skills/net-to-java-migration/references/headless.md)
provides bounded native worker invocation, a standalone nonpublishing Teammate
runner, sequential prerequisite/receipt checks and explicit retry archives.
Its policy records the startup-resolved payload revision/digest; this is not a
local installation prerequisite. Follow the guide's protected CI configuration
and independent-check/human-receipt contracts. Mock command integration is
verified; actual dmtools/Copilot/Jenkins execution and OS isolation are not.

## Official references

- [Personal and repository agents](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli)
- [Personal and repository skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
- [Desktop customization](https://docs.github.com/en/copilot/how-tos/github-copilot-app/customize-github-copilot-app)
