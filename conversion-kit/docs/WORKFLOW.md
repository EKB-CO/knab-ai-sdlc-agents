# Workflow

One workflow for every kind. By default, `conv-lead` runs continuously, reads and writes
`.conversion/<slice>/run.json`, and continues through non-blocking evidence checkpoints. It stops only for true
blockers: unsupported/ambiguous scope with no safe default, missing credentials with no safe fallback, unsafe target
state, destructive or external side effects, failed validation, rework requests, or unrepaired checks after bounded
repair. The stage contract is machine-readable in
[stages.json](../../.github/skills/convert/references/stages.json); `conv-state.mjs next` tells you the next
step and `conv-state.mjs sequence` previews the remaining stages.

## Whole application or part

```mermaid
flowchart TD
  Request["request"] --> Named{"names a part?"}
  Named -->|yes| Part["one run, mode part"]
  Named -->|"no, whole app"| Size{"within the profile limits?"}
  Size -->|yes| App["one run, mode app, resource by resource"]
  Size -->|no| Queue["queue: app.json, one run per slice, shared target"]
  Queue --> Again["replay every slice on the finished target"]
  Again --> Total["report for the whole application"]
```

Backend runs keep `ledger.json`, the list of all logic in the source and where it went. `conv-state.mjs` refuses to close
discovery, oracle, plan, convert and final-verify while it has a gap. Details:
[logic-ledger.md](../../.github/skills/convert/references/logic-ledger.md) and
[app-backlog.md](../../.github/skills/convert/references/app-backlog.md).

## Stages

```mermaid
flowchart TD
  Intake["intake: kind, slice, profile"] --> Pre["prerequisites"]
  Pre --> Disc["discovery: inventory, handoff"]
  Disc --> Oracle["oracle: baseline and capture"]
  Oracle --> O1["oracle checkpoint"]
  O1 --> Decide["decide: dependencies"]
  Decide --> D1["decisions checkpoint when needed"]
  D1 --> Plan["plan: units and criteria"]
  Decide --> Plan
  Plan --> Scaffold["scaffold: target project"]
  Scaffold --> Convert["convert: unit loop"]
  Convert --> Verify["verify: replay oracle, triage"]
  Verify --> Quality["quality: checks and tests"]
  Quality --> Review["review: independent"]
  Review --> Final["final-verify: no repair"]
  Final --> Report["report: metrics only"]
  Report --> F1["final checkpoint"]
  F1 --> Done["slice done"]
```

All paths are inside the skill `.github/skills/convert/`; Spring slices also read `java/skills/java-spring-conversion/`; each stage also reads the `overview.md` of its source.

| Stage | Owner agent | Instructions | Writes |
|---|---|---|---|
| intake | `conv-lead` | `stages/01-intake.md` | `run.json`, `intake.md` |
| prerequisites | `conv-discovery` | `stages/02-prerequisites.md` | `prerequisites.md` |
| discovery | `conv-discovery` | `stages/03-discovery.md` | `inventory.*`, `handoff.json` |
| oracle | `conv-oracle-author` | `stages/04-oracle.md` | `oracle/`, `gates/oracle.md` |
| decide | `conv-decision-analyst` | `stages/05-decide.md` | `decisions.md`, maybe `gates/decisions.md` |
| plan | `conv-planner` | `stages/06-plan.md` | `plan.json`, `test-plans/`, `units.json` |
| scaffold | `conv-lead` | `stages/07-scaffold.md` | target project |
| convert | converter agents | `stages/08-convert.md` | target sources, `units.json` |
| verify | `conv-lead` | `stages/09-verify.md` | `verify/` |
| quality | `conv-test-author` | `stages/10-quality.md` | `quality/`, tests |
| review | `conv-reviewer` | `stages/11-review.md` | `review/` |
| final-verify | `conv-lead` | `stages/12-final-verify.md` | `final/` |
| report | `conv-reporter` | `stages/13-report.md` | `metrics.json`, `report.md`, `gates/final.md` |

## What differs per kind (the oracle)

```mermaid
flowchart LR
  subgraph reactAngular [react-angular]
    R1["run original"] --> R2["assess tests"] --> R3["crawl routes"] --> R4["flows and screenshots"] --> R5["stability x3"]
  end
  subgraph nodeSpring [node-spring]
    N1["scratch Postgres from SQL"] --> N2["probe set"] --> N3["record twice"] --> N4["volatile fields"] --> N5["contract.json"]
  end
  subgraph dotnetSpring [dotnet-spring]
    D1{"HAR or live service?"} -->|no, or not covered| D2["derive from C# code, warned"]
    D1 -->|yes| D3["external-recording"]
    D2 --> D4["contract.json"]
    D3 --> D4
  end
```

```mermaid
flowchart LR
  subgraph appianSpring [appian-spring]
    A1["export objects"] --> A2["web API contract: HAR or live"]
    A1 --> A3["rule cases"]
    A2 --> A4["oracle gate"]
    A3 --> A4
  end
  subgraph appianAngular [appian-angular]
    U1["upstream slice complete?"] --> U2["manifest from inventory"] --> U3["OpenAPI endpoint set"] --> U4["oracle checkpoint"]
  end
```

## Order across slices

```mermaid
flowchart TD
  Backend["backend slice: node-spring, dotnet-spring or appian-spring"] --> Frontend["frontend slice: react-angular"]
  AppianLogic["appian-spring"] --> AppianUi["appian-angular"]
  AppianLogic --> Dotnet["dotnet-spring that called Appian web APIs"]
```

Independent slices can run in separate sessions at the same time. A frontend slice that has a backend slice behind it
points its API proxy at the converted Spring app and, at the end, runs the combined check.

## Checkpoints in one place

| Checkpoint | File | Written by | Default behavior | `changes-requested` returns to |
|---|---|---|---|---|
| oracle | `gates/oracle.md` | `conv-oracle-author` | recorded/auto-accepted, continue | oracle |
| decisions | `gates/decisions.md` (only if something has local risk) | `conv-decision-analyst` | recorded, continue | decide |
| final | `gates/final.md` | `conv-reporter` | recorded/auto-accepted, complete | convert |

## Limits per stage (profile defaults)

Convert fix rounds 5; verify contract rounds 3, compile rounds 2, behaviour routing rounds 2; test authoring rounds 3
with 4 units per round; code quality repair rounds 3; review redo rounds 3; repair attempts per approach 2. Coverage
minimum 0.90, reject below 0.85, lines and branches judged separately. Visual bands 1%, 5%, 10% differing pixels.
All in [conversion.profile.yaml](../../.github/skills/convert/templates/conversion.profile.yaml).
