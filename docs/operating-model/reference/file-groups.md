# Reference: which file is for whom

Detail for the table in [Repositories and files](../02-repositories-and-files.md#which-file-is-for-whom).

```mermaid
flowchart TD
  subgraph APP["App level: apps/app/_app/ (one per application)"]
    SM["scope-map.json, slices.json<br/>(what is in scope, how it is cut into tickets)"]
    MM["migration-map.json<br/>(unit to target, status)"]
    AS["STATUS.md<br/>(all tickets of the app)"]
  end

  subgraph PROG["Programme ticket, e.g. SCRUM-1: migration/ stage folders"]
    S0["00 intake, 01 discovery, 02 inventory,<br/>03 requirements"] --> S4["04 architecture, ADRs, 05 test strategy"]
    S4 --> S6["06 plan: plan.md + tasks/T-nnn.md"]
    S6 --> S7["07 implementation reports, 08 format,<br/>09 quality"]
    S7 --> S10["10 handover: parity report, runbook"]
  end

  subgraph SLICE["Slice ticket, e.g. SCRUM-3: apps/app/SCRUM-3/"]
    LN["lanes/java.md, lanes/qa.md<br/>(stage, owner, PR links)"]
    HO["handoffs/ (java-to-qa-001.md)"]
    LG["log/run-nnn.jsonl"]
    PRS["prs/ (copy of PR body)"]
    ST["status.md<br/>(this ticket only)"]
  end

  SM -- "context pack for the slice" --> DEV
  S6 -- "plan.md and the task file are the input" --> DEV["Java or Angular coding agent<br/>(works in the code repo)"]
  DEV -- "code, PR" --> CODE["backend / frontend repo"]
  DEV -- "team-sync finish" --> LN
  DEV -- "team-sync finish" --> HO
  DEV -- "every team-sync call" --> LG
  CODE -- "PR body migration block" --> BOT["CI bot"]
  PRS -. "kept only as a copy for people and tests" .- CODE
  BOT --> MM
  BOT --> S7
  LN -- "front matter" --> GEN["CI status generator"]
  MM --> GEN
  S10 --> GEN
  GEN --> ST
  GEN --> AS
  AS -- "rolled up" --> PS["portfolio/STATUS.md"]
  HO -- "read by the next lane's person" --> QAA["QA lane (agent or person)"]
  S10 -- "parity report" --> QAA

  classDef input fill:#e8f1ff,stroke:#3b6fd4
  classDef state fill:#fff4dc,stroke:#c28a00
  classDef people fill:#eee,stroke:#888
  class SM,S0,S4,S6,S7,S10 input
  class MM,LN,ST,AS,PS,GEN,BOT state
  class HO,LG,PRS people
```

Blue is agent input, yellow is machine state, grey is for people. Reading the diagram from the top: the stage
outputs feed the plan, the plan feeds the coding agent, the coding agent leaves a PR and a few lines of state,
and CI turns that state into the status files.

**The folders that are only for people**

| Folder | What it is | Who looks at it | Does an agent need it? |
|---|---|---|---|
| `lanes/` | One file per lane with owner, stage and PR links. The YAML front matter is read by scripts and CI. The text below it is a human summary. | the lane owner, the lead | no. `team-sync` and CI read the front matter, the agent does not use it as context |
| `handoffs/` | A short note and a manifest when one lane passes work to the next (`java-to-qa-001`, `ba-to-architecture-001`). It says what is done, what to read first, and the open points. | the person who takes over the work | optional. It is a convenience for the next owner, not a required input |
| `log/` | One append-only file per run id. Each line is an event: `team-sync` start, refused or ok, finish, who and why. | the lead, when asking "who started this, and why was it refused?" | no. It is an audit trail |
| `prs/` | A copy of the PR body (the `migration` block) kept in the ticket folder. The real PR is in the code repo. | people and the bot test | no. In the first run it exists only so the bot could be tested without GitHub |

If you are unsure whether a file matters to an agent, look at the colour in the diagram: only blue files are inputs.
Everything yellow is regenerated or rewritten by scripts, so do not edit it. Everything grey can be deleted
without changing what the next agent builds, although you would lose the audit trail.

> **Note on the test run.** `apps/workflow-engine/` is a simulated code-to-code run (see [First test run gaps](test-run-gaps.md)). The
> `migration/` stage folders belong to the `net-to-java-migration` skill and sit under the programme ticket
> (SCRUM-1). For Appian the same roles are played by `_app/discovery/`, `_app/inventory/`, `reconciliation/` and
> the ticket's `ba/`, `architecture/`, `qa/` folders ("Repositories and files"). The three groups and the colour rule are the same.
