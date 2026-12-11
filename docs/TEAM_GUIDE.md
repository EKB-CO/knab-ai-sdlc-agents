# Team guide: shared agents and skills

For every team member, regardless of job title. BA = business analyst;
SA = solution architect. You can use another role's expertise without changing
your organizational role. You cannot acquire approval, merge, deployment, or
credential authority by selecting an agent.

## 1. What is available now

Shared common/Java guidance now lives in `.github\instructions`, and
`java-best-practices` is native at `.github\skills\java-best-practices\SKILL.md`.
The former root `instructions` and `skills` paths have been moved.
Existing consumer runners inject
shared file content through dmtools `cliPrompts`; that is not native skill
discovery. The first native agent **`ai-sdlc-factory-agent`** and its **13 skills**
are now present under `.github` with bundled references, including
**`dmtools-dart`** / **`dmtools-java`** and focused factory procedures.
Other agents, installer/release, runtime fixes and CI jobs
remain planned. Files being present does not certify client discovery.

**Java builds use Gradle, not Maven**, through the committed Gradle Wrapper.
Do not treat the existing opinionated Azure Java architecture as your project's
default. Project-approved requirements, ADRs, build commands, gates, and source/target boundaries prevail
through explicit conflict resolution, not assumed prompt precedence.

See the [overview](../README.md) and
[full implementation plan](IMPLEMENTATION_PLAN.md) for design and release gates.
Until an approved release passes those gates, work under your project's existing
approved configuration; do not claim the new setup is installed or factory-ready.

## 2. Choose one of two modes

| Mode | Use it for | Who controls the work |
|---|---|---|
| Interactive Copilot Desktop/CLI | Questions, analysis, design, scoped code/test changes, review | You, in the consumer project |
| Headless dmtools-dart factory on Jenkins | Approved repeatable lifecycle stages and validated publishing | Project-approved factory controls and accountable reviewers |

**Do not install or run dmtools on team members' local machines.** Use Copilot
Desktop/CLI directly for local work, including factory design and evidence
analysis. Execution and reproduction requiring dmtools happen only on approved
isolated headless workers. The factory specialist supports GitHub Actions and
Jenkins configuration with explicit stage ownership, Jira/Confluence and Copilot.
Jenkins remains delivery CI/CD target. The specialist itself is **local-only**
and must never be selected by headless runners.
You do not need every role or every migration stage for a small work item.
Sharing the same agent/skill content across modes does not require sharing an
orchestrator or runtime: local Copilot has no dmtools dependency.

## 3. Prerequisites and onboarding

Before using the target setup, obtain:

- An approved immutable shared-payload SHA/checksums and your supported Copilot
  client. Use the client's normal approved authentication/model selection;
  no custom YAML profiles, backend config, Dart or dmtools are required locally.
- Access to the consumer repository and your selected Copilot client, with
  organization-approved authentication and repository trust.
- Project requirements/architecture, work-item scope, output locations, build
  tools and gate commands, plus migration source/target boundaries when relevant.
- Only the MCP/service access actually required for your task; no shared tokens
  in repository files or chat.

For factory users, obtain access to the approved Jenkins request and sanitized
evidence views. Jenkins maintainers own installation/pinning of dmtools,
inherited packs, the headless provider, and service credentials. Their run
manifest records those versions; local onboarding does not install them.

No installer command or release is available from this documentation change.
The following is the **proposed onboarding process**, not an executable installer:

1. Open the actual consumer repository, not just this library checkout.
2. Obtain the approved shared-payload release identity and installation procedure from the library owner;
   do not use floating `main`, `latest`, or unreviewed parent packs.
3. Run the future materializer in dry-run mode. Check owned-file changes,
   bundle dependencies, project instruction conflicts, and native agent selection.
4. Apply only conflict-free managed changes with project authorization. Preserve
   manual files and project-owned instructions.
5. Start/reload Copilot in that same project and verify the expected agent/skill
   names. Before requesting a factory run, confirm Jenkins readiness and the
   release's route-level evidence with its owners.
6. Record the shared-payload release identity/selected agent and project artifact versions
   with the work item. No headless runtime lock is required locally.

A `.knab-agents` checkout is only source/cache; it is not native discovery.
Do not "install" by adding every skill or reference to `cliPrompts`, a global
agent, or an `@` include.

### Files in your project: local Copilot only

This is the local native Copilot layout. It requires no `.dmtools` directory,
factory configuration, headless runtime lock, or dmtools installation.

