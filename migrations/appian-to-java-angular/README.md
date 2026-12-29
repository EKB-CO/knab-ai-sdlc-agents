# Appian to Java + Angular

End-to-end migration of an Appian application to Spring Boot (Java 21, Gradle) plus Angular,
from intake to handover. It merges the Appian pipeline (read-only evidence, per-object
RED/GREEN/BUILD/SWAP, Appian Style Library, SSOT) with the library's migration governance
(roles, human approval gates, quality gates, parity report). See the
[merge analysis](../../docs/APPIAN-PIPELINE-MERGE.md) for what came from where and why.

Single skill: [`appian-to-java-angular-migration`](../../.github/skills/appian-to-java-angular-migration/SKILL.md).
Procedures, contracts, templates and guardrails are inside it, except the Java step: that is the Java team's skill
[`java-appian-generation`](../../java/skills/java-appian-generation/SKILL.md). The installers copy both.

## Pipeline

| Stage | Owner role / agent | Output | Gate |
|---|---|---|---|
| 00 Intake | `technical-lead` | access, target stack, decisions in `migration.config.json` | **approval** |
| 01 Discovery | `appian-discovery` | inventory, object graph, scope candidates (unreferenced/dead objects proposed for exclusion), complexity, design decisions | |
| 02 Inventory | `business-analyst` | features F-### traced to Appian objects; scope decisions (IN_SCOPE / EXCLUDED) | |
| 03 Requirements | `business-analyst` (optional) | requirements with acceptance criteria | |
| 04 Architecture | `solutions-architect` | mapping of Appian constructs onto the signed-off target architecture, gap decisions/ADRs, traceability, validation | **approval** |
| 05 Test strategy | `qa-engineer` | pyramid, gates, equivalence method per feature | |
| 06 Plan | `technical-lead` + `appian-migration-reviewer` | waves, task files T-###, independent validation | **approval** |
| 07 Implementation | owner per task: `appian-analyser`, `appian-interface-capture` (Tier B pages only, + verify), `qa-engineer`, `angular-developer`, `java-developer`, `devops-engineer` | per object: baseline, analysis (incl. library coverage), contract, RED, GREEN + tiered visual verify, Java, integrate, review | |
| 08 Format | `software-developer` (`java-developer`, `angular-developer`) | Spotless / Prettier+ESLint clean | |
| 09 Quality | `qa-engineer` | coverage >= 90%, CRAP <= 8, E2E, visual, security | |
| 10 Handover | `technical-lead` | SSOT, parity report, runbook, deviations register | |

Appian contact is limited to `appian-discovery`, `appian-analyser` and `appian-interface-capture`
(plus `appian-component-creator` in an Appian sandbox). Everything else works on saved artifacts.

## Prerequisites

- GitHub Copilot Desktop or CLI with the agents and skills installed (see the
  [team guide](../../docs/TEAM_GUIDE.md) copy scripts), at user level or in the project.
- The **Appian Dev MCP server** (distributed by Appian; install it separately and configure the
  `appian` server in your client; see
  [`mcp.appian.example.json`](../../.github/skills/appian-to-java-angular-migration/templates/mcp.appian.example.json)).
  Prefer browser authentication; never put credentials in files. Optional: Appian MCP Server for runtime
  reference checks.
- The `knab-appian-style-library` checkout (path in `migration.config.json` -> `paths.styleLibrary`,
  granted to the client with `/add-dir` or as a workspace folder).
- Node 18+/npm, Angular CLI, Playwright, JDK 21. Java builds use the committed Gradle Wrapper.
- A Playwright storage-state file for authenticated capture, **kept outside git** (git-ignored).
- A read-only Appian account and, for state-changing checks, an isolated test environment (otherwise
  such checks are recorded as validation gaps).

## Start

1. In the consumer repository copy `templates/migration.config.json` to the root as
   `migration.config.json`, review it, and place the Appian source exports (if any) read-only.
2. Select `appian-to-java-angular-migration` (or `technical-lead`) and ask:

```text
Run stage 00 intake for the Appian application <name>. Use migration.config.json. Stop at awaiting-approval.
```

3. After each approval gate, ask for the next stage. For the whole local loop:

```text
Drive the migration end to end with the orchestration procedure; stop at every approval gate and report status.
```

A stage's `result.json` and `<workspace>/appian/progress.json` show position; no chat history is needed to resume.

## Target architecture
Provide the signed-off target architecture at intake (`architecture.reference` in `migration.config.json`). Stage 04 then maps what was found in Appian onto it and lists gaps; it does not redesign. Code generation, tests and review are based on that architecture and mapping. Without a reference the pipeline falls back to a full design that a human must approve.

## Interfaces
Interface pages are built from the **Appian Style Library** (`paths.styleLibrary`), never Material or hand-written substitutes. Structure and behaviour come from the Appian object's own SAIL (`layoutTree`, parsed by `appian-analyser`); a deterministic name match against the library manifest - also computed once by `appian-analyser`, into `assessment/library-coverage.json` - decides which library component each node uses, not a browser scan of a captured page. Look is the library's own default-theme rendering plus brand tokens; a page's own pixels are captured only for interfaces the plan marks **Tier B** (complex, a library gap, or custom branding) and only once, for a region-level screenshot check. Most pages are **Tier A**: visual verification there is structural (the right library components, in the right order, in the right `showWhen` states) with no Appian browser contact at all. This keeps `appian-interface-capture` out of stage 01 and out of most of stage 07, and avoids capturing, inventorying and diffing the same page twice. See `references/procedures/interface-capture.md` ("Verify tiers") for the full rule.

## Guardrails in one paragraph
Appian is read-only evidence; behaviour is preserved (quirks reproduced and listed, differences are
approved `DEV-###` deviations); humans approve stages 00, 04 and 06; unused objects are excluded only by a recorded human decision (never deleted in Appian, never on in-degree alone); no bulk generation while the plan is
rejected or architectural decisions are open; no speculative patterns; gates (90% coverage, CRAP <= 8, format,
build, E2E, visual) are never lowered, skipped or gamed; no secrets, credentials or personal data anywhere.

## Headless mode
Not wired yet. The Appian agents are listed in `.github/headless-excluded.txt`. A headless run would need
service-account access to Appian and a provider/runner adapter comparable to the `net-to-java-migration`
headless adapter, whose validator is tied to the .NET configuration shape; that is future work.
