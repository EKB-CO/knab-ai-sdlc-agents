# Workflow

One workflow for every kind. `conv-lead` runs one stage per invocation, reads and writes `.conversion/<slice>/run.json`,
and stops at gates. The stage contract is machine-readable in
[stages.json](../../.github/skills/conv-workflow/references/stages.json); `conv-state.mjs next` tells you the next step.

## Stages

```mermaid
flowchart TD
  Intake["intake: kind, slice, profile"] --> Pre["prerequisites"]
  Pre --> Disc["discovery: inventory, handoff"]
  Disc --> Oracle["oracle: baseline and capture"]
  Oracle --> G1{"Gate 1: oracle"}
  G1 -->|changes requested| Oracle
  G1 -->|approved| Decide["decide: dependencies"]
  Decide -->|escalations| G2{"Gate 2: decisions"}
  G2 -->|changes requested| Decide
  G2 -->|approved| Plan["plan: units and criteria"]
  Decide -->|none| Plan
  Plan --> Scaffold["scaffold: target project"]
  Scaffold --> Convert["convert: unit loop"]
  Convert --> Verify["verify: replay oracle, triage"]
  Verify --> Quality["quality: checks and tests"]
  Quality --> Review["review: independent"]
  Review --> Final["final-verify: no repair"]
  Final --> Report["report: metrics only"]
  Report --> G3{"Gate 3: final"}
  G3 -->|changes requested| Convert
  G3 -->|approved| Done["slice done"]
```

| Stage | Owner agent | Skill | Writes |
|---|---|---|---|
| intake | `conv-lead` | `conv-intake-router` | `run.json`, `intake.md` |
| prerequisites | `conv-discovery` | `conv-prerequisites` | `prerequisites.md` |
| discovery | `conv-discovery` | `conv-workflow` (discovery) + kind skill | `inventory.*`, `handoff.json` |
| oracle | `conv-oracle-author` | `conv-quality-oracle` + kind skill | `oracle/`, `gates/oracle.md` |
| decide | `conv-decision-analyst` | `conv-decisions` | `decisions.md`, maybe `gates/decisions.md` |
| plan | `conv-planner` | `conv-planning` | `plan.json`, `test-plans/`, `units.json` |
| scaffold | `conv-lead` | `conv-target-angular` or `conv-target-spring-gradle` (Libra archetype, template fallback) | target project |
| convert | converter agents | `conv-convert-loop` | target sources, `units.json` |
| verify | `conv-lead` | `conv-verify-triage` | `verify/` |
| quality | `conv-test-author` | `conv-quality-tests` | `quality/`, tests |
| review | `conv-reviewer` | `conv-review-report` | `review/` |
| final-verify | `conv-lead` | `conv-verify-triage` | `final/` |
| report | `conv-reporter` | `conv-review-report` | `metrics.json`, `report.md`, `gates/final.md` |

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
    D1{"contract source"} -->|started here| D2["probe like node"]
    D1 -->|HAR or live| D3["external-recording"]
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
    U1["upstream slice approved?"] --> U2["manifest from inventory"] --> U3["OpenAPI endpoint set"] --> U4["oracle gate"]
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

## Gates in one place

| Gate | File | Written by | Decided by | `changes-requested` returns to |
|---|---|---|---|---|
| oracle | `gates/oracle.md` | `conv-oracle-author` | a person | oracle |
| decisions | `gates/decisions.md` (only if something escalated) | `conv-decision-analyst` | a person | decide |
| final | `gates/final.md` | `conv-reporter` | a person | convert |

## Limits per stage (profile defaults)

Convert fix rounds 5; verify contract rounds 3, compile rounds 2, behaviour routing rounds 2; test authoring rounds 3
with 4 units per round; code quality repair rounds 3; review redo rounds 3; repair attempts per approach 2. Coverage
minimum 0.90, reject below 0.85, lines and branches judged separately. Visual bands 1%, 5%, 10% differing pixels.
All in [conversion.profile.yaml](../../.github/skills/conv-workflow/templates/conversion.profile.yaml).
