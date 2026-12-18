# Distributed team operating model for AI agents

> **Status: proposal for team review.** Sections marked **Exists** describe assets already in this
> repository. Sections marked **To build** are the improvements this proposal asks the team to agree on.

Team: Alina and Ievgen (Appian), Anton and Aykui (BA), Eduardo (solution architect), Oleksii and Oleksandr (QA),
Mindia, Gaziz and Natan (Java), Norbert and Stefan (Angular), Alen (DevOps), Svetlana (AI Factory engineer).
Everyone runs agents on a local machine. Jira holds the work, GitHub holds the artifacts, Jenkins gates delivery.

**Who "Maintainers" and "DevOps" are.** In the "Improvements to build" tables, **Maintainers** means Svetlana:
the agent library, its CI and the agentic tooling (`team-sync`, schemas, generators, the PR bot, the Jira script,
hooks, profiles). **DevOps** means Alen: Jenkins, environments (dev, test, prod), merge queues, builds per module
and promotion. The work list per person is in [BACKLOG.md](BACKLOG.md).

**Backups for single-person roles.** Every approval or review that one person owns has a named backup, so
an absence or a time-zone gap does not stop the flow. The backup is listed in CODEOWNERS next to the owner
and may approve alone.

| Role | Owner | Backup |
|---|---|---|
| Solution architect (contracts, ADRs, plan, slice and scope-map sign-off) | Eduardo | Mindia (Java lead) |
| Appian discovery and analysis | Alina | Ievgen (Appian expert) |
| Business analysis (stories, KI/RK allocation, scope map) | Anton | Aykui (BA) |

The source Appian applications are **frozen**: they get no releases during the migration. The export taken at
analysis time is the source baseline for the whole migration (its hash is recorded in `catalog.json`).

---

## 1. The idea in one page

1. **Chat context is disposable. Git holds artifacts and decisions. Jira holds work status.**
   No one depends on another person's session. An agent starts by reading files and ends by writing files.
2. **One team-work repository, separate code repositories.** `knab-team-work` is the **single entry point**
   for the whole team: analysis, artifacts, tracking and shared material for every application, in a folder
   per application. **All Appian applications migrate into one Java repo and one Angular repo**, with one
   module per Appian application (shared Appian applications such as "shared common" are modules too).
   Non-Appian sources (.NET, React) migrate into their own repos. Code repos hold code only. Applications
   migrate in parallel; inside the shared Appian repos they are kept apart by module ownership (section 3).
3. **One folder per Jira ticket** (`apps/<app>/PROJ-123/`) with per-lane files and a generated `status.md`,
   so the scope, owner, log and artifacts of a piece of work are in one place.
4. **Identify everything by a stable key** (Appian object UUID; a component is identified by the UUID of its entry point) so that agents
   look things up instead of guessing, which removes most duplicate work and saves tokens.
5. **Check ownership before you work.** Ownership is the Jira assignee plus the lane file owner, checked
   by `team-sync start`. There are no lease or claim files. Shared objects are registered in the migration
   map, where git settles a race.
6. **Two independent analyses, then a reconciliation.** Alina's discovery and Anton's BA analysis run
   independently. A reconciler compares them. QA starts only from reconciled scope.

---

## 2. Three layers

```mermaid
flowchart LR
  subgraph L1["Capability library (knab-ai-sdlc-agents repo)"]
    A1["Agents, skills, instructions"]
    A2["Role profiles"]
  end
  subgraph L2["knab-team-work repo (single entry point)"]
    B1["portfolio/ and apps/app/_app/ shared canonical data"]
    B2["apps/app/PROJ-123/ ticket folders"]
  end
  subgraph L3["Work ledger"]
    C1["Jira tickets"]
    C2["GitHub PRs and Jenkins gates"]
  end
  L1 -- "installed by profile on each machine" --> M["Local agent session"]
  M -- "git pull / push" --> L2
  M -- "comments, links" --> L3
  L3 -- "ticket scope and status" --> M
  L2 -. "links to PRs and tickets" .- L3
```

| Layer | Contents | Changed by |
|---|---|---|
| Capability library | agents, skills, instructions, versioned by tag | maintainers, by PR |
| Team-work repo | inventory, stories, ADRs, contracts, run state, QA evidence, status, shared registry | the role that owns each path (CODEOWNERS) |
| Code repos (backend, frontend per app) | Java and Angular code only | developers, by PR with Jenkins gates |
| Work ledger | Jira tickets, PRs, Jenkins build results | everyone |

Client data and raw Appian exports never go into the library repo. Large raw exports live in Azure
storage. The team-work repo stores their hashes, manifests and the compact derived outputs.