```text
consumer-project\
  .github\
    copilot-instructions.md             project baseline; do not overwrite
    agents\<role>.agent.md               managed native agents
    skills\<unique-name>\SKILL.md        managed native skills
    skills\<unique-name>\references\...  demand-loaded bundle files
    skills\<unique-name>\templates\...
    skills\<unique-name>\scripts\...
    instructions\*.instructions.md       scoped rules
  <project-artifact-location>\           requirements, ADRs, outputs/evidence
  <shared-payload-manifest>\             release SHA/checksums and owned files; location pending
```

| File class | How to handle it |
|---|---|
| Source-managed configuration | Review/commit intentional project configuration changes under project policy |
| Generated managed payload | Update through the approved manifest/materializer; do not hand-edit or overwrite blindly |
| Project/manual files | Keep ownership; resolve conflicts with maintainers before installation |
| Local outputs, logs, caches, credentials | Do not automatically stage; preserve only approved sanitized evidence |

The shared-payload manifest identifies installed content and ownership; it is
not a dmtools/pack/provider runtime lock. Generated native files may be tracked or
prepared by the approved materializer. Project-owned `.github` configuration is
not disposable state. Do not stage secrets or sweep unrelated changes into a PR.

## 4. Agent-first local usage: select expertise, then give the task

A **custom agent** is the selected role/expertise and its responsibility,
decision, and tool boundaries. A **skill** is an on-demand procedure the agent
can use for the task. Start by selecting an agent and writing an ordinary
natural-language request; you do **not** need to know or name a skill.

Only **ai-sdlc-factory-agent** is currently a native definition in this repository;
the rest of the agent catalog is planned. Its 13 native skill bundles
are present, but still verify actual client discovery. Select only names shown in
your client's agent picker. Role labels below are catalog names, not invented
CLI flags or finalized file slugs. `ai-sdlc-factory-agent` is the agreed specialist
name. **Java developer** is a useful native selectable entrypoint using shared
skills/instructions; Developer with applicable Java guidance is also valid.
No custom profile YAML or composition layer is required.

### Target agent catalog

| Agent | When to choose it | Inputs -> outputs | Boundary |
|---|---|---|---|
| Business analyst | Clarify requirements and acceptance criteria | Story/version, requirements -> criteria, traceability, questions | Does not invent business approval or move tracker state |
| Solution architect | Compare designs and record architecture decisions | Requirements, constraints, existing ADRs -> options, proposed ADR, risks | Proposed decision is not accountable approval |
| Developer | Implement a scoped work item using applicable skills/instructions | Approved requirements, contracts, project gates -> code, tests, evidence | No self-approval or unrelated changes |
| Java developer | Implement an approved Java task or migration slice | Approved plan/ADR, contracts, source/target scope -> scoped code, tests, Gradle evidence | No self-approval; respect source immutability and project gates |
| Reviewer/technical lead | Independently review a scoped change | Exact revision/diff, acceptance criteria, evidence -> findings and verdict | No unrelated edits, self-review approval, or deployment authority |
| QA/test | Plan or assess tests and behavioral parity | Contracts, inventory, scenarios -> test strategy, tests, gap/parity report | Unverified behavior is not a passing result |
| DevOps/delivery | Design pipelines and operational delivery | Project gates, environment constraints -> pipeline proposal, delivery evidence | No implicit credential, merge, or deployment authority |
| Migration analyst | Discover features, mappings, and parity risks | Source boundary, inventory, target constraints -> mapping/inventory, questions | Preserve the configured source read-only policy |
| ai-sdlc-factory-agent (present) | Set up/configure/extend factory infrastructure or diagnose sanitized evidence | Runtime choice, configs, Actions/Jenkins/Jira/Confluence requirements -> configuration changes and validation plan | Local Copilot only; no headless use, local dmtools, or implicit live dispatch |

### Select the agent in Desktop or CLI

**Desktop:** open the consumer project, open the agent picker, and select an
installed target agent. Use Customize to inspect its definition and
available customizations. Then send your normal task prompt. If a target agent
is missing, complete approved installation; skill examples do not substitute
for an absent agent.

For CLI, start in your project's root using PowerShell:

```powershell
Set-Location 'C:\path\to\consumer-project'
copilot
```

**CLI:** enter `/agent`, choose the installed agent from the selection
interface, then send your normal task prompt. Do not assume `/agent <name>` or
a headless `--agent` flag is supported by your pinned client.

```text
/agent
```

Client capabilities depend on the approved version. CLI commands here are not
assumptions about every Desktop surface. Selecting a different role changes
expertise, not your permissions or approval responsibilities.

### Concrete agent tasks: no skill name required

**BA using Java developer expertise:** select **Java developer** (or Developer
with the installed applicable Java skills/instructions).

