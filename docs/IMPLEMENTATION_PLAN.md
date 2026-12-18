# Shared agents: architecture and implementation plan

Status: implementation started. The native local-only factory agent and its 13
skills with bundled references, offline spend reporting, a self-contained Java
application skill and folder scope READMEs are present.
Windows/PowerShell and macOS/Bash local copy scripts now support both scopes,
dry runs, identical-copy skips, ownership-checked updates and conflict refusal.
The native .NET-to-Java migration capability and its
[owned headless stage adapter](../.github/skills/net-to-java-migration/references/headless.md)
are also present, with mock invocation/receipt/source-guard tests. Real runtime
and CI route acceptance remain unverified.
Runtime fixes, remaining
agents, release management/rollback and CI jobs are pending.
See the [repository overview](../README.md) and the
[standalone team guide](TEAM_GUIDE.md).

## 1. Requirements and boundaries

This is a shared team capability library, not a job-title access hierarchy.
BA means business analyst. SA means solution architect, not systems analyst.
Anyone may select another role's expertise for their work item. Existing
authorization, independent review, branch protection, and deployment gates remain
in force; selecting a role never grants those permissions.

Support daily SDLC work and direction-specific migrations, including .NET to
Java and React to Angular, through exactly two execution modes:

| Mode | Execution | Responsibility |
|---|---|---|
| Local interactive | GitHub Copilot Desktop or CLI in the consumer project | Human-driven investigation, design, implementation, and review |
| Headless factory | Selected dmtools runtime invokes the approved provider on isolated CI workers | Approved lifecycle stages, validated outputs, controlled publishing |

**Team members do not install or run dmtools on local machines.** Local work
uses Copilot Desktop/CLI directly. Factory execution, diagnostics requiring
dmtools, and reproducible headless test runs stay on isolated CI workers.
The local-only factory specialist now supports GitHub Actions and Jenkins setup/
configuration/extension, Jira, Confluence and Copilot integrations. Assign one
owner per stage and do not duplicate lifecycle loops. Jenkins remains delivery
CI/CD target; existing Actions examples are not proof of Jenkins integration.
Dart is default; Java DM.AI is an explicitly selected alternative, not automatic
fallback. Do not introduce another orchestrator, mandatory SDK
service, marketplace, or agent platform.

Project facts remain project-owned: requirements, architecture and ADRs, source
and target boundaries, approved deviations, build tools and exact gate commands,
tracker statuses, repository/job identifiers, and environment approvals.
Requirements and architecture must be explicit artifacts, not shared chat memory.
Jira lifecycle integration is optional and project-specific; GitHub Issues is
not mandatory.

**Recommended local installation:** shared agents and self-contained skill
bundles at user level, with project-specific skills/instructions/specifications
in the consumer repository. Repository-only installation is a supported
alternative. These are installation scopes, not additional execution modes.
Personal catalogs do not become a dependency of the headless factory.
Company team members use their authorized GitHub accounts and repository access
to clone the shared library normally; local onboarding does not require commit
pinning or approval of a payload release. The guide covers Windows/PowerShell
and macOS/Terminal, including their personal native paths and project usage.
Refresh both consumer source and the shared library through Git. Local users
pull the latest shared default branch and rerun their scope's sync script.
Headless jobs fetch the latest requested project ref and shared branch once at
startup, record the resolved revisions and keep those snapshots fixed for the
run. "Latest at startup" is compatible with reproducibility; never pull new
content halfway through a stage or re-use stale approval on a changed revision.

**Java builds use Gradle, not Maven.** Use the committed Gradle Wrapper:
`.\gradlew.bat build` on Windows and `./gradlew build` on Linux/Jenkins,
plus the project's exact additional gate tasks. Gradle version, build scripts,
gate wiring, and thresholds remain project-owned; do not introduce Maven.

## 2. Current state versus target

| Area | Evidence/current state | Target/pending work |
|---|---|---|
| Shared content | Factory agent/14 factory skills, self-contained `java-best-practices` and native .NET-to-Java migration agent/skill | Remaining lean roles/directions; verify actual provider use of bundled migration stages/contracts |
| Java architecture | Java 21/Spring Boot 3/PostgreSQL 16/Azure target with .NET mappings; build guidance corrected to Gradle | Separate generic guidance from explicit project target constraints; retain Gradle for Java builds |
| Discovery | Legacy consumer `.knab-agents` paths embedded through `cliPrompts`; native source files are present | Local personal/repository discovery verified in supported clients; headless pinned repository payload in actual launch cwd |
| Context loading | Prompt arrays include skill bodies and extensive instructions | Small runtime bridge; selected skill loads natively; references load on demand |
| Project gates | Reference Java consumer uses Gradle; shared build instructions now use the Gradle Wrapper | Project-owned Gradle tasks and thresholds; conflicts rejected before launch |
| Orchestration | Reference dmtools runners inherit development/review packs and merge prompt arrays | Pin and audit inherited packs, provider launch, and effective permissions |
| CI dispatch | Reference Jira SM dispatches an Actions workflow; merge trigger uses `workflow_run` | Jenkins dispatch, state reconciliation, and GitHub commit-status adapter |
| Releases/install | Personal/repository scripts sync additions and ownership-checked updates on Windows/macOS; no release manager delivered | Optional release/rollback tooling; latest-at-startup headless snapshots and separate runtime locks |
| Factory specialist | Native local-only `ai-sdlc-factory-agent` and all 14 skill bundles now present | Verify selected-client discovery; keep procedures on demand, without local dmtools or headless use of this agent |

