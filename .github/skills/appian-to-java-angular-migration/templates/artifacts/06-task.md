---
id: T-001
title: Short imperative title
owner: software-developer
status: todo
wave: 0
parallel: false
depends_on: []
traces: [F-001, C-001]
objects: []
verifyTier: null  # Interface tasks only: "A" | "B" (see interface-capture.md "Verify tiers"); omit/null for non-interface tasks
---

# T-001: Short imperative title

## Goal
What exists after this task that did not exist before.

## Scope
- In scope:
- Out of scope:

## Inputs
Analysis JSON, contract files, captures, architecture sections, ADRs, saved baseline evidence.
Never the live Appian source (only discovery, analyse and capture tasks may touch it).

## Approach notes
Constraints from architecture/ADRs; anything the executor must not decide alone.

## Definition of done
- [ ] Output produced as scoped, in the paths named by the architecture
- [ ] Tests for every rule and error path of the traced features exist (RED confirmed before code where applicable)
- [ ] Behaviour matches Appian (deviations logged in `07-implementation/deviations.md` and approved)
- [ ] Formatter check passes (Java and Angular, as touched)
- [ ] Build and all tests pass (`./gradlew check`; `ng test`; Playwright where in scope)
- [ ] Coverage and CRAP on touched code meet the project gates
- [ ] Visual verdict PASS or PASS_WITH_GAPS recorded at the assigned `verifyTier` (interfaces only)
- [ ] `progress.json` and the task log updated

## Execution log
(Filled in by the executor: what was done, decisions, deviations, commands run, results.)
