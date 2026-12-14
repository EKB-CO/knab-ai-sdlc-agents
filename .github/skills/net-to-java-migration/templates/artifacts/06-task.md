---
id: T-001
title: Short imperative title
owner: software-developer
status: todo
wave: 0
parallel: false
depends_on: []
traces: [C-001, F-001]
---

# T-001: Short imperative title

## Goal
One or two sentences: what exists after this task that did not exist before.

## Scope
- In scope:
- Out of scope:

## Inputs
Architecture sections, feature entries, .NET source locations, ADRs.

## Approach notes
Constraints from the architecture or ADRs. Anything the executor must not decide for itself.

## Definition of done
- [ ] Code implemented as scoped, in the packages named by the architecture
- [ ] Unit tests cover every business rule and error path of the traced features
- [ ] Integration tests exist where the task touches a boundary
- [ ] Behaviour matches the .NET source (deviations, if any, logged and approved)
- [ ] Formatter check (`spotlessCheck`) passes
- [ ] `./gradlew build` and all tests pass
- [ ] CRAP measurement on changed methods passes (approved tool)
- [ ] Coverage of touched code meets the project minimum
- [ ] Task log below is filled in

## Execution log
(Filled in by the executor: what was done, decisions, deviations, commands run, results.)
