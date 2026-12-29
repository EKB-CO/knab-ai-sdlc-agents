# Merged pipeline: Appian to Java + Angular

Two pipelines were combined. The Appian pipeline (behaviour-first, evidence from Appian,
per-object RED/GREEN/BUILD/SWAP cycle, Style Library, SSOT) supplies the *what happens to
each Appian object*. The library's migration pipeline (stages 00-10, roles, human approval
gates, coverage/CRAP/format gates, parity report and handover) supplies the *governance
and SDLC frame*. Stage ids 00-10 are stable; Appian steps nest inside them.

## Stage map

| Stage | Role (agent) | Appian pipeline step(s) | Procedure(s) | Appian contact | Gate |
|---|---|---|---|---|---|
| 00 Intake | technical-lead | new: access, MCP, target stack | - | none | human approval |
| 01 Discovery | technical-lead -> `appian-discovery` | 0 Discover | discovery | Dev MCP | - |
| 02 Inventory | business-analyst | features/user stories F-### from sites, record views, actions | - (template 02) | none | - |
| 03 Requirements | business-analyst | optional | - | none | - |
| 04 Architecture | solutions-architect | 2b Architect, reframed as mapping Appian onto the approved target architecture (+ testability requirements) | architecture | none | human approval |
| 05 Test strategy | qa-engineer | 2a Test strategy | test-generation (strategy mode) | none | - |
| 06 Plan | technical-lead (+ `appian-migration-reviewer` validation) | 1 Plan, 2 Validate plan | plan, plan-validation | none | human approval |
| 07 Implementation (loop) | task owner | 3 Baseline, 4 Analyse (incl. library-coverage check), 4b Contract, 5 RED, 6 GREEN + tiered visual, 6a Close gaps, 6b Java, 7 Integrate, 8 per-object Review | analyse, interface-capture (capture Tier B only / verify), test-generation, angular-generation, java-generation (the `java-appian-generation` skill), review | analyse + capture tasks only | - |
| 08 Format | software-developer | new | - | none | - |
| 09 Quality | qa-engineer | new gates | - | none | - |
| 10 Handover | technical-lead | 9 Document (SSOT), final review | documentation, review | none | - |

### Where the two pipelines disagreed, and the resolution
| Topic | Appian pipeline | Library pipeline | Merged rule |
|---|---|---|---|
| Test strategy vs architecture order | strategy (2a) before architecture (2b) | architecture (04) before strategy (05) | Library order. The architect works from standing testability requirements ([gates](gates.md)) and the config thresholds; stage 05 can send an architecture change request back to 04. |
| Plan vs architecture order | plan (1) before architecture | plan (06) after architecture and test strategy | Library order: the plan uses ADRs and the strategy; the architect works from discovery and the feature inventory. |
| Human approval | none; only `OPEN` design decisions surfaced | stages 00, 04, 06 | Gates added; `OPEN` decisions also block bulk generation. |
| Quality gates | coverage/CRAP only declared in the strategy | enforced stage 09, never bypassed | Enforced for Java and Angular; thresholds from config. |
| Build tool | Maven | Gradle only | Gradle Wrapper only. |
| Behaviour fidelity | lift-and-shift, `bugs-to-fix.md` | behaviour preservation, deviations | Both: quirks reproduced and listed; any approved difference is a `DEV-###` deviation. |
| Over-engineering | architecture proposals applied as defaults | pattern needs problem/alternative/ADR | Proposals must be justified in ADRs against the inventory. |
| Roles | 12 specialist agents | 6 roles | Roles own stages; specialists remain only where tool access differs (Appian contact, read-only review). |
| Work breakdown | per-object pipeline arrays | task files with owner, DoD, parallel flag | `migration-plan.json` stays; task files `T-###` are rendered from it. |

## The per-object cycle (stage 07)

| Phase | What happens |
|---|---|
| RED | Tests are written against the TypeScript contract and the analysis before any implementation exists, and confirmed failing for the right reason. |
| GREEN | Angular component + mock service built until the unit tests pass; visual verification against the Appian capture. |
| BUILD | Java backend built to satisfy the same contract (after Angular is GREEN for that object; it may overlap with Angular work on the *next* object). |
| SWAP | Mock replaced by the real HTTP service; full suite and E2E run against the live stack. |

If everything passes after SWAP, the new object behaves like the Appian object (within the
recorded quirks and approved deviations). A migration unit is complete only when its tests
pass, its per-object review has no open CRITICAL/HIGH finding and its task definition of done is met.

## Tooling legend

