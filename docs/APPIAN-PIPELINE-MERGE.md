# Appian pipeline merge analysis

Date: 2026-12-14. Inputs: Eduardo's `.NET to Java migration assistant` (vendor-neutral roles, skills, rules,
guardrails, stage contract 00-10, scaffolder), Alina's Appian migration framework (Claude Code agents, pipeline
document, Style Library, Appian Dev MCP bundle), and this library (already holding the .NET-to-Java port,
`java-best-practices`, Gradle conventions, Appian Style Library agents).

## What each repository is

| | Eduardo | Alina |
|---|---|---|
| Axis | **Process and governance**, source-agnostic in shape | **Source- and target-specific automation** for Appian -> Angular + Java |
| Strength | Roles, 7 guardrails, approval gates, quality gates (90% coverage, CRAP <= 8), task files with owners and DoD, parity report, handover, IDs | Read-only Appian evidence (Dev MCP, browser capture), per-object RED/GREEN/BUILD/SWAP, TypeScript contract first, Style Library reuse, visual verify, SSOT, scaling tiers |
| Weakness | Nothing about Appian, Angular or object-level work; Maven/crap4java | No human gates, no enforced quality gates, no roles/guardrail vocabulary; Claude-only agent files; Maven; committed credentials/browser profile |
| Shape | Stage skills + templates; per-vendor scaffolder | 12 specialist agents + one 60 KB narrative |

They are complementary rather than overlapping: Eduardo's pipeline has the frame (stages, owners, gates, evidence)
but no Appian-specific *content*; Alina's has the content but no frame. Almost every Alina agent maps to a stage
or role of Eduardo's pipeline.

## How they were clubbed

1. **Stage ids stay Eduardo's (00-10); Alina's steps nest inside them** (see the table in the skill's
   [pipeline](../.github/skills/appian-to-java-angular-migration/references/pipeline.md)). Discovery (0) -> 01;
   features/user stories -> 02; architect (2b) -> 04; test strategy (2a) -> 05; plan + validate (1, 2) -> 06; steps
   3-8 per object -> 07 as task chains; documenter (9) + final review -> 10. New stages 08 (format) and 09 (quality)
   and the intake/approval gates are Eduardo's additions to Alina's flow.
2. **Roles own stages; specialist agents remain only where tool access differs.** Alina's 12 agents became:
   five generic role agents (`business-analyst`, `solutions-architect`, `technical-lead`, `qa-engineer`,
   `devops-engineer`) executing procedures; three Appian-contact agents (`appian-discovery`, `appian-analyser`,
   `appian-interface-capture`); a read-only `appian-migration-reviewer`; `angular-developer`; the existing
   `java-developer`; and one stage worker `appian-to-java-angular-migration` (the orchestrator, shortened).
   This follows the plan's rule to avoid an agent per role/stack/direction while preserving the Appian read-only
   tool boundary.
3. **Procedures live in one skill** (`references/procedures/*.md`), loaded on demand; the Java step is the Java team's skill
   `java-appian-generation` in `java/skills/`. The contract (`stages.json`),
   guardrails, gates, workspace layout, styling reference and artifact templates are beside the procedures.
4. **Machine artifacts and stage documents coexist.** Alina's JSON (discovery, analysis, plan, ADR, SSOT, progress)
   stays in `<workspace>/appian/` and is the source for tooling; Eduardo-style documents (`architecture.md`, ADRs,
   `plan.md`, task files, test strategy, parity report) are rendered from it and are what humans approve.
5. **Guardrails became explicit stops in every procedure** (`references/guardrails.md`): source immutability =
   Appian read-only; behaviour preservation = lift-and-shift with `bugs-to-fix.md` + `DEV-###` deviations;
   approval gates; scope; no over-engineering; quality gates; security and secrets.

## Conflicts and how they were resolved

| Conflict | Resolution |
|---|---|
| Test strategy before architecture (Alina) vs after (Eduardo) | Eduardo's order; standing testability requirements feed the architect; stage 05 can send change requests back to 04 |
| Plan before architecture (Alina) vs after (Eduardo) | Eduardo's order; plan consumes ADRs and test strategy |
| Maven (Alina, Eduardo/crap4java) vs Gradle (this library) | Gradle Wrapper only; CRAP via an approved Gradle/Angular-compatible measurement, missing = blocked |
| Alina's `@Disabled`/`xit` stubs for unclear logic vs the no-`@Disabled` guardrail | Allowed only as tracked pending stubs that block `done` and stage 09 unless a human approves an exception |
| Architect read Appian directly (Alina) vs Appian contact limited to three agents | Architect is local-only; if more source detail is needed it raises a `Q-###` for the technical-lead to run the analyser |
| Alina's architecture lists applied as defaults vs "justify every pattern" | Stage 04 is a conformance mapping onto the signed-off target architecture (design mode only if none exists); her lists are fallbacks where the reference is silent; ADRs only for gaps and approved deviations; generation, tests and review are based on the approved architecture and mapping |
| Claude Code tool names and `.claude/agents` | Copilot-native `.agent.md`, neutral capabilities, MCP server `appian/*` |
| `migration-output/` tree vs Eduardo workspace | Appian tree kept as `<workspace>/appian/`; code in `javaTarget`/`angularTarget`; tests inside those projects |
| Alina's repo commits `.browser-profile/auth.json`, `.env` | **Not imported.** Nothing from `appian-dev-mcp-server` (credentials, browser profile, binaries) was copied |

## What was deliberately not imported
- `appian-dev-mcp-server/` (vendor package, binaries, committed browser profile/credential files). Install it from
  Appian; the skill provides an example MCP configuration with placeholders only.
- `style_library/` (2,800 files): it is the separate `knab-appian-style-library` repository the existing
  component-creator / interface-converter agents already target. Alina's `.claude/agents` there were not compared.
- `migration-guide.html`, `SETUP.md` (superseded by the migration README and the example MCP config).

## Extending each pipeline with the other
- **.NET-to-Java gains from Alina:** per-object RED/GREEN/BUILD/SWAP and a contract-first loop, `progress.json`
  resume, SSOT consolidation and scaling tiers could be adopted by `net-to-java-migration` stage 07/10; independent
  read-only plan validation before the 06 gate; testability requirements as architect input.
- **Appian gains from Eduardo:** everything in the merge above (gates, roles, task files, parity report, deviations).
- Shared building blocks now exist for a third direction (for example React to Angular): the five role agents, the
  guardrails and gates, the artifact templates and the stage-contract shape.

## Open items / follow-ups
1. Headless wiring and a validator for the Appian stage contract (the existing validator is bound to the .NET config shape).
2. An approved Gradle-compatible and Angular-compatible CRAP measurement (project decision at intake).
3. An `angular-best-practices` skill equivalent to `java-best-practices` (Angular rules currently live inside the
   generation procedure).
4. Review Alina's still-committed credential files and rotate anything real (see the hand-off notes).
5. Dry-run the pipeline on a small Appian application to validate procedure sizes, stage 07 task chains and the
   Dev MCP function names used by the evidence agents (the procedures keep Alina's names; they were not executed here).