**Role profiles (Exists: `scripts/install-local-assets`, manifests in `.github/profiles/`).** Each person
installs only the agents and skills for their role. This reduces what is loaded per session and so the
tokens spent. Usage is in the [team guide, Option C](TEAM_GUIDE.md#option-c-only-your-roles-agents-role-profiles):
`install-local-assets -Scope Repository -RepositoryPath <repo> -Profile qa` (PowerShell) or
`install-local-assets.sh repository <repo> --profile qa`. Instructions are installed at repository scope only.

| Person | Profile |
|---|---|
| Everyone | `core` (installed together with the role profile) |
| Alina, Ievgen | `appian-analysis` |
| Anton, Aykui | `ba` |
| Eduardo | `architecture` |
| Oleksii, Oleksandr | `qa` |
| Mindia | `java-dev`, plus `architecture` as Eduardo's backup |
| Gaziz, Natan | `java-dev` |
| Norbert, Stefan | `angular-dev` |
| Alen (DevOps) | `architecture` (holds `devops-engineer`, `iac.instructions.md`, `github-actions-sdlc-pipeline`); to confirm with Alen |
| Svetlana (library maintainer, AI Factory) | `factory` (local-only, never installed on headless workers) |

**Complete mapping.** The repository currently has **50 agents and 38 skills**. Every one of them appears in at
least one profile below. Duplication across profiles is intended: an asset used by several roles is listed
in each of them. Names are exact; `(+ ...)` after an agent lists the other members of its family.

**`core`** (everyone)
- Skills: `ai-context-engineering`, `conv-lessons`
- Instructions: `common.instructions.md`, `common/scope_and_git_hygiene.md`

**`appian-analysis`** (Alina)
- Agents: `appian-discovery`, `appian-analyser`, `appian-interface-capture`, `appian-inventory` (+ `-coordinator`,
  `-analyzer`, `-data`, `-security`, `-reviewer`), `appian-verification-coordinator` (+ `appian-verify-inventory`,
  `-structure`, `-correctness`, `-consistency`, `-cross-application`)
- Skills: `appian-ba-analysis`, `appian-to-java-angular-migration`, `conv-intake-router`, `conv-prerequisites`,
  `conv-planning`, `conv-workflow`

**`ba`** (Anton)
- Agents: `business-analyst`, `appian-stories-coordinator` (+ `-behavior`, `-data`, `-integration`), `appian-inventory`
  (+ coordinator, analyzer, data, security, reviewer), `appian-verification-coordinator` (+ the five verifiers),
  `appian-interface-capture`, `conv-discovery`, `conv-reporter`
- Skills: `appian-ba-analysis`, `appian-to-java-angular-migration`, `sdlc-tracker-integrations`,
  `conv-intake-router`, `conv-decisions`, `conv-review-report`, `conv-workflow`

**`architecture`** (Eduardo)
- Agents: `solutions-architect`, `technical-lead`, `devops-engineer`, `appian-migration-reviewer`,
  `net-to-java-migration`, `conv-lead`, `conv-planner`, `conv-decision-analyst`,
  `conv-discovery`, `conv-reviewer`, `conv-reporter`
- Skills: `appian-to-java-angular-migration`, `net-to-java-migration`, `client-repo-onboarding`,
  `sdlc-tracker-integrations`, `github-actions-sdlc-pipeline`, `ai-sdlc-security-governance`, `conv-intake-router`,
  `conv-prerequisites`, `conv-planning`, `conv-decisions`, `conv-workflow`, `conv-review-report`,
  `conv-verify-triage`, `conv-target-spring-gradle`, `conv-target-angular`
- Instructions: `iac.instructions.md`, `java.instructions.md` and `java/`

**`qa`** (Oleksii, Oleksandr)
- Agents: `qa-engineer`, `appian-qa-design-coordinator` (+ `-scenario-writer`, `-scenario-verifier`,
  `-automation-engineer`, `-automation-reviewer`, `-execution-orchestrator`, `-failure-analyst`),
  `appian-interface-capture`, `conv-test-author`, `conv-oracle-author`
- Skills: `appian-qa-testing`, `appian-ba-analysis` (required dependency of the QA skill), `conv-quality-oracle`,
  `conv-quality-tests`, `conv-verify-triage`, `conv-workflow`
- Instructions: `testing.instructions.md`, `conv-state.instructions.md`

**`java-dev`** (Mindia, Gaziz, Natan)
- Agents: `java-developer`, `java-reviewer`, `net-to-java-migration`,
  `conv-backend-converter`, `conv-test-author`, `conv-reviewer`, `appian-migration-reviewer`, `devops-engineer`
- Skills: `java-best-practices`, `net-to-java-migration`,
  `conv-appian-logic-to-spring`, `conv-dotnet-to-spring`, `conv-node-to-spring`, `conv-target-spring-gradle`,
  `conv-convert-loop`, `conv-quality-tests`, `conv-verify-triage`, `conv-review-report`, `conv-intake-router`,
  `conv-prerequisites`, `conv-workflow`, `github-actions-sdlc-pipeline`
- Instructions: `java.instructions.md` and `java/`, `testing`, `conv-state`, `conv-sources`

**`angular-dev`** (Norbert, Stefan)
- Agents: `angular-developer`, `appian-component-creator`, `appian-interface-converter`, `appian-interface-capture`,
  `conv-frontend-converter`, `conv-test-author`, `conv-reviewer`, `appian-migration-reviewer`
- Skills: `appian-style-library`, `appian-to-java-angular-migration`, `conv-appian-ui-to-angular`,
  `conv-react-to-angular`, `conv-target-angular`, `conv-convert-loop`, `conv-quality-tests`, `conv-verify-triage`,
  `conv-review-report`, `conv-intake-router`, `conv-prerequisites`, `conv-workflow`
- Instructions: `testing`, `conv-state`, `conv-sources`

**`factory`** (maintainers; matches `.github/headless-excluded.txt` for the local-only part)
- Agents: `ai-sdlc-factory-agent`
- Skills: `dmtools-dart`, `dmtools-java`, `dmtools-factory-architecture`, `dmtools-agent-authoring`,
  `agent-repo-scaffolding`, `agentic-orchestration-patterns`, `ai-sdlc-security-governance`,
  `github-actions-sdlc-pipeline`, `sdlc-tracker-integrations`, `factory-ops-troubleshooting`,
  `token-burn-monitoring`, `token-spend-tracking`, `client-repo-onboarding`
- Instructions: `native-assets.instructions.md`

**Keep the mapping complete.** The profile manifests are data files in this repo (`.github/profiles/<name>.profile`,
one `agent:`, `skill:` or `instruction:` entry per line). `scripts/validate-catalog.py` (the CI check) fails when
any agent or skill under `.github/` is not listed in at least one profile, so a new asset such as
`net-to-java-migration` cannot be left out again. It also fails on a name in a profile that does not
exist, and on a **missing dependency**: an agent that names a skill, or a skill that links a sibling skill,
that the profile does not install. Profiles are assumptions to review with each owner. Eduardo, for example,
may also want `appian-discovery` read-only.

**Dependencies added to the lists above.** The dependency check found skills that the lists in this section
left out. They are in the manifests, each marked `# dependency of ...`. Review them with the role owners;
each one adds context to that role, so the alternative is to change the agent that needs it.

| Profile | Added skill | Needed by |
|---|---|---|
| `angular-dev` | `conv-decisions`, `conv-target-spring-gradle` | `conv-workflow`, `conv-test-author` |
| `appian-analysis` | `conv-decisions` | `conv-workflow` |
| `architecture` | `conv-convert-loop`, `java-best-practices` | `conv-verify-triage`, `net-to-java-migration` |
| `ba` | `conv-prerequisites`, `java-best-practices`, `net-to-java-migration` | `conv-discovery`, `business-analyst`, `net-to-java-migration` |
| `java-dev` | `conv-decisions`, `conv-target-angular` | `conv-workflow`, `conv-test-author` |
| `qa` | `appian-to-java-angular-migration`, `conv-convert-loop`, `conv-decisions`, `conv-target-angular`, `conv-target-spring-gradle` | `appian-interface-capture`, `conv-verify-triage`, `conv-workflow`, `conv-test-author` |

**The generic orchestrator is not in any role.** The agent `appian-to-java-angular-migration` comes from the original
custom folder and is too generic to use day to day. It stays in the repository for history, in the opt-in
`legacy` profile (`--profile legacy`). Role profiles no longer list it, so it does not pull `java-best-practices`
and its stage agents into the BA, Appian and Angular roles. Its skill of the same name is still part of the
roles whose agents invoke it.

Anyone can add an agent from outside their profile when needed. Role selection never grants
approval, merge, deployment or credential authority.

---

## 3. Team-work repository structure (To build)

> **Examples.** Draft example files for every JSON file and template named in this document (catalog, scope
> map, slices, migration map, discrepancies, lane file, handoff, PR template and others) are in
> [`templates/team-work-repo/`](../templates/team-work-repo/README.md) and
> [`templates/code-repo/`](../templates/code-repo/README.md). See [section 12](#12-example-files).

### One repository for coordination, separate repositories for code

All analysis, specs, tracking and shared material for every application live in **one repository**, here
called `knab-team-work`. It is the single entry point for the whole team. The code of **all Appian
applications** lives in one Java repo (`appian-backend`) and one Angular repo (`appian-frontend`), one module
per Appian application. Each non-Appian source (.NET, React) gets its own code repos. Code repos hold code only
and point back to `knab-team-work` (a `.team-work.json` in each names the team-work repo, the module-to-app
mapping and the ticket folder convention).

```mermaid
flowchart TD
  TW["knab-team-work (single entry point)"]
  TW --> P["portfolio/: apps.json, object index, registry, generated STATUS"]
  TW --> A1["apps/app_1/: analysis, tickets, contracts, QA evidence"]
  TW --> A2["apps/app_2/"]
  TW --> AC["apps/shared-common/"]
  TW --> N1["apps/net-module/ (.NET source)"]
  A1 -. "module app_1" .-> BE["appian-backend (Java, one module per Appian app)"]
  A2 -. "module app_2" .-> BE
  AC -. "module shared-common" .-> BE
  A1 -. "module app_1" .-> FE["appian-frontend (Angular, one module per Appian app)"]
  A2 -. "module app_2" .-> FE
  AC -. "module shared-common" .-> FE
  N1 -. "code" .-> NB["net-module-backend (own repo)"]
```

The Appian and non-Appian layouts differ. The rest of this document says "the code repo" for both. For
Appian, read it as "the app's module in the shared repo".

- **Why one repo.** Every application belongs to the same client and team. Cross-application deduplication
  becomes a lookup inside one repo, with no pinned snapshots between repos. There is one CI, one CODEOWNERS
  file and one place to start.
- **Trade-offs to manage.** Everyone can read every application's analysis. If a client rule needs
  separation, that application gets its own team-work repo. All applications share one history and one
  notification stream, so use path-filtered CI, CODEOWNERS per `apps/<app>/`, and branch names that start
  with the application and ticket. Raw Appian exports stay in Azure storage; the repo holds hashes and
  derived files.

```text
knab-team-work/
  portfolio/
    apps.json                  app id, backend repo, frontend repo, owner, stage
    STATUS.md                  generated by CI: all applications and tickets
    object-index.json          generated by CI: UUID -> owning app, status, target (cross-app lookup)
    registry/                  known issues (KI-), risks (RK-), single allocator
  apps/<app>/
    _app/
      STATUS.md                generated by CI: every ticket of this app, stage, owner, blockers
      catalog.json             generated from the export: UUID, type, owner app, usedBy, version hash
      scope-map.json           components (entry-point UUID + name) and their object UUIDs
      slices.json              ticket-sized slices: slice id, owned objects, externals, wave, round, Jira keys (section 5.1)
      migration-map.json       UUID -> target artifact, repo, contract, ticket, status
      discovery/               Alina's outputs (independent track)
      inventory/               Anton's outputs (independent track)
      reconciliation/          single discrepancy log + R1..R4 reports (section 8)
    PROJ-123/
      status.md                generated aggregate of lanes/*.md: stage, owners, scope ids, links
      lanes/                   one file per lane (ba, architecture, qa, java, angular): stage, owner, PR links
      scope.md                 generated context pack for this slice: owned objects, paths to their analyser JSON, externals, stories, contract excerpts
      log/                     one append-only file per run id
      handoffs/                <from>-to-<to>-<n>.md
      ba/  architecture/  qa/  artifacts per role (contracts live in architecture/)
      dev-java/  dev-angular/  design notes and evidence only; code is in the backend and frontend repos
  .github/CODEOWNERS           path -> role owner
```

**Why `_app/` and `PROJ-123/` both exist.** An inventory feeds many tickets and exists before tickets do,
so it cannot belong to one ticket. Canonical, app-wide material lives in `_app/` and tickets reference it.
Ticket-scoped work lives in the ticket folder. Stage tickets such as "Inventory and Discovery" get a
folder as well.

### The portfolio: the level above the applications

Everything under `apps/<app>/` answers questions about **one application**. The `portfolio/` folder
answers questions that **span applications**, which no single application folder can answer. It is not an
application and has no code. It is the shared index, registry and status of the whole migration programme.

| Portfolio file | Question it answers | Written by |
|---|---|---|
| `apps.json` | Which applications exist, where are their analysis folders and code repos, who owns them, what stage are they in, which other applications do they depend on? | architect and maintainers, by PR |
| `object-index.json` | For any Appian object UUID: which application owns it, is it migrated, and where is the target? (the cross-application lookup that stops duplicate conversion) | **CI, generated** from every `migration-map.json` |
| `registry/` | Which known issues (`KI-`) and risks (`RK-`) exist across applications, with codes that never collide? | BA owner or CI, single allocator |
| `STATUS.md` | Where is every application and every ticket right now? | **CI, generated** |
| `waves` (proposed) | In which order do applications migrate, given their dependencies (shared applications first)? | architect, by PR |

The portfolio idea is not new here. `appian-ba-analysis` already has a **Portfolio Index** and a project-level
registry of known issues and risks, and `appian-verify-cross-application` checks the dependencies between
applications and external systems. The portfolio folder is where those project-level documents live.

Who uses it, and for what:

- **A new team member** opens `portfolio/STATUS.md` first, then goes to their application.
- **An agent about to convert an object** looks it up in `object-index.json`, which may point into another
  application's folder.
- **Eduardo** uses `apps.json` and the waves to decide which application or shared component goes first.
- **Anton** allocates known-issue and risk codes in `registry/`, so two applications never reuse a code.

### What "generated by CI" means

Nobody edits `STATUS.md`, `object-index.json` or a ticket's `status.md` by hand. A CI job (for example
GitHub Actions) runs after every merge. It reads the YAML front matter of the lane files and the migration
maps, and writes the summary tables and the index. The repo holds no migrated code, so the CI bot is
allowed to push the generated files straight to `main` (limit the bot to those generated paths).
Each person edits only their own lane file, so people never conflict on one shared file. The same job
validates schemas, scans for secrets and checks path ownership.

**Lifecycle.** The repo is kept after the migration. Bug fixing and gap rounds on migrated code
([section 13](#13-after-migration-uat-defects-and-gap-rounds)) need its analysis, discrepancies, quirk (`QK-`) and
deviation (`DV-`) decisions and parity evidence. Keep it private. It contains client application analysis, so
treat it as confidential and grant access only to the team. When an application is in `maintenance` and its
history is no longer needed, its folder can be made read-only.

### Lane file `PROJ-123/lanes/java.md`

The YAML front matter is read by CI and by agents. The body is for people.

```markdown
---
ticket: PROJ-123                # Jira story of the slice (also the folder name)
slice: SL-loan-app-001          # stable slice id from slices.json (section 5.1)
subtask: PROJ-126               # Jira sub-task of this lane, from slices.json jira.subtasks
lane: java                      # ba | architecture | qa | java | angular | fix
stage: dev                      # inventory | stories | architecture | qa-baseline | dev | qa-parity | uat | done
round: 1                        # 1 = first migration; 2+ = gap round (section 13)
owner: mindia
component: "a1b2c3d4-..."       # entry-point UUID of the slice's component
owns: ["a1b2c3d4-...", "e5f6a7b8-..."]   # object UUIDs this lane works on
reconciliation: reconciled      # open | in-review | reconciled
blocked_by: []
links:
  jira: https://<jira>/browse/PROJ-123
  prs: ["<backend repo>#42"]
---
## Summary
Short human summary. Open questions: ...
```

---

### Code repositories and parallel lanes

```mermaid
flowchart LR
  TW["knab-team-work: analysis, contracts, status"]
  BE["app-backend repo (Java)"]
  FE["app-frontend repo (Angular)"]
  JI["Jira PROJ-123"]
  TW -- "contract version pinned (contract.lock)" --> BE
  TW -- "contract version pinned (contract.lock)" --> FE
  BE -- "PR titled PROJ-123, link in lanes/java.md" --> TW
  FE -- "PR titled PROJ-123, link in lanes/angular.md" --> TW
  JI --- TW
  JI --- BE
  JI --- FE
```

- **Code PRs happen in the backend and frontend repos.** They keep their own protected `main`, review
  rules and Jenkins gates. Java and Angular never wait on each other at repo level.
- **One repo pair for all Appian applications.** Several applications are migrated at once in
  `appian-backend` and `appian-frontend`, so parallel work is separated by module, not by repo:
  - **One module per Appian application** (Gradle subproject `apps/<app>/`, Angular lazy-loaded feature
    library `projects/<app>/`). `shared-common` is a module as well, and the other modules depend on its
    public API only, never on its internals. An architecture test (ArchUnit, Nx or ESLint module boundaries)
    fails a PR that crosses this rule.
  - **CODEOWNERS per module.** The module's Java or Angular owner reviews. Shared files (root
    `build.gradle`/`settings.gradle`, `package.json`, `angular.json`, app shell routing, security
    configuration, CI files) are owned by the Java lead (Mindia) and the Angular leads, and are changed in small,
    separate PRs.
  - **Files that collide when several modules change them at once.** Use Flyway migrations per module
    (`db/migration/<app>/`) with timestamp versions, not sequential numbers. Register routes per feature
    library so no one edits a central route list. Manage dependency versions in one catalog
    (`libs.versions.toml`) that only the leads change.
  - **Merge queue** on `main` in both repos. Parallel PRs from different applications are then rebuilt
    together before they merge, and green-alone but red-together merges cannot happen.
  - **The PR names its application.** The migration block carries `app:`. The required check validates the
    UUIDs against that app's `catalog.json`, and rejects a PR that changes another app's module without
    listing it.
  - **One `contract.lock` per module** (`apps/<app>/contract.lock`). Calls between backend modules inside
    the repo go through the shared-common module's Java API. The OpenAPI contract is what Angular and Java
    agree on.
  - **Jenkins builds only what changed.** Build and test the changed modules and the modules that depend on
    them, so one application's PR does not wait for every application's tests.
- **`knab-team-work` is the only coordination point.** Lane files, handoffs, the reconciliation folder
  and the contracts live there. The code repos hold no coordination files.
- **Contract first.** Eduardo's OpenAPI contract and mock live in `architecture/` of the ticket (or in
  `_app/`). Each code repo pins the contract version it implements (`contract.lock`). Angular codes against
  the mock while Java builds the real endpoint. A contract change is its own small PR that both lanes review.
- **Traceability across repos.** Branches and PR titles start with the ticket key (`PROJ-123/java-...`).
  PR templates carry the component (entry-point UUID) and object UUIDs (Appian) or the unit ids (code to code,
  see [section 5.2](#52-other-sources-net-and-react)). `team-sync finish` records the
  PR links in the lane file, and Jira links them to the ticket.
- **Agent working directory.** A developer agent runs in the code repo and reads the ticket folder of
  `knab-team-work` through a sibling checkout (for example `../knab-team-work`), summary first.
  Role-profile agents are installed at repo level in the code repos and kept out of commits
  (`.knab-agents-state`).
- **Open point:** the conversion run state (`.conversion/<slice>/`, `conv-state`) lives where the converter
  runs. Check whether its location is configurable, so it can point into the ticket folder of
  `knab-team-work`.

### Ownership and coordination (no claim branch)

Nothing here is hand-edited. Agents call one script, `team-sync`, which performs fixed git operations.
There are no leases or claim files. Ownership is visible in Jira and in the lane file, and git settles the
rare race.

- **Ownership is the Jira assignee plus `owner` in `lanes/<lane>.md`.** The unit is `ticket:lane`
  (`PROJ-123:java`, `PROJ-123:angular`, `PROJ-123:qa`). Only two people in the same lane overlap, so Java
  and Angular work in parallel on one ticket.
- **`team-sync start PROJ-123 --lane java`** is read-only. It pulls `main`, reads the Jira assignee and the
  lane file, and warns if someone else owns the lane ("assigned to Gaziz, continue anyway?"). A person
  can override with a logged reason.
- **Shared objects.** Before converting, an agent looks the UUID up in the cross-app `object-index.json`
  (generated from every app's `migration-map.json`). The claim is the `in-progress` entry that
  `team-sync start` adds to `migration-map.json` and pushes directly to `main`. If two people push at once,
  git rejects the second push (non-fast-forward). `team-sync` then fetches, rebases and repeats the lookup,
  which now shows the object as taken. This is the compare-and-set, with no extra mechanism.
- **Known limits.** Jira cannot assign atomically, so two people can both assign themselves; the second
  assignment is visible and the start-up warning catches it. For a team of eleven working at human pace
  this is acceptable. Add real claims later only if duplicated work shows up in practice.
- **Releasing or taking over work is a direct edit.** There are no leases, so a registration does not
  expire by itself. When someone is away or leaves, the owner, their lead or the new owner releases it
  directly in `knab-team-work`. They change `owner` in the lane file and set the `migration-map.json` entry
  back to `planned`, or to the new owner. Do this through `team-sync release PROJ-123 --lane java --reason
  "..."` (or `--reassign <person>`) rather than by hand, so the JSON is schema-checked and the reason is logged.
  Then change the Jira assignee. A hand edit is allowed, and CI validates it after the push.
- **Stale work is reported, not expired.** The CI status generator lists every `in-progress` entry that has
  no PR and no lane-file change for 5 working days. The list goes in `portfolio/STATUS.md` under
  "Stale", and the lead decides whether to release it.
- **`run.lock` stays** (local, git-ignored). It stops two sessions on the same checkout.
- **Lane files and status.** Each lane writes only its own `lanes/<lane>.md` through `team-sync`.
  `status.md` and the `STATUS.md` files are generated.
- **Two local agents, two team-sync steps.** `team-sync` is a separate agent from the coding agent (Java
  or Angular). `team-sync start` checks ownership, runs the dedup lookup, registers `in-progress` and prints
  what to read. Only when it passes does the coding agent start. The coding agent works in the code repo and
  opens the PR. `team-sync finish` then updates the lane file and handoffs, records the PR link and posts a
  short Jira comment. A session-end hook can remind the person to run it.
- **The bot owns PR-driven statuses.** A PR is reviewed and merged long after the local session ends, so
  `in-review`, `migrated` and `verified` come from the CI bot reacting to PR events, never from `team-sync`.
- **How changes land in `knab-team-work`.** The repo holds no code, so working data is pushed directly to
  `main` by `team-sync` and the bot. `team-sync` validates the JSON against its schema before pushing, and a CI
  check runs after each push. Files that define the plan (`slices.json`, `scope-map.json`, `apps.json`, a new
  `catalog.json`, `.github/`, schemas, CODEOWNERS) go through a PR with auto-merge once CI is green and
  the CODEOWNER (Eduardo or Anton) has approved.

---

## 4. How a local session shares its work

```mermaid
sequenceDiagram
  autonumber
  participant P as Team member
  participant H as Hooks (.github/hooks/team-sync.json)
  participant TS as team-sync scripts
  participant CA as Coding agent (Java or Angular)
  participant TW as knab-team-work (main)
  participant CR as Code repo (backend or frontend)
  participant JI as Jira
  participant BOT as CI bot
  P->>CA: open session in the code repo on the PROJ-123 branch
  rect rgb(235, 245, 255)
  Note over H,TW: sessionStart hook: team-sync start
  H->>TS: start (ticket from the branch name, lane from config)
  TS->>TW: git pull
  TS->>JI: read ticket, status and assignee
  TS->>TW: read lanes/*.md and the object-index.json lookup
  TS->>TW: register in-progress in migration-map.json (direct push, retry on conflict)
  TS-->>H: write marker file: ok, or refused with the reason
  TS-->>CA: print the context pack (summary first, details only if needed)
  end
  rect rgb(255, 245, 235)
  Note over H,CA: preToolUse hook: team-sync check
  CA->>H: about to edit a file or run a command
  H-->>CA: deny with the reason while the marker is missing or refused
  CA-->>P: report the refusal and stop, a person decides
  end
  CA->>CR: write code and tests, open PR with the migration block
  rect rgb(235, 255, 240)
  Note over H,JI: sessionEnd hook: team-sync finish
  H->>TS: finish (PR found from branch and ticket key)
  TS->>TW: update lane file and handoffs, add PR link (direct push)
  TS->>JI: short comment with links
  Note over TS: no PR yet: exit 0, change nothing, run again later
  end
  CR->>BOT: PR ready for review, merged, reverted
  BOT->>TW: set in-review, migrated, needs-rework (direct push)
  TW->>TW: CI regenerates STATUS.md and object-index.json
```

Without hooks the coding agent runs the same two scripts itself, as its first and last step (see below). The
diagram is the same, only the caller changes.

**Tiered context** (the main token saver): `status.md`, then the app and component summaries, then
full artifacts. Agents are told not to read downward unless the ticket needs it.

**Conflict-free by design**

- One owner per path (CODEOWNERS). Changes inside your own path auto-merge when CI is green, so a
  time-zone gap does not wait on a reviewer.
- One log file per run id. Generated files (`STATUS.md`, `progress.md`, indexes) are produced by CI
  and never edited or merged by hand.
- Known-issue and risk codes (`KI-`, `RK-`) have a single allocator (CI or the BA owner).
- Record decisions and open questions in files and Jira. Session transcripts stay local.

### Wrapping the coding agent: start and finish

`team-sync start` and `team-sync finish` are short deterministic scripts, not agents holding a conversation, so
they cost no tokens. The coding agent runs `start` as its first step and `finish` as its last, so no one has to
remember either. This can be one session: `start`, the Java or Angular work, the PR, then `finish`.

- **`start` is a gate.** It exits non-zero when the ticket or lane is owned by someone else, or a unit is
  already `in-progress`, `in-review`, `migrated`, `verified` or `accepted`. The one exception is the `fix`
  lane: a Bug or Gap ticket that names the unit may reopen it
  ([section 13](#13-after-migration-uat-defects-and-gap-rounds)). On refusal the agent stops and asks the human; it
  never overrides on its own (an override needs a logged reason from a person). On success it prints the context
  pack (`status.md` first) so the agent knows what to read.
- **`finish` runs after the PR is raised.** It records the PR link in the lane file, writes the handoff and
  posts the short Jira comment. It finds the PR from the branch or ticket key, takes no hand-typed links and is safe
  to run twice.
- **`finish` must not depend on the session that ran `start`.** Chat context is disposable (principle 1), so
  `finish` works from files and git only (lane file, branch, PR) and can run from any session, later.
- **A forgotten `finish` is not fatal.** The CI bot still sets `in-review`, `migrated` and `verified` from PR
  events. Only the lane file update, the handoff and the Jira comment are missing.
- **Wiring.** Two layers. The common instructions of the `core` profile tell every role's agent to run `start`
  first and `finish` last, which works in any client. Where the client supports hooks, the code repo also ships
  one hook file, `.github/hooks/team-sync.json` (named after the script it calls), so nobody has to remember:
  - `sessionStart` runs `team-sync start`, which prints the context pack and records the result in a marker file.
    A start hook cannot stop the session, so the gate is a second hook.
  - `preToolUse` runs `team-sync check`, which denies file edits and shell commands while the marker is missing or
    holds a refusal. This is what makes `start` a real gate when hooks are on.
  - `sessionEnd` runs `team-sync finish`. It cannot ask the agent anything, so `finish` finds the PR from the
    branch and ticket key itself. If there is no PR yet it exits 0 with a one-line note and changes nothing (the
    lane stays `in-progress`); run it again after the PR exists.

  The hook file only calls the scripts. All rules stay in `team-sync`, so a client without hooks behaves the same
  through the instructions. The hook schema and event names (`sessionStart`, `preToolUse`, `sessionEnd`; a
  `bash` and a `powershell` command per entry) are those of GitHub Copilot CLI and must be checked against the
  current docs before the template is published.
- **Working directories and access.** `start` and `finish` run against the `knab-team-work` checkout (a sibling of
  the code repo, push access needed); the coding agent works in the code repo. The Jira token comes from the
  environment, never from files.

**Exists today and reused:** state ledger with input hashes and stale units, atomic writes,
reconcile-on-resume (`appian-ba-analysis/agents/shared/run-state-and-logging.md`) and the
`.conversion/<slice>/` state and approval gates (`conv-state`).
**Gap:** the single-writer `run.lock` is a local file and does not protect work across machines. The
Jira assignee and lane owner cover that for people, and git settles shared-object races.

---

## 5. End-to-end delivery flow

```mermaid
flowchart TD
  X["Appian export imported, catalog.json generated"] --> D["Alina: discovery and analysis (independent)"]
  X --> I["Anton: inventory and user stories (independent)"]
  D --> R{"Reconciliation: coverage and semantic comparison"}
  I --> R
  R -- "discrepancies" --> F["Anton and Alina resolve against the export, Eduardo arbitrates design questions"]
  F --> R
  R -- "reconciled" --> SL["Slicer cuts reconciled components into slices, Eduardo and Anton review (section 5.1)"]
  SL --> J["Anton creates Jira epics and stories from slices.json"]
  J --> E["Eduardo: ADRs, API contracts, target design attached to tickets"]
  J --> Q["QA: scenarios from stories, baseline run on the source app"]
  E --> V["Java and Angular engineers implement, PRs linked to the ticket"]
  Q --> V
  V --> G["Jenkins gates on the PRs"]
  G --> P["QA: rerun the same scenarios on the migrated app (dev), parity report"]
  P --> U["UAT on test: client acceptance"]
  U -- "accepted" --> Z["Done: application complete (section 13.4)"]
  U -- "defects and gaps" --> FX["Bug and Gap tickets: fix lane, gap round (section 13)"]
  FX --> G
```

Reconciliation is a **gate per component**, so QA can start on clean components while others are
still being fixed.

### 5.1 From the whole application to ticket-sized slices

Discovery and analyser output cover the whole application, which is far too large for one agent
session. Work is cut into **slices**: logical, testable chunks. A slice maps to one Jira story. Agents
read only the slice's context pack, never the whole-application JSON.

```mermaid
flowchart TD
  A["Whole app: catalog.json, discovery and analyser JSON, scope-map.json"] --> S["Slicer: script proposes slices, agent refines"]
  S --> R["Review: Eduardo (design), Anton (business sense)"]
  R --> SL["slices.json: slice id, owned objects, externals, wave, round"]
  SL --> J["Jira script (S3): story and lane sub-tasks per slice, under the component epic"]
  J -- "keys written back to the jira block" --> SL
  SL --> B["Context pack per slice: generated scope.md and the files it lists"]
  B --> W["Work units inside the slice (conv-planning plan.json)"]
  W --> C["Commits and PRs in backend and frontend repos, tagged with the ticket key"]
```

**How a slice is cut**

- **Vertical and testable.** One user-visible capability end to end (for example a record type with its
  interfaces, process model, rules and integrations). It has its own QA scenarios and can be validated alone.
- **Dependency-aware.** The slicer walks the dependency graph from the entry points in `scope-map.json`.
  Everything a slice needs is either **owned** by it or listed as **external**: a shared object already
  migrated (use its contract) or planned (code against the mock).
- **Size-capped.** A cap on object count, the discovery complexity score and the estimated token size of
  the context pack. An oversized slice is split at the weakest dependency edge.
- **One owner per object.** Each object belongs to exactly one slice; other slices reference it as
  external. This stops two tickets converting the same object and uses the same `migration-map.json`
  lookup as the dedup design (section 7).
- **Ordered in waves.** Shared and low-level objects first, then the slices that depend on them.

**What agents read.** `scope.md` is generated by a script, not written by an agent. For a slice it extracts
the owned objects and paths to their analyser JSONs, external dependencies with status and contract
excerpts, the stories and acceptance criteria that belong to it, the relevant ADRs and contract parts, and
the QA scenarios. A pack that is too large is a signal to split the slice. Inside a slice, `conv-planning`
breaks the work into ordered units with test plans.

**How a slice is tied to Jira.** A slice exists before its Jira story does, and a Jira key can change (for
example when a ticket moves to another project). So the slice has an id of its own, and the Jira keys are
attributes of the slice:

- **Slice id.** The slicer gives every slice a stable id `SL-<app>-NNN` (for example `SL-loan-app-001`), which is
  never reused. `migration-map.json`, `object-index.json`, `ownedBySlice` and `dependsOnSlices` use this id.
- **`jira` block.** The slicer leaves it empty. After the slices are approved, the Jira script (S3) creates the
  story under the component's epic and one sub-task per lane in `lanes`. It then writes their keys back:
  `jira.story`, `jira.subtasks.<lane>`, the label `jira.label` (`slice-SL-loan-app-001`, also set on the Jira
  issues, so you can search from Jira to the slice) and `syncedAt` plus `syncedHash` (a hash of what it wrote).
- **The epic is not repeated.** It comes from `scope-map.json` (`jiraEpic` of the slice's component).
- **No slice status field.** Slice status is derived from the lane files and `migration-map.json`, and is shown
  in `STATUS.md`. Jira status is set by `team-sync` and the bot (section 14).
- **People and PRs use the Jira key.** Ticket folders (`PROJ-101/`), branches, PR titles and the PR migration
  block keep using the Jira story key, because that is what people know. CI resolves it to the slice through
  `jira.story`. A lane file records both `ticket` and `slice`, plus its lane's `subtask`.
- **No work before the story exists.** `team-sync start` refuses a ticket that is not the `jira.story` of an
  approved slice (or a Bug or Gap linked to one, section 13). It checks the assignee of the lane's sub-task from
  `jira.subtasks`.
- **Bugs, gaps and rounds.** `team-sync start --lane fix` adds the Bug or Gap key to `jira.related` of the
  slice that owns the object. A gap slice carries `round: N` and the gap ids in `gaps`, and starts with an empty
  `jira` block like any new slice.
- **Drift check.** A nightly CI job compares Jira with `syncedHash`. It lists every mismatch in `STATUS.md`
  under "Jira drift" and never overwrites. Examples: a story whose summary or scope was edited in Jira, a story
  split or deleted, a lane sub-task missing, a Jira issue with a `slice-` label that no slice lists. If a story is
  split in Jira, the slices are split by a `slices.json` PR, and S3 links the new stories.

**Jira, PRs and commits.**

- Epic per component (entry-point UUID), story per slice, sub-task per lane (from the slice's `lanes`).
- Branch names and PR titles begin with the ticket key. Each commit carries a trailer such as
  `Refs: PROJ-123` plus the object UUIDs it covers. One ticket can have many PRs across the backend and
  frontend repos; the lane file lists them and Jira links them.
- Tickets come from slices, not directly from the inventory. The ticket is a reference and orientation
  point, not the content source. The content comes from the reconciled analysis and the contracts. If
  the ticket text and the artifacts disagree, the artifacts win and a discrepancy is raised. Scope and
  links are written from the repo to Jira in one direction by a script.

**Improvements to build**

| # | Improvement | Owner (proposed) |
|---|---|---|
| S1 | `slicer` script and agent (extend `conv-planner`) and the `slices.json` schema. First check how the existing conversion kit defines a slice for Appian. | Maintainers, Eduardo |
| S2 | Context-pack generator that writes `scope.md` with a size budget | Maintainers |
| S3 | Script that creates or updates Jira epics, stories and lane sub-tasks from `slices.json`, writes scope and links to Jira one way, writes the keys and `syncedHash` back into the `jira` block, and runs the nightly drift check | Anton, Maintainers |
| S4 | Agreed PR templates (migration block, drafts: [Appian](../templates/code-repo/.github/pull_request_template.md), [code to code](../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md)) and commit convention, with the required check in each code repo | Maintainers, Java and Angular leads |
| S5 | Bot job in `knab-team-work` that reads merged PRs and updates `migration-map.json` and `object-index.json` | Maintainers |

### 5.2 Other sources: .NET and React

The model above is written around Appian, where every object has a UUID and a dependency graph is exported.
For .NET and React the process is simpler because the migration is code to code, scoped to a business
context. The same three layers, lanes, `team-sync` and PR bot apply. Only the key and the slicing input change.

| | Appian | .NET or React |
|---|---|---|
| Stable key | object UUID | a unit id: the entry point of the business scope, for example an HTTP route (`POST /loans`), a flow name, or a React feature or page |
| Unit `kind` | `appian-object` | `endpoint`, `flow`, `ui-feature`, `shared-library` |
| Dependency input | exported dependency graph | none by hand: the coding agent finds what the entry point needs (an optional script scan can precompute it) |
| Slice | component with its owned objects | one flow or a few related endpoints, named by their top-level unit ids in `slices.json`; files are not listed by hand |
| Component (epic) | functional scope of an entry point | a business capability, for example "loan approval" |
| Source baseline (R3) | export hash | commit SHA of the source repo at analysis time |
| Parity check (R4) | scenarios against the migrated app | the same: QA scenarios, plus existing automated tests where they exist |
| Reconciliation R1 (discovery vs stories) | yes | no: the source code is the reference (see [10.2](#102-gaps-found-in-the-test-run-net-to-java-simulated)) |

**Rules that stay the same.** Each unit is owned by exactly one slice. `migration-map.json` tracks one status
per target with the same lifecycle. The PR carries the `migration` block, with the unit id in place of the UUID.
Use the [code-to-code PR template](../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md): its
block lists `units` (`unit`, `target`, `state`) instead of `objects`, allows `lane: qa` for test-only PRs (the
bot records them and changes no target status) and adds a behaviour-parity section (features, proving tests,
reproduced quirks `QK-`, deviations `DV-`). The required check validates unit ids against `slices.json`
instead of `catalog.json`, and rejects a PR that lists a unit owned by another slice.

**The unit is only the top-level entry point.** A unit id names one entry point or capability (`flow:billing-example`,
`endpoint:POST /loans`, `ui-feature:loan-form`). People write only that id and the capability it belongs to. The
coding agent finds everything the entry point needs and decides how to migrate it so that the result is working
and testable; classes and files are not traced by hand. Before it creates any class it looks up the existing
target repo and `migration-map.json`, so work done in an earlier session or ticket is reused, not rebuilt.

**How the ids connect (code to code).** Discovery lists entry points (`EP-001`, ...) and work units (`WU-001`, ...;
a split by project, not by entry point) in `codebase-map.md`. Each slice (slice id `SL-<app>-NNN`, one Jira
story, for example `SCRUM-3`, recorded in its `jira` block) owns units in `slices.json`. So the path is `EP-nnn`
-> unit -> slice id (`slices.json`) -> `jira.story`. There is no
direct entry-point-to-ticket field. The source files a unit uses are an optional, generated field
(`scope-map.json`, written by a script or by the agent at slice start, never edited by hand).

**Parallelism rules (code to code).**

- **One owner per project at a time.** Different people work on different projects, so projects do not share
  code and slices of one project run one after another. `team-sync start` warns when another person already has
  an `in-progress` unit in the same project.
- **Overlap check only when needed.** When two people must work in one project at the same time, turn on the
  overlap check for that project: the generated `scope-map.json` is compared across units, and a file reachable
  from two units moves to a `shared-library` unit that is migrated first, as with a shared Appian application.
  `object-index.json` is not needed for a single project.
- **Linked projects.** A React frontend and the backend it calls (or any project that calls another project's API)
  depend on each other through a contract (`contract.lock`) and an order set at portfolio level, not through shared files.

**When `object-index.json` is needed.** For a single application it is not: the per-app `migration-map.json`
and `slices.json` are enough. It becomes useful when units are shared across applications, such as a common
NuGet package, an auth library or a shared React component library. Its key is then the generic unit id
and `kind`. If sharing is rare, `team-sync` can scan the app maps instead of reading the generated file.
This is a build choice and does not change the design.

**To confirm with the team:** how a unit id is written for .NET and React (route, class name, or path; the drafts use
`<kind>:<name>`), and whether the optional scope map is produced by a script or by the agent.

---

## 6. Improvement A - reconciling Anton's BA analysis with Alina's Appian discovery

### What exists and what is missing

| Track | Exists |
|---|---|
| Alina | `appian-discovery` (all design objects, dependencies, complexity, design decisions) and `appian-analyser` (deep read per object, structured JSON) |
| Anton | `appian-ba-analysis`: inventory, user stories, verification (`appian-verify-consistency` checks stories against themselves; `appian-verify-inventory` checks the inventory against the raw source) |
| **Missing** | Nothing compares the two tracks, and nothing ties them to the same component scope. |

### Design

```mermaid
flowchart LR
  EX["Appian export (hash)"] --> CAT["catalog.json (script, deterministic)"]
  CAT --> SM["scope-map.json: entry-point UUID to reachable object UUIDs (reviewed once by Anton and Alina, Eduardo signs off)"]
  CAT --> DT["Alina's track: discovery and analyser JSON"]
  CAT --> BT["Anton's track: inventory and stories"]
  SM --> DT
  SM --> BT
  DT -- "tagged with component and UUIDs" --> REC
  BT -- "tagged with component and UUIDs" --> REC
  subgraph REC["Reconciler"]
    L1R["Layer 1, deterministic: UUID coverage, orphans, dependencies, integrations"]
    L2R["Layer 2, semantic: only components covered by both, one component per unit"]
    L1R --> L2R
  end
  REC --> DIS["discrepancies.json"]
  DIS --> HUM["Anton, Alina, Eduardo resolve against the export, decisions logged"]
  HUM --> GATE["Component marked reconciled"]
  GATE --> QA["QA scenario generation"]
```

1. **Shared key.** `catalog.json` is generated by a script from the export and lists every object
   with UUID, type, name, owner app, `usedBy` and a version hash. Both tracks must cite UUIDs as
   evidence. Stories carry `component: <entry-point uuid>` and `objects: [uuid...]`; so do discovery findings.
   **What a component is.** A component is a functional scope, not a new Appian object kind. Its key is
   the UUID of an **entry point** (a site page, record type, start form, triggered process model or web
   API), and its members are the objects reachable from it in the dependency graph. Name and description
   come from Appian. A script derives the groups from the discovery dependency map, and Anton and Alina
   review, rename or merge them once. Membership is many-to-many: a shared rule used by two entry points
   belongs to both, and objects owned by a common app are marked `external`. A Jira epic can serve as the
   human alias, so no second list is kept.
2. **Independence.** Neither agent reads the other's output before it finishes. Each gets only the
   catalog and the scope map. Otherwise the second analysis repeats the first and the comparison finds nothing.
3. **Reconciler, two layers.**
   - Layer 1 is set arithmetic with no tokens: objects in stories but not in discovery, objects in
     discovery but in no story (orphans), components with different object sets, mismatched
     dependencies, integrations and data entities.
   - Layer 2 is semantic and runs only where both sides cover a component. It compares story
     behaviour with the analyser JSON, one component per unit, cached by the hashes of both inputs.
   - The reconciler writes discrepancy records. It never edits either side.
4. **Truth is the evidence.** The Appian export or the running source app decides. Neither analysis does.
   Fix the story or the analysis at its source, not the discrepancy record.
5. **Gate.** QA scenarios for a component start only when it is `reconciled` (no open discrepancies,
   or each one accepted with a reason).

### Discrepancy record

```json
{
  "id": "DSC-0042",
  "component": "a1b2c3d4-...",
  "type": "missing-in-stories",
  "evidence": {
    "discovery": ["analyser/process-model/ab12...json"],
    "stories": []
  },
  "objects": ["a1b2c3d4-..."],
  "severity": "high",
  "owner": "anton",
  "status": "open",
  "ticket": "PROJ-123",
  "resolution": ""
}
```

Types: `missing-in-stories`, `missing-in-discovery`, `contradiction`, `granularity-differs`.
Status: `open`, `resolved-by-<role>`, `accepted-with-reason`.

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| A1 | `catalog.json` generator (script) and schema | Alina |
| A2 | `scope-map.json` schema and one-time agreement process | Anton, Alina, Eduardo |
| A3 | Add UUID and component (entry-point UUID) tagging to the discovery and analyser outputs. Confirm first whether `appian-discovery` already writes UUIDs or only names. | Alina |
| A4 | Add `scope` and `objects` fields to story schema and story writers | Anton |
| A5 | `reconciler` agent and skill, with the layer 1 script | Maintainers |
| A6 | `discrepancies.json` schema and decision log | Maintainers |
| A7 | Reconciliation gate in the QA scenario writer (`appian-qa-*`) | QA |
| A8 | Jira link from discrepancy to the ticket it blocks | Anton |

---

## 7. Improvement B - preventing duplicated migration work

### Facts versus state

| File | Nature | Content |
|---|---|---|
| `catalog.json` | derived and immutable per export hash | UUID, type, name, `owningApp`, `usedBy: [app_1, app_2]`, object version hash |
| `migration-map.json` | mutable state | UUID -> target artifact, repo, version, contract, ticket, status |

Keeping them apart means a status change never invalidates caches keyed on the catalog hash.

### Lookup before converting (deterministic, not by agents guessing)

```mermaid
flowchart TD
  S["Agent is about to convert object UUID"] --> L{"Look up UUID in migration-map.json"}
  L -- "migrated or verified" --> M1["Do not convert. Generate a dependency on the target contract and cite the target artifact"]
  L -- "in-progress or in-review" --> M2["Do not convert. Add blocked_by link, code against the contract or a mock"]
  L -- "planned in this slice or needs-rework" --> C
  L -- "planned in another slice" --> M2
  L -- "unmapped, owned by another app" --> M3["Do not convert here. Raise a ticket for the owning app"]
  L -- "unmapped, owned by this app" --> C{"team-sync start registers in-progress in migration-map.json (direct push to main)"}
  C -- "push rejected, fresh lookup shows someone registered it first" --> M2
  C -- "pushed" --> M4["Convert, then record target, version and contract in the map"]
  M4 --> W{"Semantic duplicate check (backstop)"}
  W -- "similar logic under a different UUID" --> H["Report as a discrepancy for a human"]
  W -- "none" --> OK["Done"]
```

A semantic duplicate check is a backstop only. It catches a copy of an expression rule with a
different UUID in another app. Report it as a discrepancy. Do not auto-merge.

### Shared applications (an Appian application used by several others)

**The problem.** In Appian, one application ("shared common") often holds objects that several other
applications use. Example: the integration `COMMON_getCustomer` is called by `loan-app` and by `other-app`.
If each application migrated everything it references, this integration would be converted twice, and the
two copies would drift apart.

**The solution in four steps** (the diagram follows the example):

1. The object is **owned by one application**, here `shared-common`. Its catalog entry says `owningApp`.
2. It is **migrated once**, into the `shared-common` module of `appian-backend` and `appian-frontend`. Its
   public API (a Java interface, and an OpenAPI file plus a mock where Angular calls it) is versioned, for
   example `v1.2`.
3. Each consuming application **does not convert it**. It marks it `external: shared-common@v1.2` in its own
   `migration-map.json` and calls it through the contract. Teams can start before the common service is done,
   by coding against the mock.
4. The generated `portfolio/object-index.json` shows every object's owner and status, so any agent can look
   up "is this already migrated, and where" without reading other applications' folders.

```mermaid
flowchart TD
  OBJ["COMMON_getCustomer: one Appian object used by loan-app and other-app"]
  OBJ --> OWN["Owned by shared-common: migrated once into the shared-common module of appian-backend"]
  OWN --> CON["Published as a versioned contract (OpenAPI) and a mock, v1.2"]
  CON --> L1["loan-app: marks it external shared-common v1.2 and calls it through the contract"]
  CON --> L2["other-app: does the same"]
  OWN --> IDX["portfolio/object-index.json shows owner and status to everyone"]
  IDX --> L1
  IDX --> L2
```

- The common app has its own folder in `knab-team-work` and its own module in each of the two Appian code
  repos. It migrates first, or in parallel with a published API and mock, so consumers do not wait.
- Because everything is in one repo, a consumer looks the object up in the generated `object-index.json`.
  What stays pinned is the **version of the common service and contract** that an app implements
  (`external: shared-common@v1.2` and `contract.lock`). A bump is an explicit change, which keeps runs
  reproducible.
- A component in an app's scope map may contain objects owned by common. Mark them
  `external: common@<version>`. The reconciler treats them as dependencies and checks the contract.
  It does not report them as missing from the app's own stories.
- **Version drift:** the same UUID can exist in two apps at different Appian version ids. Record the
  version hash in the map. When a common object changes, `usedBy` gives the impact list.
- **Object registration** is the `in-progress` entry in `migration-map.json`, pushed directly to `main` by
  `team-sync start`. If two people push at once, git rejects the second push, `team-sync` rebases and the
  lookup then shows the object as taken. No separate claim mechanism is needed.

### Who updates `migration-map.json`

Later agents rely on this file to skip work that is already done, so its status must come from evidence,
not from an agent saying "done". The writers are split by transition:

The bot reacts to **pull request events, not to individual commits**. A branch full of WIP commits proves
nothing, squash merges collapse them anyway, and per-commit updates would flood `main` with bot commits.
Only a merged PR that passed review and the Jenkins gates is evidence.

| Status | Meaning | Writer | Event |
|---|---|---|---|
| `planned` | in a slice, nothing started | slicer, via `team-sync` | slices approved |
| `in-progress` | someone is working on it | the agent starting the work, via `team-sync` | work started: direct push to `main`; if two people push at once, git rejects the second push and `team-sync` retries after a fresh lookup |
| `in-review` | PR open and ready for review | **CI bot** | PR ready for review |
| `migrated` | merged and gates green | **CI bot** | PR merged with `state: complete` (records target path, version, contract, PR link) |
| `verified` | QA parity passed (R4) on dev | **CI bot** | R4 pass in `component-status.json` |
| `accepted` | UAT passed on test | **CI bot** | UAT sign-off recorded for the component ([section 13](#13-after-migration-uat-defects-and-gap-rounds)) |
| `needs-rework` | reverted, or parity failed | **CI bot** | revert, or R4 failure linked to the object |
| `reopened` | a Bug or Gap ticket names a `verified` or `accepted` object | `team-sync start --lane fix`, via script | fix work started on a linked ticket |
| `blocked`, `external` | waiting, or owned by another app | agent or reconciler, via script | in a PR |
| `out-of-scope` | will not be migrated: dead, replaced or decommissioned | BA and architect, via PR (reason and approver required) | scope decision, for example on an `unreferenced` object |
| `deferred` | will be migrated in a later round | BA and architect, via PR (`round` required) | scope decision |

A `partial` PR keeps the object at `in-progress`. A PR closed without merging returns the object to
`in-progress` (or `planned` if no one continues).

**For deduplication, only `planned` (in this slice), `needs-rework` and `reopened` allow converting.** Every
other status means "do not convert", so `in-review` already protects an object before its merge. `migrated`,
`verified` and `accepted` are separate because merged code is not yet validated. `verified` closes the
development ticket and `accepted` closes the component.

**Status per target.** An object may need a backend and a frontend part (for example a record type with a
Java entity and an Angular model). Each entry in `targets[]` has its own `lane` and `status`, and the
object lists its `requiredLanes`. The object's status is derived from them: it is `migrated` only when every
required target is. Otherwise Java merging first would mark an object done while Angular has not started.

**Why `in-progress` is registered at the start, not by the bot.** A bot reacting to a draft PR comes too late
to stop two people starting the same object. The registration push from `team-sync start` is the claim, and
git settles the race. The bot handles the later transitions.

A CI rule rejects any human or agent PR that sets `in-review`, `migrated`, `verified` or `needs-rework` by
hand. Only the bot may. This works because every code PR carries an agreed, machine-readable template.

```mermaid
flowchart LR
  PR["Code PR in backend or frontend repo, with migration block"] --> CK{"Required check: block present and valid?"}
  CK -- "no" --> BL["PR cannot merge"]
  CK -- "yes" --> RV["PR ready for review: bot sets in-review"]
  RV --> MG["Merge and Jenkins gates green"]
  MG --> JB["knab-team-work job (scheduled poll), one at a time"]
  JB --> UP["Bot sets target status: complete means migrated, partial stays in-progress"]
  UP --> OB["Object status derived from its required targets"]
  OB --> IX["CI regenerates object-index.json"]
  IX --> LK["Next agent's lookup sees the new status"]
  QA["QA parity R4 pass"] --> VF["Bot sets verified"]
  VF --> IX
```

**Agreed PR template** (`.github/pull_request_template.md` in every backend and frontend repo; code-to-code
work uses the variant in `.github/PULL_REQUEST_TEMPLATE/code-to-code.md`, see [section 5.2](#52-other-sources-net-and-react)). The PR body
is the source of truth, because squash merges can drop commit trailers.

````markdown
## Ticket
PROJ-123

## Migration
```yaml
migration:
  ticket: PROJ-123
  app: loan-app                   # Appian application = module in appian-backend / appian-frontend
  lane: java                      # java | angular | fix
  round: 1                        # 1 = first migration; 2+ = gap round (section 13)
  fixes: []                       # Bug or GAP ids this PR closes, for example [GAP-012]
  component: a1b2c3d4-...         # entry-point UUID
  contract: v1.2                  # contract.lock version this PR implements
  objects:
    - uuid: a1b2c3d4-...
      target: src/main/java/com/knab/app/LoanService.java
      state: complete             # complete | partial
    - uuid: e5f6a7b8-...
      target: src/main/java/com/knab/app/LoanRules.java
      state: partial
```

## Notes
What was done, what remains, open questions.
````

**Commit convention** (secondary, for traceability in the code history):

```text
<type>: <short summary>

Refs: PROJ-123
Objects: a1b2c3d4-..., e5f6a7b8-...
```

**Rules**

- A required check in each code repo fails the PR when the migration block is missing, malformed, or names
  a UUID that is not in the `catalog.json` of the app named by `app:`. It also fails when the diff changes the
  module of an app that the block does not name. This needs read access to `knab-team-work` (a read-only
  token or GitHub App).
- `state: complete` for an object's target sets that target `migrated`. `partial` keeps it `in-progress`
  and records what is done.
- The bot job runs one at a time (a concurrency group), so two merges never update the file together. Start
  with a scheduled poll of PR events from the code repos (a delay of a few minutes, harmless because
  `in-review` already blocks conversion). A dispatch event from the code repo is faster but needs a token
  there, so no write token for `knab-team-work` lives in the code repos in the first version.
- Each update links the PR, the target path and the version, so a later agent can cite it as the existing
  implementation.

### Four layers that prevent duplicate work

1. **Stable key:** UUID and entry-point component key everywhere, never free text.
2. **Lookup before you start:** source side via hash-keyed ledger (unchanged hash and validated output
   means reuse); target side via `migration-map.json`.
3. **Check ownership before you work:** Jira assignee plus lane owner, checked at session start; shared
   objects registered in the migration map.
4. **Visible, conflict-free state:** `status.md`, generated `STATUS.md`, one owner per path.

Agents decide only the cases a lookup cannot, and those go to a human as discrepancies.

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| B1 | Add `owningApp`, `usedBy` and version hash to the catalog schema | Alina |
| B2 | `migration-map.schema.json` and the lookup script | Maintainers |
| B3 | Lookup step added to the converter agents (`appian-component-creator`, `appian-interface-converter`, `conv-*-converter`) and to the Java and Angular developer agents | Maintainers, Java and Angular leads |
| B4 | `portfolio/` registry and generated `object-index.json` (extend the existing Portfolio Index and `appian-verify-cross-application`) | Eduardo, Anton |
| B5 | Contract-first publishing for common apps (OpenAPI plus mock) | Eduardo |
| B6 | `external:` marker in the scope map and reconciler handling | Maintainers |
| B7 | Semantic duplicate backstop reporting into `discrepancies.json` | Maintainers |

---

## 8. Reconciliation with QA (R1-R4) and the reconciliation folder

### What exists in `appian-qa-testing`

| Check | Where |
|---|---|
| Scenarios are written only from a confirmed BA S8 release (verified stories, inventory, known issues) | design-coordinator, `qa.py check` |
| An independent reviewer checks scenarios against the BA release, followed by a manual sample (QG1) | `appian-qa-scenario-verifier` |
| A BA re-release produces a new fingerprint and QA inspects the changes | `RUN-SEQUENCE.md` |
| Failures are classified and routed to QA or BA ("BA referrals") | `appian-qa-failure-analyst` |
| Tests run on the Appian source and on the migrated Java/Angular app, with a parity review | execution agents |

QA never writes into BA outputs and never updates Jira on its own. Keep that boundary.

### What is missing

1. QA reads only BA's release, so a feature that discovery found and the stories missed is untested.
2. No deterministic traceability: nothing checks by script that every story and object has a scenario
   and that each scenario cites its story and UUIDs.
3. Failures do not feed a shared discrepancy log. A failure where the source behaves differently from
   the story is a BA or discovery defect.
4. Parity is reported per run, not per component and per ticket.
5. Scenarios for objects owned by a common app should be reused, not duplicated per consuming app.
6. QA state uses local locks, so two QA engineers could pick the same component. The Jira assignee and the
   QA lane file owner (section 3) cover this.

### Four reconciliation points

```mermaid
flowchart LR
  D["Alina: discovery"] --- R1{"R1: discovery vs stories"}
  B["Anton: stories"] --- R1
  R1 -- "reconciled component" --> Q["QA: scenarios"]
  Q --- R2{"R2: stories vs scenarios, coverage matrix"}
  R2 --> S["Baseline run on the source app"]
  S --- R3{"R3: source result vs expected behaviour"}
  R3 -- "differs: discrepancy back to BA and discovery" --> R1
  R3 -- "matches" --> T["Run on the migrated app"]
  T --- R4{"R4: parity, per component"}
  R4 --> J["Jira ticket status and dev defects"]
```

R2 and R3 partly exist (scenario verifier, failure analyst). R1 and R4 are new. One discrepancy log ties
all four together.

### Reconciliation folder

```text
_app/reconciliation/
  discrepancies.json        single log for R1-R4: id, stage, component, type, evidence, owner, status
  decisions.md              what was decided and why
  R1-discovery-vs-stories/
    coverage.json             deterministic UUID coverage, orphans, dependency diffs
    <entry-uuid>.md           semantic comparison per component
  R2-stories-vs-scenarios/
    coverage-matrix.json      component -> story -> UUIDs -> scenario ids -> automation -> last result
  R3-source-baseline/
    <entry-uuid>.md           source results vs expected behaviour; mismatches become discrepancies
  R4-parity/
    <entry-uuid>.md           source vs migrated results; defects link to dev tickets
  component-status.json     generated: per component, state of R1..R4
```

- **The log is the authority; reports are generated.** All agents write discrepancies through one script,
  so ids stay unique and the schema is checked. A defect that starts as an R3 failure and ends as an R1
  fix stays one record.
- **Each stage has a status per component** (for example R1 reconciled, R2 18 of 20 covered, R4 14 of 16
  pass). CI copies it into each ticket's `status.md`.
- **Gates follow the stages.** R1 reconciled gates scenario generation. R2 full coverage gates automation.
  R3 baseline gates migrated-app runs. R4 pass gates ticket done.
- **Ownership by path.** Alina and Anton own R1. QA owns R2 to R4. Ticket folders keep only links.
- **Failure routing.** A failure where the source differs from the story creates a `contradiction`
  discrepancy with run evidence. A target failure that matches source behaviour is a migration defect on
  the dev ticket.

### Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| A9 | Coverage matrix script (R2) and scenario tagging with component and UUIDs | QA |
| A10 | Failure-to-discrepancy routing in `appian-qa-failure-analyst` | QA |
| A11 | Parity roll-up per component into `component-status.json` and `status.md` (R4) | QA |
| A12 | Reuse of scenarios for objects owned by a common app | QA, Eduardo |
| A13 | QA lane file and component assignment in `team-sync` (replaces reliance on local locks) | Maintainers |

---

## 9. Token and speed savings

| Technique | Effect |
|---|---|
| Role profiles | fewer agent and skill descriptions loaded per session |
| Tiered context (`status.md`, summary, details) | the agent reads only what its ticket needs |
| Hash-keyed ledgers and change mode | finished units are reused; only changed inputs are redone |
| Deterministic layer first (catalog, coverage, lookup) | most comparison and dedup work costs no tokens |
| Handoff packets (manifest plus one-page summary) | the next role does not re-derive context |
| Model tiering | cheaper model for extraction and inventory passes, stronger model for architecture and review |
| Decisions as files, not transcripts | knowledge survives across people and machines |

---

## 10. Rollout plan

| Step | Deliverable | Needs |
|---|---|---|
| 1 | `catalog.json` generator, schemas for scope map, migration map and discrepancy | A1, A2, A6, B1, B2 |
| 2 | `knab-team-work` repo from a template, `team-sync` skill (start check, publish, Jira comment), ticket and lane templates, CI validator and generator, CODEOWNERS, `.team-work.json` for code repos | section 3 and 4 |
| 3 | `reconciler` agent, tested on a small Appian sample | A3 to A5 |
| 4 | `portfolio/` registry, `object-index.json` and lookup step in converter agents | B3 to B7 |
| 3b | Slicing: slicer, `slices.json`, context packs, Jira creation from slices, commit conventions | S1 to S5 |
| 4b | QA reconciliation: coverage matrix, failure routing, parity roll-up, QA lane assignment | A9 to A13 |
| 5 | Role profiles in the install scripts (done: `.github/profiles/`, `-Profile` / `--profile`) | section 2 |
| 5b | Fix lane, Gap records, extra statuses, completeness check, UAT recording | C1 to C8 (section 13) |
| 5c | Jira setup: issue types, labels, components, link types | section 14 |
| 6 | Pilot on one application, then retrospective | all |

### 10.1 Phasing and staffing

Start with Appian only, then add a code-to-code stream, then decide how to split people. Build only what the
current phase needs; do by hand what is not built yet.

| Phase | Work | Target | Tooling needed | Done by hand |
|---|---|---|---|---|
| 1 | One small Appian application, all roles | about 2 weeks | catalog and scope map (A1, A2), `knab-team-work` repo and ticket folders, lane files, Appian PR template, reconciler layer 1, role profiles | `team-sync`, status files, slicing review, QA coverage matrix |
| 2 | In parallel: one Appian application (M size) and one .NET REST API module | time-boxed after phase 1 | phase 1 tooling plus `team-sync` start/finish, slicer (S1), CI generator for status and `migration-map.json`; for .NET the [code-to-code PR template](../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md), unit ids ([section 5.2](#52-other-sources-net-and-react)) and the `net-to-java-migration` skill config | `object-index.json` (not needed for one project per source) |
| 3 | Split resources across all streams (more Appian, more .NET, React) | after the phase 2 retrospective | decided from phase 1 and 2 measurements | |

- **Phase 1 is the pilot.** It tests the whole Appian chain on a small application: discovery and BA analysis,
  reconciliation, slicing, Java and Angular PRs, QA parity. Anything that blocks the pilot is fixed first.
- **Phase 2 shows whether the two streams interfere.** Different people work on different sources, so they share no
  code. What can clash is people and review capacity: the same Java and Angular engineers, the same architect and
  the same QA. Record who worked on which stream, and how often someone had to switch.
- **Measure in phases 1 and 2** so phase 3 is a decision from numbers, not a guess: elapsed days per stage, hours
  waiting for a human gate (approval, review), tokens or agent runs per ticket, rework after QA parity, number
  of discrepancies, and idle time of each role.
- **Phase 3 inputs.** Per role (BA, architect, 3 Java, 2 Angular, QA): load per stream, which stage is the
  bottleneck, and whether a person can follow one project from start to end (preferred, it avoids lost context).
  React projects need the Angular engineers for the frontend and Java or Node expertise for the backend, so decide
  that split only after phase 2.

### 10.2 Gaps found in the test run (.NET to Java, simulated)

A simulated end-to-end run of one .NET application (3 slices, 10 tasks, 7 PRs) showed that the file model, the
ownership and dedup checks and the bot rules work together. It did not run real agents, Jira or CI, and the tools
named "to build" were stand-ins. Gaps to close before the pilot:

1. **One root folder per migration.** The `net-to-java-migration` skill accepts the source, target and workspace
   only as paths relative to one project root (no `..`), and its headless adapter checks a digest of that whole
   root. Our model has three repos: the source, the code repo and `knab-team-work`. Use a dedicated parent folder
   per migration that holds exactly those three checkouts as siblings, with `migration.config.json` in the ticket
   folder and `paths.workspace` pointing at that ticket folder in `knab-team-work`. Never use a parent that also holds
   unrelated repos: they would be digested and any change in them would stop the run. Alternative: change the
   skill to accept paths relative to the config file.
2. **Acceptance is not visible in git.** For stages 00, 04 and 06 the worker writes `result.json` with
   `awaiting-approval`, and nothing rewrites it. With the headless adapter the real approval is a receipt in the CI
   control root, outside the repo. With local agents there is no control root at all. Either way anyone reading
   `knab-team-work` would see `awaiting-approval` forever. The **CI bot owns this**: it publishes a generated
   `stage-status.json` in the ticket folder (stage, accepted state, approver, time, artifact hash) next to
   `status.md`, in the generated paths it may already write to `main`, and the status generator reads it.
   - **Local agents (the default here):** the stage artifacts for 00, 04 and 06 are pushed as a PR (or commit) that
     the CODEOWNER approves, for example Eduardo for architecture and plan, Anton for intake. The bot reads that
     approval event and writes the entry, so the approver and time come from git and no one types "approved" into a
     chat session. If the artifacts change after approval, the hash no longer matches and the bot marks the stage
     `stale`.
   - **Headless adapter (later):** the bot reads the adapter's approval receipts instead and writes the same file,
     so the format does not change.
3. **A waived quality gate needs an explicit waiver.** If CRAP measurement is out of scope, stage 09 ends `blocked`
   by design. Waiving it needs a config change, which the adapter treats as a changed run identity (earlier receipts
   become invalid), and the validator accepts any tool name, so the gate can be bypassed. Add an explicit,
   human-approved waiver to the skill contract instead of a placeholder value.
4. **Jira has one assignee per story.** The java and QA lanes of one story have different owners. Use a sub-task per
   lane, or check the assignee only for the main lane and use the lane file for the others.
5. **Lane stage vocabulary.** The lane `stage` values in section 3 (`inventory | stories | architecture |
   qa-baseline | dev | qa-parity | done`) were written for Appian. The net-to-java skill has stages 00-10 with human
   gates at 00, 04 and 06. Define the values per source type so `status.md` and the gates agree. Proposal: Appian keeps
   the list above. For code to code, the programme lane (SCRUM-1 in the test) uses the skill stage ids
   (`00-intake` ... `10-handover`), and the slice lanes use `dev`, `qa-parity`, `done`.
6. **Cross-slice task dependencies.** The skill's plan has tasks with `depends_on`, and tasks of one slice may need
   another slice's tasks (a flow needs the shared runtime). Put task ids and cross-slice dependencies in `slices.json`
   so `team-sync start` can set `blocked_by` automatically.
7. **Reconciliation R1 is Appian only.** R1 compares Anton's stories with Alina's discovery, which exist only for
   Appian. For code to code the source code is the reference: R3 is the source commit SHA, R4 is parity, and
   requirements (stage 03) take the place of stories. The guide's R1 to R4 text and the lane field `reconciliation`
   apply to Appian; code-to-code lanes use `n/a`.
8. **Where slicing happens in the net-to-java flow.** The skill's stages are 00 intake, 01 discovery, 02 inventory,
   03 requirements, 04 architecture, 05 test strategy and 06 plan. It does not mention slices or Jira stories, but
   the model needs them: slices are cut from the discovery and inventory output, reviewed by Eduardo and Anton, and
   Jira stories are created from them before development. In the test run slicing was inserted after stage 03 and
   before stage 04, so the architecture and the plan could refer to slice tickets and each plan task named the slice
   it belongs to. Treat this as the proposal: add a slicing step after stage 03 (script proposes, agent refines,
   Eduardo and Anton approve `slices.json`), and make the plan (stage 06) assign every task to a slice.

Details and the produced example files are in the test run's findings; secret scanning of `knab-team-work` is
tracked separately.

## 11. Decisions needed from the team

1. ~~One `knab-team-work` repo for all applications?~~ **Decided: yes.** No client rule requires separation,
   and the client does not need the repo after migration (archive or delete it then).
2. Does `appian-discovery` already write object UUIDs, or only names?
3. Who is the single allocator for `KI-` and `RK-` codes: CI or the BA owner?
4. Who signs off the scope map: Eduardo alone, or Eduardo plus Anton and Alina?
5. Is GitHub confirmed for client artifacts, or do client rules require Azure DevOps or SharePoint?
6. Can the conversion run state (`.conversion/<slice>/`) be pointed at the ticket folder in `knab-team-work`?
7. How is the contract versioned and pinned: tags in `knab-team-work`, or a published package?
8. ~~Can a CI bot write generated files to `main`?~~ **Decided: yes**, because the repo holds no migrated
   code. Limit the bot to the generated paths.
9. **Decided: phased start.** Phase 1 is one small Appian application (about 2 weeks). Phase 2 is one M-size Appian
   application plus one .NET REST API module in parallel. Resources are split after phase 2 ([section 10.1](#101-phasing-and-staffing)).
10. Which .NET REST API module is the phase 2 candidate, and who owns it (a Java engineer, with the architect for the contract)?
11. **Decided: one Java repo and one Angular repo for all Appian applications**, one module per application.
    Non-Appian sources get their own repos (section 3).
12. **Decided: source applications are frozen.** There are no source releases during the migration, so no
    source-change process is needed. An emergency change in a source app is raised as a Gap (section 13).
13. **Decided: `knab-team-work` is kept** after the migration for bug fixing and gap rounds (section 3, Lifecycle).
14. **Decided: environments are dev, test and prod.** Test is UAT, and client acceptance happens there (section 13.1).
15. **Decided: backups** are Mindia for Eduardo, Ievgen for Alina and Aykui for Anton (top of this document).
16. Jira: is the project company-managed or team-managed, and who has Jira admin rights? This decides what
    can be set up (section 14).

## 12. Example files

Draft examples, all drafts for team discussion and not final schemas. They use one fictional application
(`loan-app`) and one shared application (`shared-common`), with the same object UUIDs across files, so one
object can be followed from the catalog to the migration map. The
[README](../templates/team-work-repo/README.md) lists who writes each file and which section describes it.

| File | Section |
|---|---|
| [`portfolio/apps.json`](../templates/team-work-repo/portfolio/apps.json) | 3 |
| [`portfolio/object-index.json`](../templates/team-work-repo/portfolio/object-index.json) (generated) | 3, 7 |
| [`apps/loan-app/_app/catalog.json`](../templates/team-work-repo/apps/loan-app/_app/catalog.json) (generated) | 6, 7 |
| [`apps/loan-app/_app/scope-map.json`](../templates/team-work-repo/apps/loan-app/_app/scope-map.json) | 6 |
| [`apps/loan-app/_app/slices.json`](../templates/team-work-repo/apps/loan-app/_app/slices.json) | 5.1 |
| [`apps/loan-app/_app/migration-map.json`](../templates/team-work-repo/apps/loan-app/_app/migration-map.json) | 7 |
| [`apps/loan-app/_app/reconciliation/discrepancies.json`](../templates/team-work-repo/apps/loan-app/_app/reconciliation/discrepancies.json) | 6, 8 |
| [`apps/loan-app/_app/reconciliation/component-status.json`](../templates/team-work-repo/apps/loan-app/_app/reconciliation/component-status.json) (generated) | 8 |
| [`.../R1-discovery-vs-stories/coverage.json`](../templates/team-work-repo/apps/loan-app/_app/reconciliation/R1-discovery-vs-stories/coverage.json) | 6 |
| [`.../R2-stories-vs-scenarios/coverage-matrix.json`](../templates/team-work-repo/apps/loan-app/_app/reconciliation/R2-stories-vs-scenarios/coverage-matrix.json) | 8 |
| [`apps/loan-app/PROJ-101/lanes/java.md`](../templates/team-work-repo/apps/loan-app/PROJ-101/lanes/java.md) | 3 |
| [`apps/loan-app/PROJ-101/handoffs/ba-to-qa-001.json`](../templates/team-work-repo/apps/loan-app/PROJ-101/handoffs/ba-to-qa-001.json) | 4 |
| [`code-repo/.team-work.json`](../templates/code-repo/.team-work.json) | 3 |
| [`code-repo/contract.lock`](../templates/code-repo/contract.lock) | 3 |
| [`code-repo/.github/pull_request_template.md`](../templates/code-repo/.github/pull_request_template.md) (Appian) | 7 |
| [`code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md`](../templates/code-repo/.github/PULL_REQUEST_TEMPLATE/code-to-code.md) (.NET, React) | 5.2, 7 |

---

## 13. After migration: UAT, defects and gap rounds

> **Status: To build.** Sections 3 to 8 end at `verified`. This section covers the time after that: client
> acceptance, bug fixing on migrated code, and further rounds for anything the first round missed,
> misinterpreted or deferred. The goal is an application that is fully migrated and works like the source.

### 13.1 Environments and where each check runs

| Environment | What runs there | Who | Result |
|---|---|---|---|
| Source (frozen Appian) | R3 baseline runs. It is the reference for any "how should it behave" question. | QA | expected behaviour |
| dev | Jenkins deploys `main` of both code repos after each merge. QA runs R4 parity against the source. | QA | `verified` per component |
| test (UAT) | Release candidates promoted from dev. Client key users run acceptance. | client key users, QA records | `accepted` per component, or Bug tickets |
| prod | Cutover per application, after the completeness check passes (13.5) | architect, Alen (DevOps) | application in `maintenance` |

- **Promotion rule.** Only builds that passed R4 on dev for the components in the drop go to test. A fix for a
  UAT defect goes through dev and the R4 rerun for that component first, and then goes to test again.
- **Recording UAT.** QA writes the UAT result for each component in
  `_app/reconciliation/UAT/<entry-uuid>.md` (scenarios run, result, approver, date, Jira links). The bot reads
  it and sets the component's objects `accepted`. The client approver for each application is named in
  `apps.json` (`uatApprover`).

### 13.2 Classifying a defect

Every defect is classified before anyone fixes it, because the class decides what the right behaviour is.
`appian-qa-failure-analyst` proposes the class (extension of A10). QA confirms it, and the BA confirms
misinterpretations.

| Class | What decides correct behaviour | Handling | Status effect |
|---|---|---|---|
| `parity` (target differs from source) | the frozen source app | fix lane | object `reopened`, then the normal path |
| `quirk` (target reproduces a source bug) | a person: BA and client | keep it as `QK-`, or fix it as a deviation `DV-` | unchanged, or `reopened` |
| `misinterpretation` (story or scenario was wrong) | source evidence | Gap (13.4): fix the story, then the scenario, then the code | component back to R1 |
| `missed` (behaviour not migrated at all) | source evidence | Gap (13.4) | new or reopened slice |
| `environment` (configuration, data, access) | DevOps | no code change | none |
| `change` (new requirement, no source behaviour) | client product owner | normal story, no migration objects | none |

### 13.3 The fix lane

- A Bug ticket (or a Gap ticket, 13.4) links to the original story and names the component and the object
  UUIDs (or the unit ids for code to code). It gets a small ticket folder with `lanes/fix.md`.
- `team-sync start PROJ-456 --lane fix` is the one case where `start` accepts `verified` or `accepted`
  objects. It only accepts objects named in the ticket, and it sets them `reopened`. The usual ownership
  and dedup checks still apply: a second fix on the same object is refused while the first is open.
- The PR carries `lane: fix` and `fixes: [PROJ-456]`. After merge the bot sets the objects `migrated`.
  R4 for the component sets them `verified`, and the UAT retest sets them `accepted`.
- **Each fix adds the test that would have caught it.** QA adds or corrects the scenario in the R2 coverage
  matrix. A fix PR with no new or changed scenario id needs a reason in the PR.
- **Maintenance uses the same lane.** After cutover the application's stage in `apps.json` is `maintenance`.
  Bugs use the fix lane. Changes (class `change`) are ordinary stories with `objects: []` in the PR block,
  and the bot changes no migration status for them. This is the normal SDLC with the same agents: the
  `java-dev` and `angular-dev` profiles, Jenkins gates and the QA regression suite built during migration.

### 13.4 Gap rounds: missed, misinterpreted or deferred work

A **gap** is behaviour of the source that the migrated application does not have, or has wrongly, because an
earlier step missed or misread it. Gaps come from UAT, R4 failures that trace back to analysis, developers and
QA noticing something, the completeness check (13.5), and `deferred` objects whose round has come.

Gaps are records in the same log as discrepancies (`_app/reconciliation/discrepancies.json`), so there is one
place to look:

```json
{
  "id": "DSC-0107",
  "stage": "gap",
  "type": "missed-in-migration",
  "origin": "uat",
  "round": 2,
  "component": "a1b2c3d4-...",
  "objects": ["f9e8d7c6-..."],
  "rootCause": "slicing",
  "evidence": { "source": "R3-source-baseline/a1b2c3d4.md#scenario-14", "uat": "PROJ-480" },
  "severity": "high",
  "owner": "anton",
  "status": "open",
  "ticket": "PROJ-481"
}
```

Types: `missed-in-migration`, `misinterpreted`, `deferred-due`. `rootCause` is one of `analysis`, `stories`,
`slicing`, `conversion`, `scenario` or `agent-library`.

```mermaid
flowchart TD
  IN["Gap reported: UAT, QA, dev, completeness check, deferred round due"] --> CL["Classify (13.2) and write the gap record"]
  CL --> LO{"Object in catalog.json?"}
  LO -- "no" --> DX["Discovery defect: Alina or Ievgen check the export, catalog updated"]
  DX --> IM
  LO -- "yes" --> IM["Impact: usedBy, slices, contracts, scenarios"]
  IM --> SL{"Object owned by an open slice?"}
  SL -- "yes" --> RS["Add to that slice"]
  SL -- "no" --> GS["New gap slice in slices.json, round N, approved like any slice"]
  RS --> CM["Change mode: re-analyse only the impacted records (inventory, stories)"]
  GS --> CM
  CM --> R1["Component back to in-review: R1 for the impacted part"]
  R1 --> R2["R2: scenarios added or corrected"]
  R2 --> DEV["Fix lane or normal lanes, PR with round N and fixes"]
  DEV --> R4["R4 on dev, then UAT on test"]
  R4 --> ACC["accepted"]
  CL -- "rootCause agent-library" --> LIB["PR to knab-ai-sdlc-agents (conv-lessons), so the next application avoids it"]
```

- **A round is a planning batch.** Gaps found during one UAT drop are collected, sliced and planned together as
  round N. A high-severity gap goes straight in without waiting for the batch.
- **Change mode already exists for BA work** (`appian-ba-analysis/agents/shared/change-mode.md`: a change plan,
  then a patch-merge, then a check that nothing else changed). A gap round reuses it. Only the impacted records
  are re-analysed, and unchanged reconciled parts keep their status.
- **Root causes are counted.** The retrospective after each round reads `rootCause` across gaps. Many
  `slicing` gaps mean the slicer rules need fixing. Many `agent-library` gaps mean an agent or skill needs a fix
  before the next application.

### 13.5 When an application is fully migrated

"Done" for an application is a check that a script runs, not an opinion. A `completeness` script runs in CI
for each application and writes its result into `_app/STATUS.md`. The application can be cut over when every
item passes:

1. **Every object has a final status.** Every UUID in `catalog.json` is `accepted`, `external` (with the owning
   app accepted) or `out-of-scope` (with approver and reason). The counts of `planned`, `in-progress`,
   `deferred` and `reopened` objects are zero.
2. **No silent drops.** Every `unreferenced` object (already flagged by `appian-discovery` and the inventory
   as a `scope-undecided` candidate issue) has a scope decision. Every active object that no entry point
   reaches (timer or scheduled process models, web APIs called only from outside, groups, email templates,
   data stores) belongs to a slice. The slicer uses them as extra roots next to the scope-map entry points.
3. **Nothing open.** No open discrepancies or gaps. Every `QK-` and `DV-` has a recorded decision.
4. **Tested.** R2 coverage is 100%, R4 passes for every component, and UAT has accepted every component.
5. **Beyond functional parity.** A checklist per application has an owner and a result for each of: security
   and role mapping, data migration, cases still in progress at cutover, integrations and connected systems,
   notifications and documents, scheduled jobs, reports, performance and audit. The source being frozen does
   not remove its data or open cases; who owns their migration is still to be decided.

For code to code (.NET, React) item 1 uses the unit list. The script lists every route, controller, job and page
at the source commit, and each one must map to a unit with a final status. Code-to-code has no R1 (section
10.2), so this is how a missed endpoint is found.

### 13.6 Improvements to build

| # | Improvement | Owner (proposed) |
|---|---|---|
| C1 | `team-sync start --lane fix` and the `reopened` status; `team-sync release` / `--reassign` | Maintainers |
| C2 | Gap types, `round`, `origin` and `rootCause` in the discrepancy schema | Maintainers, Anton |
| C3 | `accepted`, `reopened`, `out-of-scope` and `deferred` in the `migration-map` schema; bot reading UAT results | Maintainers |
| C4 | `completeness` script per application (Appian catalog; code-to-code entry-point enumeration) | Maintainers, Alina |
| C5 | Slicer extra roots for active objects that no entry point reaches; scope decisions for `unreferenced` objects | Alina, Eduardo |
| C6 | Promotion rule dev to test in Jenkins and the UAT record | Alen (promotion), QA (UAT record) |
| C7 | Defect classes in `appian-qa-failure-analyst` and the regression-scenario rule | QA |
| C8 | Non-functional parity checklist per application | Eduardo, QA |

---

## 14. Jira setup

> **Status: proposal.** What can be configured depends on the project type and on who has admin rights
> (decision 16 in section 11). Open **Project settings**. A team-managed project says so in the sidebar, and
> there the project admin can add issue types and statuses. In a company-managed project, statuses, issue types,
> custom fields and link types need a Jira administrator.

The design works with Jira's defaults and needs no admin changes. Everything Jira cannot hold is in the lane
files in git. Admin changes are optional improvements.

| What | Who can set it up | How we use it |
|---|---|---|
| Issue types Epic, Story, Sub-task, Bug | exist by default | Epic = component (entry point), Story = slice, Sub-task = lane (java, angular, qa), Bug = defect (13.2) |
| Gap issue type | admin (company-managed) or project admin (team-managed) | optional. Without it, a Gap is a Story with the label `gap` |
| Labels | anyone, no admin | `lane-java`, `lane-angular`, `lane-qa`, `lane-fix`; `round-2`, `round-3`; `gap-missed`, `gap-misinterpreted`, `gap-deferred`; `defect-parity`, `defect-quirk`, `change`; `found-dev`, `found-uat`; `slice-SL-<app>-NNN` on every story and sub-task of a slice (section 5.1). Scripts set labels from a fixed list, so there are no typos |
| Components | project admin | one per Appian application (`loan-app`, `shared-common`), the same as the module name, for filters and boards |
| Fix versions | project admin | UAT drop or wave (`uat-2027-01`) |
| Link types `blocks`, `relates to`, `duplicates`, `clones` | exist by default | `blocks` = `blocked_by` in the lane file; `relates to` = Bug or Gap to the original story; `duplicates` = a semantic duplicate (B7) |
| Statuses and workflow | admin (company-managed) or project admin (team-managed) | keep the defaults To Do, In Progress, In Review, Done. Only if admin is available, add `UAT` and `Reopened` |
| Custom fields (UUID, round) | admin | not needed. UUIDs live in the repo, and each ticket links to its ticket folder |
| Automation rules | project admin (Jira Cloud) | optional, for example to close the Story when all its sub-tasks are Done |
| API token for `team-sync` | each person, from their own Atlassian account | environment variable, never in files |

**Status mapping** (scripts move the status, and people assign and comment):

| Jira | Sub-task (lane) | Story (slice) | Epic (component) |
|---|---|---|---|
| To Do | `planned` | no lane started | |
| In Progress | `in-progress` (set by `team-sync start`) | any lane in progress | any slice in progress |
| In Review | `in-review` (set by the bot) | | |
| Done | `verified` | all lanes `verified` | every object `accepted` (UAT) |

- **One direction.** Scope, links, labels and status go from the repo to Jira, written by `team-sync`, the bot
  and the slice script (S3). If a person moves a status by hand, the next sync reports the mismatch in
  `STATUS.md` and does not overwrite it.
- **One assignee per story** (section 10.2, item 4). The Story assignee is the main lane owner, and each lane
  sub-task has its own assignee. `team-sync start` checks the sub-task of its lane, found in
  `slices.json` (`jira.subtasks.<lane>`).
- **Slice to Jira correlation** is kept in the `jira` block of each slice in `slices.json`: story, lane
  sub-tasks, related Bug and Gap tickets, label, `syncedAt` and `syncedHash`. The nightly drift check is
  described in section 5.1.