| Label | Meaning |
|---|---|
| **Dev MCP** | Appian Dev MCP: design-time, read-only access to objects, SAIL/rule definitions, record metadata, process configuration, security and existing rule/interface tests. Primary discovery and analysis connection. |
| **Appian MCP (runtime)** | Optional runtime reference checks (eligible record data, explicitly exposed rules, execution status). Not a design-object inventory; not part of the production request path; not a data-migration mechanism. |
| **Browser / SAIL CLI** | Separate UI tooling: browser capture of HTML/CSS/screenshots, Angular visual verify, approved behaviour checks. |
| **Local only** | Saved artifacts, code generation and target-stack tests; no Appian connection. |

Neither MCP server compiles Appian to Java or Angular: the coding agents do that from saved
evidence. Availability depends on Appian version, tier, permissions and Dev MCP version;
verify rather than assume. A CSS Profile definition may not be exposed by the Dev MCP; use the
manual export in `<workspace>/appian/source/css-profile.txt` when present ([styling](styling.md)).

**Read-only boundary:** see [guardrails](guardrails.md). Only `appian-discovery`,
`appian-analyser` and `appian-interface-capture` touch Appian; everything downstream reads
their saved artifacts.

## Interfaces: which source decides what
| Question | Source of truth |
|---|---|
| Structure (component tree, nesting, columns) and behaviour (bindings, filters, sort/paging, validation, actions, `showWhen`, security) | SAIL via `analysis/<Name>.json` (`layoutTree`) |
| Which Style Library component to use | A deterministic name match, SAIL -> `library-manifest.json`, computed once by `appian-analyser` into `assessment/library-coverage.json` - no browser/DOM scan |
| Look (colours, radii, text-transform - brand deviations only) | `theme-vars.json`, captured only for Tier-B pages; everything else is the library's own default-theme values, already verified against Appian |
| What is visible when SAIL and a Tier-B capture disagree | The capture (Tier-A pages have no capture to disagree with) |

Interfaces compose the Appian Style Library (never Material or hand-written substitutes);
brand values override the library's own CSS tokens. A SAIL component with no library entry is a
**library gap**: placeholder + TODO, closed by `appian-component-creator` in the Style Library
repository (interactive only), otherwise reported for a decision. Visual verification runs at
one of two tiers set by the plan (structural-only "A" for most pages, or "A" plus a region
screenshot diff against a captured reference for complex/risky "B" pages) - see
`interface-capture.md` "Verify tiers".

## Security
Built into existing steps with OWASP Top 10 as baseline: the analyser records each object's
actual security (`security.roleMap`, PII field names); Java generation turns it into
`@PreAuthorize`, Bean Validation and parameterised queries; Angular generation into guards and
no unsanitised HTML; the reviewer runs a security checklist (a CRITICAL finding blocks `done`
like a failing test); the SSOT consolidates one Appian-group to role map. No agent writes a
real secret into artifacts or chat; sensitive values are redacted and flagged as TODO for the
team's secret store.

## Risks
| Risk | Stage | Mitigation |
|---|---|---|
| Architecture not testable / tests retrofitted | 04-05 | standing testability requirements; stage 05 change requests |
| Design decisions unresolved before coding | 01-04 | architect resolves `OPEN` items or labels a default; human gate at 04 |
| Frontend/backend contract drift | 07 | abstract service class from the contract phase is the single source; both sides implement it |
| Appian object changes after analysis | 07 | re-run `appian-analyser`; diff against the previous analysis |
| Auth expiry during site capture | 07 (Tier-B pages only) | detect login redirect, pause and re-authenticate (storage state outside git) |
| Tests written against wrong behaviour | 07 | tests derive from analysis JSON, saved baseline and actual Appian tests |
| Mock too simple | 07 | mock covers empty, error, paginated, filtered states |
| Interfaces drift from Appian look | 07 | Style Library only; library-coverage check (from SAIL, at analyse time) finds gaps before generation; brand values go to library tokens; Tier-B pages get a region screenshot diff |
| Metrics gamed or gates weakened | 07-09 | guardrails; reviewer treats weakening as CRITICAL |
| Secrets in committed browser/MCP state | all | gitignore + guardrails; storage state and `.env` are never committed |

## Migrating part by part and scaling
`appian-discovery` tags a size tier and groups objects into components. Small (< 15 objects):
discover, plan, validate and document once. Medium (15-75): document after every wave; re-plan
and re-validate if a wave changes facts. Large (75+): independent objects form parallel groups
ordered by complexity, waves group into increments per component, delivered part by part
(strangler-style) where a component has no unmigrated dependency; expect repeated design-decision
rounds. Execution is sequential by default (`pipeline.execution.mode`); parallelism is used only
when the approved plan marks tasks parallel-safe and the config allows it. In every tier: no bulk
generation while the plan is REJECTED or `OPEN` architectural decisions exist, and the migration
is not done while `ssot/gap-annotations.json` holds an open CRITICAL/HIGH item.