```text
Implement the approved .NET-to-Java slice in the supplied task plan.
Read the feature inventory, requirements, approved ADR and parity strategy.
Use the recorded source/target boundaries; keep the source read-only.
Change only this slice, validate with the committed Gradle Wrapper and the
project's gate tasks, and save code/test evidence and unresolved questions.
Do not approve, merge, deploy, or change tracker status.
```

**Java developer using BA expertise:** select **Business analyst**.

```text
Clarify the acceptance criteria for this story using the current requirements.
Save criteria, traceability and unresolved business questions in the agreed
artifact location. Identify the input versions. Do not invent approval or code
changes, and do not move the tracker item.
```

**Java developer using SA expertise:** select **Solution architect**.

```text
Compare design options for this work item against project constraints and ADRs.
Save a proposed ADR with tradeoffs, compatibility risks and questions requiring
the accountable decision-maker. Do not mark the design approved.
```

**Scoped independent review:** select **Reviewer/technical lead** in a separate
review context, using the approved independent-review process.

```text
Review only the supplied exact revision/diff against its acceptance criteria
and project gates. Use the implementation and validation artifacts as evidence.
Save actionable findings and a verdict in the agreed review output location.
Do not edit production code, approve your own implementation, merge, or deploy.
```

**Factory design or diagnosis:** select **ai-sdlc-factory-agent**.

```text
Assess this sanitized Jenkins run using its release manifest, configuration,
permitted prompt-size/usage evidence, stage result and output contracts.
Identify native-loading or observation gaps and save a proposed change and
validation plan. Do not run dmtools locally, dispatch Jenkins, publish SCM
changes, or transition tracker items.
```

### Skills underneath the selected agent

Native Copilot discovers installed skills from their metadata and can select
relevant procedures based on your task. Only selected skill instructions and
needed supporting files should load; selecting an agent must not eagerly load
every skill it can use. Required factory stages need a verified named invocation;
ordinary local tasks do not require users to name a skill.

For optional explicit selection or a required-stage instruction, use an actual
installed name with the documented prompt pattern:

```text
Use the /<skill-name> skill to perform this task using the supplied inputs.
```

CLI discovery/inspection commands are:

```text
/skills list
/skills get <name>
/skills reload
```

Replace `<name>` with an installed name; it is not literal syntax to paste.
Skill listing/inspection confirms discovery, not invocation or successful
task completion. After installation or an update,
reload skills or restart the client and check names again.

For Java validation, use `.\gradlew.bat build` on Windows and `./gradlew build`
on Linux/Jenkins, plus the project's exact additional Gradle gate tasks.
Use the committed wrapper rather than assuming a globally installed Gradle.
Do not introduce Maven or substitute a Maven gate command.

Do not paste a skill's entire `SKILL.md`
into the prompt or manually preload all references. No IDE-only `.prompt.md`
workflow is required.

`java-best-practices` and its supporting dependency are now under `.github`.
When installing it elsewhere,
include `.github\instructions\java\best_practices.md` so its relative link
resolves. Preserve project-owned native instructions and resolve target/gate
conflicts. Plain supporting guides are not automatically scoped instructions.

If a legacy headless runner points to the removed root paths, ask its maintainer
to update integration; do not reintroduce eager skill-body injection to fix it.
External runner configs were not changed by moving this library content.

### Use the first factory specialist locally

Open this repository in Copilot and select **`ai-sdlc-factory-agent`** in the
Desktop picker or CLI `/agent` selection. Restart/reload after adding files if
needed. In another project, place the agent file and its complete 13-skill bundle
into that project's native `.github` locations,
preserving manual files and relative references; no installer is delivered yet.
Do not copy this local-only agent into headless catalogs.

Use an ordinary request to set up, configure or extend the factory:

```text
Configure a headless factory design for our repository using dmtools-dart,
GitHub Actions integration, Jenkins delivery gates, Jira and Confluence.
Read the project constraints and save the requested configuration plus a
worker-side validation plan. Do not run dmtools locally or dispatch live jobs.
```

The agent uses `dmtools-dart` for Dart-specific setup knowledge by default.
Request Java explicitly when needed: "Assess switching this factory to Java
DMTools and prepare compatibility, configuration and rollback changes."
That selects relevant `dmtools-java` knowledge without silently changing runtime.
Only necessary instructions/references should load. The 11 focused factory skills
are now included alongside Dart/Java setup knowledge; see the
[README skill catalog](../README.md). No need to copy personal Claude paths.

