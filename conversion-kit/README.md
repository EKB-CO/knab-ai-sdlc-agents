# knab-ai-conversion-kit

The AI Factory conversion workflow, distilled into GitHub Copilot instructions, skills and agents. A team
converts an application, whole or in slices, on a laptop, or in a container with Copilot CLI, with no custom
pipeline, database, dashboard or orchestrator. The workflow is the same one the AI Factory runs: capture the
behaviour of the original first, decide dependencies, plan units, convert unit by unit, verify against the
captured behaviour, test, review independently, report. It runs without
asking for approval; missing evidence or a missing setting stops it.

It lives in the `knab-ai-sdlc-agents` library, in `.github/` and, for the Spring side owned by the Java team, in `java/`. It is two
skills, `convert` and `java-spring-conversion`, and ten agents and two instructions prefixed `conv-`. This folder holds the guides, the container and the verifier.

## Conversions

| Kind (`run.json`) | From | To | Oracle that decides correctness |
|---|---|---|---|
| `react-angular` | React app | Angular (standalone, signals, Tailwind) | Playwright suite, screenshots, network contract |
| `node-spring` | Node API (Express, Fastify, NestJS) | Spring Boot 4 on Java 21, Gradle | Recorded HTTP contract on a scratch Postgres |
| `dotnet-spring` | ASP.NET Core service | Spring Boot 4 on Java 21, Gradle | HTTP contract from recordings, else derived from the C# code; mobile facade identical |
| `appian-spring` | Appian logic (rules, process models, web APIs, data) | Spring Boot 4 on Java 21, Gradle | Recorded web API calls plus rule test cases |
| `appian-angular` | Appian UI (SAIL interfaces, sites, task forms) | Angular | Suite from the inventory, calls limited to the Java OpenAPI |

Usage per kind: [conversions/](conversions/README.md). Target stack is Knab only: Java 21, Spring Boot 4, the
committed Gradle Wrapper (never Maven), PostgreSQL, Angular. Choices live in `conversion.profile.yaml`.

## How it works

- **Scope.** The request sets it. "Convert this app" converts all of it: a small backend (up to 60 endpoints and 8,000
  source lines, set in the profile) in one run, a bigger one as a queue of slices that share one target project. Naming a
  part (a route group, a controller group, a set of Appian objects) converts that part.
- **Logic ledger.** For backends a script lists every endpoint, function, error message, table and job in the source; the
  agent adds the business rules. A stage cannot close while one of them has no recording, no unit, no Java target or no
  proof. The report says "x of y" and lists every exclusion with its reason.
- **Idiomatic Spring.** Business behaviour is exact, HTTP details are Spring's own.
  [code-style.md](../java/skills/java-spring-conversion/targets/spring/code-style.md) defines the code; a script and ArchUnit reject raw
  requests in controllers, untyped bodies, unused DTOs and similar.
- **State on disk.** `.conversion/<slice>/` in your repository holds `run.json`, the inventory, the oracle,
  decisions, plan, unit status, report and gate files. A new Copilot session resumes from it.
- **Stages.** intake, prerequisites, discovery, oracle, decide, plan, scaffold, convert, verify, quality, review,
  final-verify, report. See [docs/WORKFLOW.md](docs/WORKFLOW.md).
- **Checkpoints.** The agent writes `gates/<name>.md` (oracle, decisions with risks, final) and continues. A person may
  set `changes-requested` to send the run back. `conv-state.mjs` refuses to go on when a stage has no evidence.
- **Set expensive choices first.** Process engine, MongoDB target and group mapping are in the `architecture` block of
  `conversion.profile.yaml`. A slice that needs one and finds it empty is `blocked`.
- **Read-only source.** The original is evidence. Converted code goes to a separate target folder on a
  `conv/<slice>` branch. Converters never edit oracle tests.
- **No invented numbers.** A report only states numbers found in `metrics.json`.

## Start

Install the kit ([docs/TEAM_GUIDE.md](docs/TEAM_GUIDE.md)), open the application repository, start `copilot`, pick
the agent with `/agent`, and give an ordinary task:

```text
Use conv-lead to start a conversion slice: convert the cart and checkout pages of apps/storefront
(React) to Angular. Run continuously until done or blocked. Do not commit or push.
```

Continue with `Use conv-lead to continue slice storefront-cart`. It reads `.conversion/storefront-cart/run.json`,
and continues until the slice is done or blocked.

## What is inside

```text
.github/agents/conv-*        conv-lead and eight role agents; conv-backend-converter is in java/agents/
.github/skills/convert/      SKILL.md, stages/ (13), sources/ (appian-ui, react),
                             targets/angular/, references/, scripts/, templates/
java/skills/java-spring-conversion/
                             SKILL.md, targets/spring/, sources/ (node, dotnet, appian-logic: inventory, oracle,
                             mapping rules, library choices), scripts/ (scaffold, plan and structure checks)
.github/instructions/conv-*  state rules and a read-only rule for source files
conversion-kit/conversions/  one usage guide per kind
conversion-kit/templates/    snippet for the consumer's .github/copilot-instructions.md; optional source protection hook
conversion-kit/scripts/      verify-conv-kit, conv-container.sh and .ps1
conversion-kit/docker/       image with JDK 21, Node, Chromium and Copilot CLI, plus scratch services
conversion-kit/docs/         WORKFLOW, FACTORY-MAPPING, TEAM_GUIDE, PILOT
```

## Status

All content is written against the AI Factory documentation and code. It has not been run in a live Copilot
client. [docs/TEAM_GUIDE.md](docs/TEAM_GUIDE.md) lists what is verified and what must be checked in your client
(discovery paths, delegation to role agents, non-interactive flags). [docs/PILOT.md](docs/PILOT.md) describes the
first slices to try. What the factory does that this kit deliberately does not: [docs/FACTORY-MAPPING.md](docs/FACTORY-MAPPING.md).
