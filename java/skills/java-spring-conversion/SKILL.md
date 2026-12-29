---
name: java-spring-conversion
description: The Spring Boot 4 and Java 21 side of an application conversion, used together with the convert skill for node-spring, dotnet-spring and appian-spring slices - project scaffold, package layout, code style, structure checks, and how Node, .NET and Appian logic map to Spring. Load it when a conv- agent or a stage of convert points here. Not for everyday Java work in an existing application; use java-best-practices for that.
---

# Spring conversion target

The Java part of the conversion kit. The `convert` skill runs the stages, records the original's behaviour and replays it;
this skill says what the Spring result looks like and checks it. Start a conversion with `convert`, not here.

**Paths.** `<spring>` is this skill's base directory, `<skill>` is the `convert` skill in the folder next to it. Both are
installed together. Paths that start with `targets/`, `sources/` or `scripts/` are relative to this skill.

## Target

[Overview and scaffold](targets/spring/overview.md) · [package layout](targets/spring/layout.md) ·
[code style](targets/spring/code-style.md) · [Gradle baseline](targets/spring/gradle-baseline.md). Tested tool versions are in
`targets/spring/versions.json`, the files that the scaffold adds in `targets/spring/assets/` and `targets/spring/gradle-parts/`.

## Source to Spring

| Kind | Reading the original | Capabilities (library choices) | Rules | More |
|---|---|---|---|---|
| `node-spring` | [overview](sources/node/overview.md), [inventory](sources/node/inventory.md), [oracle](sources/node/oracle.md) | [capabilities](sources/node/capabilities.md) | [rules](sources/node/mapping-rules.md) | |
| `dotnet-spring` | [overview](sources/dotnet/overview.md), [inventory](sources/dotnet/inventory.md), [oracle](sources/dotnet/oracle.md) | [capabilities](sources/dotnet/capabilities.md) | [rules](sources/dotnet/mapping-rules.md) | [MongoDB](sources/dotnet/mongo-to-postgres.md) |
| `appian-spring` | [overview](sources/appian-logic/overview.md), [inventory](sources/appian-logic/inventory.md), [oracle](sources/appian-logic/oracle.md) | [capabilities](sources/appian-logic/capabilities.md) | [rules](sources/appian-logic/mapping-rules.md) | [schema](sources/appian-logic/schema-from-datatypes.md), [processes](sources/appian-logic/process-to-bpmn.md), [rule cases](sources/appian-logic/rule-cases.md) |

`overview.md` is the start of a kind; `inventory.md` and `oracle.md` say how to read the original and record its behaviour.
The stages that use them are in `convert`. Appian and .NET originals are never started:
copy `external.yaml` when there is a recording or a non-production service.

## Scripts (Node 20+, no dependencies)

- `scripts/scaffold-spring.mjs`: creates the empty target project (stage `scaffold`).
- `scripts/validate-backend-plan.mjs`: rejects plans that break the package layout (stage `plan`).
- `scripts/validate-spring-structure.mjs`: rejects misplaced classes and code that breaks the code style (stages `convert` and
  `final-verify`). `conv-state.mjs` of `convert` calls it and does not close those stages without it.