The inspected dmtools `cli_command_builder.dart` joins `cliPrompt`/`cliPrompts`;
its `InstructionProcessor` embeds recognized file paths. Missing/unreadable
paths may remain unchanged, ordinary URLs are not fetched, and path normalization
needs Windows/Linux verification. This processor is not native skill discovery.
The external provider/parent-pack wrapper has not been fully verified.

Existing runner contracts must survive the transition, including development,
review, rework outputs and formal GitHub review behavior. Restricted reference
reviewers allow view/grep/glob/create/edit, limit writes to `outputs/**`, and deny
shell and URL access. Their native skill capability requires explicit validation.

## 3. Composition architecture

| Layer | Purpose | Not its responsibility |
|---|---|---|
| Roles | Responsibilities and decision boundaries | Copying every stack's standards or granting approval authority |
| Instructions | Small baseline and narrowly scoped rules | Entire procedures or library-wide eager loading |
| Skills | Reusable procedures with discovery metadata and progressive context | Lifecycle scheduling |
| Migrations | Direction-specific mappings and parity criteria | A separate agent for every role/stack/direction combination |
| Specs/contracts | Expected inputs, outputs, templates, exit criteria | Unrecorded chat-dependent handoffs |
| dmtools | Lifecycle orchestration and state integration | Replacing native Copilot skill loading |

Technical stack expertise belongs in relevant skills and their demand-loaded
references, not a separate `stacks` layer or directory. No `adapters` directory
is needed: headless provider integration belongs in dmtools-dart/effective
wrappers, while native-file installation/sync remains a minimal integration
task, not a separate architecture layer or competing orchestrator.

Proposed library layout (not all directories exist):

```text
knab-ai-sdlc-agents\
  README.md
  docs\
    IMPLEMENTATION_PLAN.md
    TEAM_GUIDE.md
  scripts\                       local PowerShell/Bash copy scripts and offline tests
  .github\
    agents\                      native role definitions; first factory agent present
    skills\                      native Dart/Java bundles with references
    instructions\                short native rules and supporting common/Java guides
  migrations\
    net-to-java\                 direction-specific mappings
    react-to-angular\
  specs\                         input/output contracts and templates
```

The former root `skills\java\java-best-practices` is now native
`.github\skills\java-best-practices`; root common/Java instruction files moved to
`.github\instructions`. Short `.instructions.md` entrypoints provide scoped rules;
long plain `.md` guides remain on demand rather than eagerly loaded checklists.
Legacy consumer references to removed root paths need a deliberate integration
update; this repository change does not patch external runners.
`java-best-practices` now bundles its rules in
`references\best-practices.md` and four supplements (engineering principles, Java,
testing and IaC standards). The migration skill bundles ported mapping/pitfalls,
guardrails, per-stage playbooks and artifact templates, loaded on demand; copy its complete directory to either local
scope. The old `.github\instructions\java\best_practices.md` is a compatibility
link only, not a skill dependency.
Discovery uses immediate unique skill directories.
Preserve every bundle's referenced files and licenses. A resolver must reject
missing dependencies, duplicate names, stale references, and conflicting
instructions; do not assume undocumented prompt precedence resolves conflicts.

