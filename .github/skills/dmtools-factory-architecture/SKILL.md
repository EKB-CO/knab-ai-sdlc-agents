---
name: dmtools-factory-architecture
description: Explain or design AI SDLC factory responsibilities across DM.AI knowledge, dmtools-dart/Java, agent packs, native Copilot, GitHub Actions/Jenkins and Jira/Confluence. Use when locating a capability, selecting architecture or separating local expertise from headless orchestration.
---

# Factory architecture

1. Identify the requested project outcome, runtime choice and actual CI/tracker/
   provider responsibilities. Dart is default; Java is explicitly selected.
2. Read [architecture map](references/architecture.md) for ecosystem or ownership
   questions. Distinguish reference Java/fa behavior from verified target behavior.
3. Map local native agent/skills separately from headless runner JSON/actions.
   The factory specialist is local-only; dmtools and deterministic CI own lifecycle.
4. Keep project facts in explicit artifacts and configuration; no custom YAML
   profiles, mandatory SDK service or competing orchestrator.
5. Produce an ownership/design map with verified/inferred/unverified claims,
   missing adapters, approval boundaries and headless acceptance evidence.

Output: component/stage map, chosen contracts, source-of-truth pointers,
decisions and concrete integration gaps. A reference architecture is not
evidence that dispatch, native loading or a factory pipeline already works.