For example, ask the agent to author a runner, diagnose a stalled stage, map Jira/
Confluence artifacts, assess security controls, or tune native context loading.
It can select `dmtools-agent-authoring`, `factory-ops-troubleshooting`,
`sdlc-tracker-integrations`, `ai-sdlc-security-governance` or
`ai-context-engineering` without requiring a skill name in your prompt.
Pipeline/scaffolding/orchestration skills and token burn/spend skills are also
available. Listing or selecting a skill still does not prove successful invocation.

The spend skill's optional offline Python script reads only supplied sanitized
JSON and writes only explicitly selected artifacts. It does not run dmtools,
fetch data, publish reports or stop jobs. Python is not required to select this
agent or use its other knowledge. Real usage/pricing must be verified separately.

The specialist is expertise, not a new runtime orchestrator. Its personal Claude
reference is being adapted into the shared native catalog; team members should
not copy a colleague's `.claude` directory or depend on personal filesystem paths.
Actions and Jenkins are supported integration targets with one owner per stage;
fa and local-runtime recommendations from the personal reference are not required.
The personal setup skill was corrected to Dart; the shared Java alternative uses
DM.AI Java documentation rather than treating that Dart file as Java instructions.

### Switching agents: hand off artifacts, not assumed memory

Before switching, save the current agent's outputs, input versions, code revision,
decisions/approvals, evidence and open questions. Select the next installed agent
and explicitly provide those artifact locations and its new task. Do not assume
another agent or chat inherits the earlier context.

For example, Business analyst saves acceptance criteria; Solution architect
reads them and saves a proposed ADR; after accountable approval, Developer reads
both and implements the slice using applicable stack guidance; Reviewer/technical lead receives the exact diff
and validation evidence in an independent review context. Switching your own
agent does not make self-review independent or grant approval authority.

## 5. Safe work and handoffs

Provide scope, relevant input paths/versions, expected outputs, and project gate
commands. Keep unrelated work untouched. Follow normal source review and branch
policy, and run the validation appropriate to the change.

A handoff should identify the work item/run ID, shared-payload identity/selected agent, exact code
revision, input artifact versions, outputs, decisions/approvals, validation
evidence, and unresolved questions. The next role reads those artifacts instead
of relying on access to your chat. Store product requirements, architecture,
ADRs, and approved deviations in the project, not this shared library.

For migrations, use intake, discovery, feature inventory, requirements as needed,
architecture, parity strategy, task plan, vertical slices, gates, and handover.
Approval boundaries are project-defined and explicit. Source immutability is
chosen at intake and enforced through permissions/write scopes and revision or
checksum evidence. If selected, do not relax it to make implementation easier.

Check .NET-to-Java numeric/date/null/serialization/API/transaction/data behavior,
or React-to-Angular routes/state/forms/accessibility/UI behavior, as applicable.
Record approved deviations. Java builds use Gradle; do not import Maven or
coverage, cloud, or CRAP defaults from reference examples. Exact Gradle gate
tasks and thresholds remain project-owned.

## 6. Headless Jenkins requests and blocked runs

### Separate factory configuration: Jenkins only

Factory maintainers may keep the following configuration in the same source
repository, but it is **not part of local Copilot onboarding**:

```text
factory-enabled-repository\
  .dmtools\                    project-specific headless runners/config/gates
  <jenkins-pipeline-location>\  approved trusted factory pipeline
  <headless-runtime-lock>\      dmtools, packs, CLI/provider/model versions
```

Names in angle brackets are proposed locations, not delivered files. This
headless runtime lock is separate from the shared agent/skill payload manifest.
Jenkins consumes both identities and materializes the approved native payload
in its actual Copilot working directory. Local users neither install this
runtime nor execute its configurations; tracked factory files are maintained
for Jenkins and do not create a local dependency.

Use only the project's approved Jenkins request mechanism once implemented.
No job name, dispatch command, or parameterized factory API is delivered here.
The expected request includes repository and exact revision, work-item/run ID,
stage/selected agent, shared-payload identity and Jenkins-only runtime lock,
input artifact versions, output contracts, and
approved boundaries. A project may use Jira or another tracker; follow its
configured lifecycle rather than assuming GitHub Issues.

The factory must isolate checkout/credentials, materialize the pinned native
payload, run dmtools, validate contracts and project gates, publish authorized
results, and archive sanitized evidence. Normal Jenkins CI reports status/check
URLs for the exact PR HEAD to GitHub. A stale head/base invalidates merge evidence;
agent success never substitutes for protected review or deployment approval.

If a run reports `blocked` or `needs-input`:

