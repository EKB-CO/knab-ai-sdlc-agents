# .NET to Java migration capability

The [migration agent](../../.github/agents/net-to-java-migration.agent.md) uses the
self-contained [net-to-java-migration skill](../../.github/skills/net-to-java-migration/SKILL.md)
for both local Copilot work and separately configured headless migration workers.
The factory setup specialist remains local-only.

## Local use

Use the library's local installer for user or repository scope; it discovers the
new migration agent and complete skill automatically. Include the self-contained
`java-best-practices` skill. Installing into another consumer must preserve its
manual assets and scoped instructions. A checkout alone is not native discovery.

In Copilot select `net-to-java-migration`, then give a bounded task:

```text
Use net-to-java-migration for stage 00 intake of this consumer's .NET project.
Keep dotnet read-only; write artifacts under migration and Java only under java.
Use Gradle. Record target decisions and missing CRAP measurement tooling.
Stop for human review; do not run dmtools, push, publish or deploy.
```

Review the bundled project configuration seed in the consumer, not this library.
The supported workflow has eleven stages: intake, discovery, feature inventory,
optional requirements, architecture, test strategy, plan, task implementation,
format, quality and handover. Intake/architecture/plan require explicit human
approval of the current artifact revisions. Java 21 and Spring Boot are intake
proposals; cloud/infrastructure choices remain consumer-owned.

## Headless use

The repository-owned
[headless adapter](../../.github/skills/net-to-java-migration/references/headless.md)
selects the native migration agent, materializes only its two-skill worker payload,
invokes one bounded Copilot process and validates stage output. It checks
sequential prerequisites, exact independent-check/human-approval receipts,
protected-content digests, source/target scope and an exclusive lock. Explicit
blocked retries archive evidence without discarding code or silently looping.

Use the bundled policy template and `headless-adapter.mjs runner` to generate a
standalone runnable Teammate job with no inherited publishing actions, or invoke
`worker` directly from approved Jenkins/Actions. The adapter ignores appended
ticket instructions; CI selects the stage and trusted policy. This is implemented
adapter/configuration code, not an installed or live-tested factory service.

Consumer CI still supplies runtime/pack/authentication, source read-only mounts,
native invocation evidence, independent semantic/quality verification and human
approval decisions. The adapter validates their receipt identities and digests;
it cannot perform a human approval or replace OS controls. Fetch the requested
project/shared refs at run startup, then freeze and record those resolved snapshots;
no SHA/release approval is needed for ordinary local skill installation.
Dart dmtools remains the default; Java dmtools requires explicit selection.

The configuration seed also records approved intake decisions: `architecture.mode`
(`mirror` default), `quality.format` (Spotless/google-java-format default) and,
once approved, `quality.crap` (`tool`, `version`), which stage 09 requires.
Coverage is at least 90%, with per-method CRAP at most 8. Java builds remain
Gradle-based. The Maven-only `crap4java` tool is deliberately not imported;
absence of an approved Gradle-compatible CRAP measurement blocks quality
completion. No quality metric or approval can be invented by the worker.

## Provenance and ownership

Reviewed read-only source: the local `eduardo-net-to-java-migration` toolkit,
revision `07324bed867455b346be498de64309e0e89ba8ad`. Its README, pipeline, config,
mapping skill and approval guard describe the migration concepts considered here.
No tracked license was present. The stage contract, adapter and execution
documents are independently authored. The later-added knowledge references
(`mapping.md`, `pitfalls.md`, `guardrails.md`, `roles.md`, `conventions.md`, the
stage playbooks, `templates/artifacts/` and the `java-best-practices` principles,
Java/testing/IaC standards) were ported from that toolkit and adapted to Gradle,
the `result.json` contract and Copilot-native layout; its Maven baseline,
`crap4java` guidance, scaffolder and Claude-specific output were not ported.
Confirm the upstream license position with its owner before wider distribution.
There is no dependency on that local source path, no vendored snapshot and no
automatic synchronization with upstream. Review future changes explicitly.

The inspected `knab-ai-factory` reference exposes dmtools `params.cliPrompts`
and runner inheritance, but its active development actions publish and commit.
Its observed Teammate fields and CLI prompt-file calling convention inform the
owned standalone adapter; none of those lifecycle actions are imported.
Consumer runtime compatibility and native skill invocation remain unverified
until approved worker-side checks. Source/reference repositories were not modified.

Library-owned files: the migration `.agent.md`, complete migration skill directory
and this document. Project config, source/target paths, artifacts, approvals,
tool pins, runner/CI bindings and tracker mappings belong to the consumer.
The generic local installer copies native assets, not those consumer decisions.

## Offline checks

From this library checkout:

```powershell
node --test .github\skills\net-to-java-migration\scripts\stage-contract.test.mjs .github\skills\net-to-java-migration\scripts\headless-adapter.test.mjs
```

Checks cover every stage, exact approval statuses, result/artifact boundaries,
optional requirements, blocked output, quality thresholds and real prompt/
validator entrypoints. Headless checks execute the actual generated command with
a mock Copilot worker, including all stages, receipt replay, locks, explicit retry,
timeouts and protected-content changes. No model, dmtools or external factory
pipeline runs locally.