**No composition schema or new profile engine is needed.** *(Updated: role profiles were added later as plain
install manifests, `.github/profiles/<name>.profile`, one asset per line, used only by the install scripts and
checked by `scripts/validate-catalog.py`; see [TEAM_OPERATING_MODEL.md, section 2](TEAM_OPERATING_MODEL.md#2-three-layers).
They select which native files to install and do not change how agents are composed.)*
Use native selectable `.agent.md` agents, natively discovered `SKILL.md`
procedures, common/path-scoped `.instructions.md`, and project artifacts.
Existing dmtools runner configurations suffice for headless Jenkins orchestration.
Installation/sync only packages dependencies and safely places owned native files;
it is not a new profile engine. Local payload identity is its revision/checksums,
not dmtools, pack, or backend configuration.

### Target role catalog

| Role | Typical responsibility | Boundary |
|---|---|---|
| Business analyst | Requirements, acceptance criteria, questions, traceability | Does not invent business approval |
| Solution architect | Options, ADRs, boundaries, target architecture | Records decisions needing accountable approval |
| Developer | Scoped implementation and focused validation | Cannot self-approve or bypass project gates |
| Java developer | Native entrypoint for Java implementation and approved migration slices, using shared Java skills/instructions | Gradle-only builds; same approval and source-boundary constraints as Developer |
| Reviewer/technical lead | Independent technical review and verdict | Restricted writes; review is not deployment authority |
| QA/test | Test strategy, contracts, parity evidence | Reports gaps rather than inventing success |
| DevOps/delivery | Pipeline and delivery design, operational evidence | Protected credentials and environment gates remain separate |
| ai-sdlc-factory-agent | Local-only specialist for factory setup/configuration/extension and diagnostics using DM.AI, Actions/Jenkins, Jira/Confluence/Copilot | Not a headless worker; no local dmtools or implicit publishing/dispatch/merge/deploy |
| Migration analyst | Discovery, feature inventory, mappings, parity risks | Respects configured source immutability |
| net-to-java-migration (present) | Native .NET-to-Java stages, artifacts, semantic parity and offline tooling | Local or consumer-configured headless use; actual runtime/gates remain project-owned |

See the [implemented migration guide](../migrations/net-to-java/README.md).

A useful native **Java developer** entrypoint is allowed; keep it lean and reuse
shared developer responsibilities and Java skills/instructions instead of cloning
every procedure. Alternatively, Developer can use applicable Java skills and
scoped instructions. Neither path requires a custom profile. A BA may select
Java developer for a .NET-to-Java slice; a Java developer may select BA for
acceptance criteria or SA for an ADR. Avoid an agent per role/stack/migration
combination. Tool access and approvals still follow project policy; small tasks
need only relevant capabilities, not an entire multi-agent ceremony.

### First implemented `ai-sdlc-factory-agent` and skill set

The specialist is present at
`.github\agents\ai-sdlc-factory-agent.agent.md`, with native
14 native skill bundles under `.github\skills`, including `dmtools-dart` and
`dmtools-java` plus the 11 focused factory skills in the table below.
Select it locally in Copilot to design, configure, extend or review factory
configuration and analyze sanitized evidence without installing dmtools.
It is local-only: exclude it from headless catalogs and runner selection.
Actual factory execution and dmtools-based validation occur on headless workers.
Other native agents/procedures remain planned; adding files is not evidence of
successful client discovery or an executed factory pipeline.

The user-specified reference agent
`C:\Users\SvetlanaIlyankova\.claude\agents\dmtools-ai-sdlc-factory.md`
and its 13 named skill directories under
`C:\Users\SvetlanaIlyankova\.claude\skills` were inspected on 2026-12-11.
These are adaptation inputs, not runtime dependencies on one user's home folder.
Exclude unrelated, synced, and `.trash` skills. Capture provenance, ownership,
licenses, and referenced assets before importing; do not blindly copy personal
paths, credentials, unsupported flags, or runtime-specific assumptions.

| Reference skill | Native capability/adaptation |
|---|---|
| `dmtools-factory-architecture` | Factory architecture and ownership; distinguish dmtools-dart from the reference dm.ai Java runtime |
| `dmtools-cli-setup` | Implemented native `dmtools-dart` adapts the corrected personal Dart reference; separate `dmtools-java` uses verified DM.AI docs for an explicitly selected Java alternative |
| `dmtools-agent-authoring` | Runner/pack authoring, inheritance audit, input/output contracts and deterministic validation |
| `github-actions-sdlc-pipeline` | Implemented focused Actions/Jenkins integration knowledge; explicit stage ownership, not duplicate factory execution |
| `copilot-fa-provider` | Native Copilot provider integration and least privilege; no mandatory fa harness or failover platform |
| `sdlc-tracker-integrations` | Project-selected tracker/wiki/SCM integration and safe lifecycle mapping |
| `factory-ops-troubleshooting` | Sanitized Jenkins evidence, blocked/resume, locks, retries and controlled reproduction |
| `ai-context-engineering` | Native progressive loading, small bridges, supported observations and evidence-based budgets |
| `agentic-orchestration-patterns` | Select minimal stage/worker patterns; deterministic lifecycle remains dmtools/Jenkins-owned |
| `ai-sdlc-security-governance` | Least privilege, untrusted-input boundaries, approved publishing, audit and human gates |
| `token-burn-monitoring` | Deterministic loop/retry/usage monitoring using verified available telemetry |
| `token-spend-tracking` | Usage rollups and budgets; cost estimates only with verified pricing/accounting |
| `agent-repo-scaffolding` | Native managed payload and project-specific configuration; ownership-safe updates |

All 13 shared names are now implemented: `dmtools-dart`, `dmtools-java` and the
11 focused names in the table. The reference `dmtools-cli-setup` becomes separate
Dart/Java knowledge; `copilot-fa-provider` is not imported as a mandatory fa
provider skill. Every bundle has a short procedure and demand-loaded reference.
The spend bundle adapts the source script with explicit validation, synthetic
fixtures and focused tests; it does not claim real pricing or deployed monitoring.
Keep the role's catalog as routing metadata, not all skill bodies. Load only the
skills needed for the task. Source file presence is not client invocation evidence.

Reference caveats: the agent describes an Actions-centric four-repository
ecosystem and recommends fa in some cases; these are not target requirements.
Its original setup/ops skills included local dmtools execution; the setup skill
is corrected below. The context/provider skills
include fa-specific budgets, cache accounting, compaction, flags, and tool
permissions. Do not transfer those claims to dmtools-dart/Copilot without
verification. In particular, replace floating pack pins, broad allow-all examples,
personal absolute paths and local-runtime instructions with the agreed target
constraints; verify Actions/Jenkins dispatch separately.
The implementation now adapts the requested reference capabilities into native
bundles, removing local dmtools commands, unsafe approval shortcuts, floating
pins and unverified fa-specific context/accounting assumptions.

The personal `dmtools-cli-setup\SKILL.md` reference has now been replaced at the
user's request with dmtools-dart/Jenkins-only guidance, based on the inspected
Dart README, repository guidance, configuration reader, CLI surface and installer.
The native Dart bundle now adapts this corrected reference; its personal update
alone did not install a shared skill or change dmtools-dart runtime code.
The Dart installer currently has optional global skill installation sourced from
Java dm.ai and best-effort checksum checks. Jenkins bootstrap must verify approved
checksums independently, disable uncontrolled global skill installation through
the pinned supported mechanism, and materialize the approved project payload.
Do not treat the installer as proof of native progressive-loading integration.

## 4. Native integration and progressive loading: critical fix

### Local installation scopes and headless materialization

For capabilities intended for both modes, the same versioned native content must
be installed at the developer's chosen personal/repository scope and materialized
in the actual headless Copilot cwd. Compare the shared worker-capability subset,
not the entire directory tree: local-only agents and project additions differ.
The factory specialist is an intentional local-only exception: never select or
publish it as a headless worker. Local Copilot needs no dmtools.

The recommended local layout on Windows is:

```text
C:\Users\<user-name>\.copilot\
  agents\ai-sdlc-factory-agent.agent.md
  skills\<unique-name>\
    SKILL.md
    references\...
    templates\...
    scripts\...
consumer-project\
  .github\
    copilot-instructions.md        project-owned baseline
    instructions\*.instructions.md project-specific scoped rules
    skills\<project-unique-name>\SKILL.md
    agents\<project-unique-id>.agent.md  optional project specialist
  docs\                           requirements, architecture, ADRs and specs
```

PowerShell `$HOME` identifies the actual Windows home directory;
`%USERPROFILE%` normally resolves to `C:\Users\<user-name>`.
Equivalent macOS/Linux personal roots are `~/.copilot/agents` and
`~/.copilot/skills`; on macOS these normally expand under `/Users/<user-name>`.
Use platform-correct paths and Gradle Wrapper commands: Windows
`.\gradlew.bat build`, macOS/Linux `./gradlew build`. Personal and repository
discovery must be checked on both Windows and macOS; Linux Jenkins remains
separate headless verification. Do not put project facts or library-maintenance instructions
into global configuration. Specs remain project artifacts loaded when referenced,
not an automatically discovered skill directory.

Repository-only local installation instead copies the selected shared agents
and complete skill folders into that project's `.github` locations. The same
native repository layout is used for the approved headless worker payload:

```text
consumer-project\
  .github\
    copilot-instructions.md       project-owned baseline; preserve
    agents\<role>.agent.md         selected native roles; local-only agent excluded on workers
    skills\<unique-name>\
      SKILL.md
      references\...              preserve bundle-relative links
      templates\...
      scripts\...
    instructions\*.instructions.md project-approved scoped rules
  <project-artifact-location>\     requirements, ADRs, contracts, evidence
  <shared-payload-manifest>\       release identity/checksums/ownership; location pending
```

Copy complete skill directories, not just `SKILL.md`. Every portable skill's
references/templates/scripts must resolve within its own bundle; project input
paths are explicitly supplied task inputs, not hidden installation dependencies.
Skills use `.github\skills\<name>\SKILL.md`, not arbitrary Markdown files directly
under `.github\skills`. The local copy scripts locate this library's source
catalog, validate all destinations before copying, skip identical bundles,
update only unmodified managed bundles, reject conflicts/links, and leave project
instructions and unrelated assets untouched. They never commit, push or switch branches.
Both offer a no-write preview. No future materializer is required to start a
local session. `.knab-agents-state` records fingerprints automatically under the
chosen native root; it is local bookkeeping, not a runtime lock or user-entered
pin. Keep it out of project commits. Unknown differing copies and manual edits
block updates; obsolete files inside an unmodified managed bundle are replaced.
Entire retired/renamed bundles require owner review rather than automatic pruning.
Release management and general rollback remain separate pending work.

Avoid duplicate shared IDs in personal and repository locations. Current CLI
documentation gives personal agents precedence for the same filename-derived ID;
project-specific agents and skills should use distinct names rather than rely on
overrides. Verify behavior in the pinned CLI/Desktop versions. Select the agent
for the session through `/agent` or the picker; project instructions apply to
selected CLI session agents unless disabled. Delegated custom subagents require
separate supported-version checks, including `include-custom-instructions: true`
where needed; do not assume they inherit project instructions automatically.

Verify local agent discovery, `/skills list` and `/skills get <name>` against the
intended source path; use `/skills reload` or restart after updates. Desktop's
picker and Customize skills view must expose the intended catalog. Listing is
not invocation evidence. Preserve manual files and refuse conflicting copies.

Separately, factory maintainers own headless `.dmtools` configurations, trusted
Jenkins pipeline code, and a runtime lock for dmtools, inherited packs, and the
headless CLI/provider/model. These may be tracked in the same repository, but
are consumed only by Jenkins and are not local Copilot prerequisites. The shared
payload manifest is distinct from this headless runtime lock.

A sibling or nested `.knab-agents` checkout alone does not make its content
natively discoverable in another project. Native files now live under this
library's `.github`; integration still needs ownership-safe placement in the
personal native roots or the consumer's actual working directory. Any future
library `.github\copilot-instructions.md`
is for maintaining this library, not a replacement for consumer instructions.
Use scoped instruction globs, not giant library-wide path rules.
On Jenkins, isolate or explicitly validate home/config discovery sources so
uncontrolled personal agents/skills cannot contaminate the approved payload.
Workers bootstrap independently; a developer's user-level installation is
neither copied implicitly nor required to run the factory.

### Replace eager `cliPrompts`

Remove `SKILL.md` bodies, huge checklists, and exhaustive reference documentation
from effective prompts, including inherited parent packs and wrapper additions.
Renaming prompt concatenation or manually reading every skill at startup is not
a fix. `pack:` resolves dmtools pack content, not this arbitrary repository.

The runtime bridge may contain only task/runtime context, required input
locations, a small baseline if not already auto-loaded, required skill names,
and output-contract references. It must not concatenate skill bodies.
At startup, only brief baseline and discovery metadata should load. Selected
skill instructions load on native invocation; relevant specs, references,
templates, and scripts load when required. Mandatory security policy remains
enforced and cannot be treated as optional lazy content.

Optional skills auto-select from descriptions. Required stages explicitly
request a named native skill through syntax supported by the pinned client.
The documented interactive prompt pattern is `Use the /<skill-name> skill...`;
it is not proof that every headless wrapper supports the same route. Verify
the pinned CLI/provider behavior before publishing automation examples.
Do not assume a generic `--agent` flag or explicit skill tool is available.

Preflight must verify actual cwd, materialized payload, referenced inputs,
required skill capability, model/backend, and least-privilege permissions.
Missing required skills/dependencies or unsupported invocation block the run
explicitly. Never fall back to prompt stuffing or silently leave a missing path.
Restricted reviewers must retain native skill access while denying shell and
unauthorized writes; resolve conflicts safely, not with blanket permissions.
No `@` include of the whole library or recursively reading every reference.

### dmtools-dart target-repository work package

Implement the runtime changes in the **dmtools-dart target repository**, with
coordinated changes to the effective provider/parent-pack wrapper where it owns
launch or permissions. This shared library owns the native content, contracts,
and adaptation plan; it must not hide runtime fixes inside skill prose.
No sibling repository is changed by this documentation assignment.

dmtools prepares and observes native Copilot execution; it must not implement
a competing skill loader or claim control over Copilot's internal context window.
Required work:

| Capability | dmtools-dart/provider responsibility | Completion evidence |
|---|---|---|
| Native preparation | Materialize or verify pinned skills and supporting assets in actual launch cwd before Copilot starts; validate names/dependencies | Launch identity and checksums match the approved native payload |
| Small runtime bridge | Pass task input locations, required skill names, output contracts, and necessary baseline only; audit all inherited additions | Effective prompt contains no skill bodies or exhaustive references |
| Native invocation | Verify noninteractive discovery, optional description-based selection, and explicit named required invocation using the pinned supported mechanism | Real provider route establishes required invocation, not just discovery |
| Least privilege | Preserve native capability and authorized supporting-file reads while denying reviewer shell/unauthorized writes | Restricted reviewer succeeds without blanket permission relaxation |
| Observation | Capture supported discovery, invocation, file-read and usage signals with their provenance; distinguish discovered/invoked/read states | Controlled fixture evidence; unavailable signals marked unavailable, not invented |
| Failure handling | Reject missing/unreadable inputs and dependencies; block unsupported invocation or required capability, including when required invocation cannot be established | Structured failed/blocked result, no prompt-stuffing fallback or success-shaped default |

Define a proposed versioned run-evidence contract before implementation. Record
run/stage ID, actual cwd, code/input revisions, library SHA/checksums, dmtools,
pack and CLI versions, backend/model, required skill names, effective permissions,
invocation outcome, validation evidence, and telemetry availability.
Discovery/invocation/file-read events must identify their source. Redact secrets;
do not archive full sensitive prompts or reference contents by default.
These are contract requirements, not claims of existing dmtools configuration
keys, event names, or supported CLI flags.

For token observation, record assembled prompt size and actual input/output usage
where exposed; record cache reads/writes separately only if the runtime reports
them with known semantics. Prompt bytes/characters are not actual token counts.
Do not double-count cache usage or equate billed tokens with context occupancy.
Record request/retry counts and stage duration where reliably observable.
Missing telemetry is unavailable, not zero. Do not transplant fa ledger semantics,
cache controls, or compaction thresholds into native Copilot.

Compare representative successful tasks against the current eager-injection
baseline under pinned versions, model, inputs, and equivalent task/validation
scope. Select budgets and loop/retry limits from measured evidence and project
policy; report regressions and tradeoffs without inventing universal token caps.
Define enforcement only for supported measured quantities, with explicit
blocked/stop outcomes and no silent truncation of required/security context.
Copilot retains its internal loading/compaction behavior; dmtools cannot guarantee
or observe it beyond supported signals.

Dependency to resolve first: identify the pinned external provider/parent-pack
wrapper's native invocation and event support. If it cannot expose evidence for
a required gate, add supported instrumentation or leave the gate unverified.
Standalone CLI output or a model saying it used a skill is not enough.

### Release acceptance criteria

Exercise the real **dmtools -> configured Copilot provider/wrapper** route, not
only a standalone Copilot smoke test:

| Case | Required evidence |
|---|---|
| Local installation scopes | On Windows and macOS, personal shared catalog plus distinct repo-specific skill/instructions works; repository-only alternative works; self-contained bundles have no sibling-guide dependency |
| Name/source isolation | Intended source paths/IDs verified; duplicate handling matches pinned client; headless discovery excludes unpinned ambient personal content |
| Native discovery | Installed target names discovered from actual launch cwd |
| Required invocation | Named stage skill invoked through supported native mechanism |
| Optional selection | Relevant description selects the intended skill |
| Unrelated negative case | Unrelated fixture skill is not invoked or body-read |
| Lazy references | Needed reference read when used; unrelated references not preloaded |
| Effective prompt | Unique unrelated skill body absent from assembled prompt, including inherited layers |
| Missing dependencies | Missing required skill/file produces explicit blocked/failure result |
| Restricted reviewer | Skill invocation works; denied shell/writes remain denied |
| Platform parity | Windows interactive Copilot placement and Linux Jenkins dmtools launch resolve correctly; no local dmtools required |
| Payload parity | Shared worker-capability SHA/checksums match local personal/repository installation and independent headless materialization; local-only factory agent excluded from headless selection |
| Contracts | Existing development/review/rework output shapes remain valid |
| Usage observation | Supported token/cache metrics have known semantics; missing telemetry explicitly unavailable |
| Consumption comparison | Matched representative tasks compare eager versus native-loading usage alongside equivalent outcome/gate evidence |

Use observable runtime events/file-access evidence where supported and controlled
fixtures with unique content. Model self-report alone is insufficient; if
instrumentation cannot establish a required property, record that gate as
unverified. Do not invent context-token thresholds or require all agents for
every small task.

## 5. Reproducibility and safe installation

For reproducible headless releases, identify the shared native payload with an
immutable library commit SHA, checksums and minimal owned-file/dependency manifest.
Local company onboarding instead uses a normal clone/local copy script and selected
native agent; it requires no SHA/checksum lock, release approval, headless runtime
lock or separate backend configuration. Recording an installed revision for
diagnostics is optional, not a prerequisite.
For normal headless runs, fetch the latest configured shared branch and resolve
the exact payload revision at startup instead of holding an indefinitely stale
preselected library commit. Record its checksums and run-required acceptance
evidence; validate all inputs before enabling publication. An explicitly
requested controlled reproduction uses its recorded revisions, not fresh HEAD.
Record the chosen personal/repository scope and installed names/paths. Shared
personal payloads stay project-neutral; project-specific additions are reviewed
in their own repository. Do not require shared copies in every repo when the
personal catalog is installed.

Separately on Jenkins, lock dmtools, inherited packs, Copilot CLI, and the selected
backend/model. Record the selected agent/stage and relevant project artifact
versions with each run. Resolve latest source branches to immutable snapshots
before launch; a mutable ref is not sufficient run evidence. Runtime/pack
`@latest` remains unsuitable for unattended bootstrap. Controlled runtime upgrades
require the same route-level tests; fetching current project/shared source is not
permission to silently upgrade those dependencies or skip gates.

If automating installation, implement minimal idempotent sync for both personal
and repository scopes with an owned-file manifest, dry run, dependency
validation, and conflict refusal. Distinguish managed files, user/project seed
files, and explicitly owned marked blocks inside instructions. Preserve manual
files and edits; do not overwrite project instructions or delete unowned files.
Rollback should restore an approved payload revision through the same ownership checks.

Source-managed AI configuration is not disposable runtime state. Existing common
rules broadly exclude `.dmtools` and CI configuration from staging; implementation
must refine that distinction for intentional configuration changes without
staging credentials, logs, inputs/outputs, caches, or generated run state.
The team guide supplies executable copy-script examples for both scopes/platforms.
These scripts do not perform Git pulls themselves, fetch releases, run dmtools,
commit/change branches, overwrite manually changed bundles or implement a release
manager. They synchronize unmodified managed bundles after the user's Git pull. A failed
copy reports an error and may leave a partial installation; it must not be
reported as completed.

## 6. Jenkins factory and integration boundaries

| Component | Owns |
|---|---|
| GitHub | Source refs, PR HEAD identity, reviews, branch protection |
| ai-sdlc-factory-agent | Local-only design/authoring/diagnostic expertise; never the factory's headless worker or runtime orchestrator |
| Jenkins factory job | Isolated checkout, bootstrap, dmtools execution, deterministic validation, archive |
| dmtools and pack adapters | Stage state, project tracker integration, dispatch/reconciliation contracts |
| Copilot CLI/provider | Agent reasoning and native capability loading within approved permissions |
| Normal Jenkins CI/CD | Build/test/security gates on exact PR HEAD, controlled deployment |
| Restricted SCM publisher | Authorized PR/comment/status publication, no implicit merge authority |
| Humans/environment controls | Material approvals, protected merges and deployments |

Factory flow:

1. Accept an approved event, manual request, or project-specific SM schedule.
2. Acquire repository + ticket/run locks across development, review, and rework.
3. Fetch current requested project refs and the latest shared-library branch,
   record their resolved revisions, and create isolated fixed snapshots.
   For an explicit reproduction use recorded revisions instead. Protect trusted pipeline
   code from execution of untrusted PR modifications.
4. Bootstrap pinned dependencies and native materialization; preflight permissions.
5. Stage versioned inputs and invoke the real dmtools route.
6. Validate output contracts and project gates deterministically.
7. Publish only authorized outputs/statuses through restricted credentials.
8. Archive sanitized inputs, artifact versions, payload lock, outputs, and evidence.

Normal CI/CD validates the exact PR HEAD SHA separately and publishes Jenkins
statuses/check URLs to GitHub branch protection. Never approve or merge against
stale head/base revisions. Deployment human/environment gates are independent of
agent output. Use isolated least-privilege credentials, secret-log suppression,
timeouts, retry/idempotency keys, and concurrency locks.

Replace Actions `workflowFile` dispatch and `workflow_run` merge triggers with
Jenkins event/status integration. Adapt or extend dmtools/pack scripts as needed:
existing Jenkins MCP trigger/build/log/artifact tools do not prove parameterized
factory dispatch or lifecycle reconciliation already exists. Define request
parameters, run IDs, status mapping, retry behavior, and exact revision checks
before enabling unattended runs.

Headless missing material decisions must return structured `blocked` or
`needs-input`, identifying the question, stage, artifact/version, and resume key.
Resume only after accountable input is recorded and the key/revisions still
match. Do not guess unattended requirements or reuse stale approvals.

### MCP and authentication

MCP connections are optional task-specific capabilities, not an alternative
orchestrator. Separate local user authentication from Jenkins service identities.
Allow only approved servers and tools, with minimum tracker/SCM/Jenkins scope.
Keep tokens out of shared prompts, repo files, logs, artifacts, and examples.
Document server/capability prerequisites; missing required access blocks rather
than weakening permissions. A BA selecting developer expertise gains no new
credentials. Backend choice (Copilot or another approved backend such as DIAL)
must be locked and tested through its actual provider route.

## 7. Daily SDLC and migration flow

Daily work selects only required role/skills, reads project facts, produces
explicit artifacts where needed, implements a scoped change, runs project gates,
and obtains normal independent review.

Migration stages: intake -> discovery -> feature inventory -> requirements as
needed -> architecture -> test/parity strategy -> task plan -> vertical slices
with per-task validation -> project gates -> parity/handover.
Each stage has an input contract, outputs, exit criteria, and accountable
approval where required. Intake, architecture, and plan approval boundaries must
be explicit; deterministic dmtools/Jenkins checks enforce headless transitions.

Source immutability is configurable at intake. When selected, enforce read-only
source mounts/permissions, separate target write scope, and before/after revision
or checksum evidence; prompt-only "do not edit source" is insufficient.
If source changes are allowed, record the exact approved boundary.

.NET-to-Java mappings cover numeric precision/rounding, dates/timezones,
null/absent values, serialization, API/error contracts, transaction semantics,
data state, and side effects. React-to-Angular mappings cover routes, state,
forms/validation, accessibility, and observable UI behavior. Record approved
deviations, not unexplained parity failures. Java builds use Gradle; exact Gradle
tasks, coverage percentages, cloud, and CRAP thresholds are selected
project-owned facts, not universal defaults.

## 8. External-reference assessment

The reference [edsv87/net-to-java-migration](https://github.com/edsv87/net-to-java-migration)
was reviewed at commit `07324bed867455b346be498de64309e0e89ba8ad`
(README, pipeline, stage skills, and Copilot adapter). Useful patterns are a
vendor-neutral core, stage input/output/exit contracts, bundled templates and
references, explicit approvals, native materialization, and managed/seed/block
ownership distinctions.

Adapt, do not transplant: its Maven/90% coverage/CRAP 8/Actions defaults are not
universal here; prompt-file shortcuts do not establish portable native discovery
across Desktop/CLI/dmtools. Prompt-maintained state needs deterministic factory
gate enforcement. License metadata was null and no root license was observed;
link and use architectural patterns only. Do not copy code or substantial prose
without confirming license or obtaining permission.

The inspected `workflow-engine-mini-java-dart` consumer and `dmtools-dart` sources
provide transition evidence, not proof of finished Jenkins/native integration.
Their exact Gradle gate tasks/thresholds, Jira settings, and output contracts
must not become global library policy. Gradle itself is the agreed Java build tool.

## 9. Implementation phases and completion gates

| Phase | Concrete tasks | Completion gate |
|---|---|---|
| 1. Inventory/contracts | Audit source instructions, consumer runners, inherited packs, wrapper flags, versions and the personal factory reference; define native agent, artifact and run-evidence contracts | Effective prompt/permission map documented; generic versus opinionated rules and reference adaptations classified; no profile schema/parser |
| 2. Native payload | Extract lean roles including `ai-sdlc-factory-agent`; adapt its 13 reference capabilities; keep bundles self-contained; provide personal/repository copy scripts; add optional owned-file upgrade/rollback | Both scripts preview without writes, copy complete bundles, skip identical copies and reject conflicts before writes; both local scopes discover intended names/sources; project files preserved; no profile parser |
| 3. Critical provider fix | In dmtools-dart/effective wrapper, replace eager prompts, support native invocation/observation, preflight, failure handling and supported usage accounting | Real Jenkins dmtools-route acceptance matrix passes, including restricted reviewer, matched consumption evidence and Windows interactive/Linux headless parity |
| 4. Native entrypoints/migrations | Provide lean daily SDLC/Java agents with reusable skills/instructions; implement .NET-to-Java and React-to-Angular artifacts/parity/source guards | Native Java entrypoint usable without a profile; representative slice per direction validates contracts, project gates, and configured source policy |
| 5. Jenkins factory | Implement dispatch/reconciliation/status adapter, locks, isolation, credential boundaries, blocked/resume | Approved request runs end-to-end; stale revision rejected; missing decision blocks/resumes safely; GitHub gets exact-HEAD CI status |
| 6. Controlled rollout | Publish approved immutable headless bundle; provide company-repository personal/repository onboarding for Windows and macOS without local SHA approval; document Jenkins request/diagnostics and ownership-safe updates | Both laptop platforms use native agents/project context without local dmtools or pinning prerequisites; controlled worker-subset parity and Jenkins route evidence archived |

Phases 2 and 3 depend on inventory/contracts; native entrypoints and migrations
depend on native integration. Unattended rollout depends on validated agents/
procedures and Jenkins boundaries.
The factory entrypoint/14 factory skills, self-contained Java application skill,
native .NET-to-Java migration agent/skill, bounded nonpublishing headless stage
adapter with protected receipt validation, and ownership-safe local sync scripts
are implemented; other role
agents remain planned. The knab Actions workflows, pipeline installer and onboarding skill are implemented and tested offline only (not run against live Jira/Copilot). No runtime fix, release manager, Jenkinsfile or
release is implemented. Open validation questions are the pinned provider invocation
mechanism, reviewer skill permissions, observability, and Jenkins lifecycle
adapter behavior; resolve them with evidence before declaring a supported release.

## 10. Official documentation

Source links supplied by the coordinating investigation, checked there on
2026-12-11. Client behavior must still be verified against the pinned version:

- [CLI skills and progressive loading](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
- [CLI personal/repository agents and instruction inheritance](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli)
- [CLI custom instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions)
- [Custom agent configuration](https://docs.github.com/en/copilot/reference/custom-agents-configuration)
- [Copilot Desktop customization](https://docs.github.com/en/copilot/how-tos/github-copilot-app/customize-github-copilot-app)
- [Programmatic CLI execution](https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/run-cli-programmatically)
- [Optional plugin authoring](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-creating)

Native plugins may be evaluated later; a marketplace is not required. If Agent
Plugins 1.0 packaging is selected, use that format's `plugin.json` schema,
immediate-child skills, MCP `mcp.json`, and Copilot agents under
`com.github.copilot\agents`; do not mix it with a legacy plugin layout.