1. Read the stage, material question, artifact/version, and resume key.
2. Obtain the accountable decision and record it in the named project artifact.
3. Resume through the approved mechanism with matching revisions/key. If the
   artifacts or code changed, request revalidation instead of reusing stale approval.
4. Inspect archived contracts, gate results, release identity, and status links
   before accepting the handoff.

Missing skills, dependencies, permissions, or unsupported provider invocation
must fail/block explicitly. Do not unblock by stuffing skill bodies into prompts
or granting blanket shell/write permissions to a reviewer.

### Factory diagnostics and reproduction stay on Jenkins

Do not run dmtools locally to reproduce a factory failure. Read sanitized run
artifacts with Copilot or the local factory specialist and submit a diagnostic
request to the Jenkins owner. Reproduction uses an isolated Jenkins worker,
approved test inputs, the same pinned provider/payload, and restricted/test
credentials with nonpublishing behavior explicitly configured and verified.

dmtools configurations can publish PRs/comments, move tracker items, or invoke
integrations; a diagnostic run is not inherently read-only. The Jenkins owner
checks effective runner and inherited settings before execution. Do not assume
a universal safe dry-run flag or reuse production credentials. Missing native
skill evidence or unavailable usage telemetry must be reported, not guessed.

## 7. MCP and credentials

Connect only approved MCP servers needed for the task, using the client or
project's documented authentication settings. Check the server's actual tools
and required permissions; a Jenkins integration being present does not prove
the factory dispatch/state adapter is ready.

Local access uses your authorized identity. Jenkins uses isolated scoped service
credentials managed by the organization. Never copy tokens into shared files,
prompts, screenshots, logs, or artifacts. Role switching changes expertise, not
access. Missing required credentials/access is a blocker, not a reason to bypass
security policy. Optional integrations need not be enabled for unrelated work.

## 8. Updates and troubleshooting

Update only to an approved immutable release. Review the proposed manifest diff
and instruction conflicts, apply through the approved ownership-safe procedure,
reload/restart, and verify agent names and shared-payload revision/checksums. Keep customizations in
project-owned files rather than editing generated bundles. Rollback follows the
same manifest/conflict checks; do not reset or delete unrelated work.

| Symptom | Check/action |
|---|---|
| Agent/skill absent | Actual project cwd, native `.github` placement, unique names/metadata, approved client version; reload/restart |
| Only `.knab-agents` exists | Source checkout is not discovery; obtain the approved materialization procedure |
| Huge startup context | For local Copilot, check native payload/baseline; for factory runs, ask Jenkins owners to inspect effective inherited prompts and the planned dmtools-dart fix |
| Required skill cannot invoke | Check local native discovery or ask owners to check the Jenkins provider/permissions; block, do not inline the body |
| Reference/template missing | Verify bundle-relative dependencies and manifest; repair via approved release |
| Windows works, Jenkins fails | Check actual launch cwd, path handling, installed payload/checksums, versions, permissions |
| Reviewer denied skill access | Escalate capability/allowlist conflict while retaining shell/write restrictions |
| Maven command in an agent/prompt | Java uses Gradle; correct the stale instruction to the project-approved Gradle Wrapper/tasks before running |
| Manual file/update conflict | Stop installation; preserve edits and ask the owner to resolve ownership/content |
| Local Copilot/Jenkins behavior differs | Compare native payload/client/model/inputs; ask Jenkins owners to inspect headless packs/provider flags, without running dmtools locally |
| CI status is stale | Revalidate exact current PR HEAD/base; never merge on old evidence |
| Factory needs a decision | Record approved artifact/version and resume key; do not guess or replay stale approval |
| Factory evidence is insufficient | Request supported invocation/file-read/usage evidence or a controlled Jenkins reproduction; model self-report is not proof |

Release verification must use the real dmtools/provider route with observable
discovery/invocation/lazy-read evidence, missing-skill and unrelated-skill cases,
restricted reviewer tests, and Windows/Linux shared worker-payload parity.
The factory specialist remains excluded from headless selection. A model saying
"I used the skill" or a standalone CLI smoke test alone is not enough.

## 9. References

- [CLI skill discovery and invocation](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)
- [CLI custom instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions)
- [Custom agent configuration](https://docs.github.com/en/copilot/reference/custom-agents-configuration)
- [Desktop customization](https://docs.github.com/en/copilot/how-tos/github-copilot-app/customize-github-copilot-app)
- [Programmatic CLI execution](https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/run-cli-programmatically)

These links informed the coordinating investigation on 2026-12-11. Match usage
to the approved client release; this guide does not certify untested wrapper
flags, a future installer, or a released Jenkins integration.
