---
name: ai-context-engineering
description: Design or diagnose native Copilot progressive skill loading, dmtools prompt assembly, artifact handoffs and token/cache observation. Use when startup context is large, required skills are not invoked, references load eagerly or consumption needs evidence-based tuning.
---

# Native context engineering

1. Identify the real provider/wrapper, pinned versions, actual cwd, native payload,
   effective prompts including parents, task contract and permission boundaries.
2. Read [loading and measurement](references/context-loading.md) for loading/
   observation changes. Copilot owns native discovery, invocation and internal
   context management; dmtools prepares/observes, not a second skill loader.
3. Remove skill bodies and exhaustive references from effective `cliPrompts`.
   Keep task input paths, required skill names, contract references and necessary
   baseline only. Mandatory security rules remain enforced.
4. Plan real dmtools/provider-route evidence: required invocation, optional
   selection, unrelated negative case, lazy reads, missing-skill failure and
   restricted reviewer. Do not execute dmtools locally.
5. Compare representative tasks using supported usage metrics and equivalent
   output/gate results. Select budgets from evidence, not universal thresholds.

Output: effective-loading map, scoped change proposal, evidence/telemetry gaps,
matched consumption comparison and headless acceptance plan.
