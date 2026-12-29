---
name: appian-to-java-angular-migration
description: Migrate an Appian application to Spring Boot (Java, Gradle) plus Angular through the full SDLC - intake, read-only Appian discovery, feature inventory, architecture, test strategy, plan, per-object RED/GREEN/BUILD/SWAP implementation, format, quality gates and parity handover - with human approval gates and shared guardrails. Use for any stage or task of an Appian migration, locally or on an approved worker.
---

# Appian to Java + Angular migration

1. Establish the consumer repository, the requested stage or task, the writable roots
   (`paths.workspace`, `paths.javaTarget`, `paths.angularTarget`, `paths.infra`) and the
   approved decisions in `migration.config.json`. Seed it from
   [the configuration template](templates/migration.config.json) only in the consumer;
   defaults are proposals until stage 00 is approved. Do not migrate this shared library.
2. Read [guardrails](references/guardrails.md) first; they bind every role. Then read the
   requested row of [the stage contract](references/stages.json) and the procedure(s) it
   names under [references/procedures/](references/procedures/). The procedure `java-generation` is
   the `java-appian-generation` skill of the Java team; if it is not installed, the Java step is `blocked`. Load only what the
   stage needs; [pipeline](references/pipeline.md) explains the merged flow,
   [workspace](references/workspace.md) the layout/IDs/statuses, [gates](references/gates.md)
   the quality gates and testability requirements, [styling](references/styling.md)
   design tokens. Use [artifact templates](templates/artifacts/) for stage documents.
3. Work one stage or one dependency-ready task at a time. The stage owner role in
   `stages.json` executes it (technical-lead, business-analyst, solutions-architect,
   qa-engineer, software-developer, devops-engineer); selecting a role never grants
   approval, publishing or deployment authority.
4. **Appian is read-only evidence.** Only `appian-discovery`, `appian-analyser` and
   `appian-interface-capture` may use the Appian MCP/browser; every other role works on
   their saved artifacts. Request a fresh snapshot instead of reaching into Appian.
5. The signed-off **target architecture is binding**: stage 04 maps Appian onto it and records gaps; generation,
   tests and review follow it and the mapping, not generator defaults. Gaps or flaws become decisions for a human.
6. Behaviour is lift-and-shift: reproduce Appian quirks, list them in `bugs-to-fix.md`,
   record every approved difference as a `DEV-###` deviation. No bulk generation while
   the plan is REJECTED or architectural design decisions are `OPEN`.
7. Java: Java 21 / Spring Boot through the committed Gradle Wrapper (never Maven);
   invoke `java-best-practices` for Java code. Angular: standalone components composed
   from the Appian Style Library. Both: coverage >= 90% line, per-method CRAP <= 8 via an
   approved measurement, formatters clean, no weakened gates ([gates](references/gates.md)).
8. Stages 00, 04 and 06 end `awaiting-approval`; stop. Only a human can approve those exact
   revisions; reviewers and validators do not. Finish each stage by writing its `result.json`
   and keeping `appian/progress.json` truthful.
9. Missing decisions, tools or evidence are a recorded blocker or `Q-###`, not a guess.

Prerequisites outside this library: the Appian Dev MCP server (installed separately; see
[the example MCP config](templates/mcp.appian.example.json)), the `knab-appian-style-library`
checkout, Node/Angular tooling, Playwright. Never commit credentials, `.env` files, MCP
state or browser storage-state files. Headless execution of this migration is not wired in
this library yet; run it locally with the agents, or have the consumer's CI own a runner.
