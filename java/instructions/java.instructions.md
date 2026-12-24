---
applyTo: "**/*.java,**/*.gradle,**/*.gradle.kts"
---

Java builds use the committed Gradle Wrapper and the project's exact gate tasks.
Use installed `java-best-practices` when its Java/Spring expertise is relevant.
Keep project-approved architecture, target versions and quality thresholds explicit.

Long supporting guides under `java` are demand-loaded knowledge, not universal
project defaults. Read [architecture](java/architecture-design.md) or
[review guidance](java/review_role.md) only when the task needs them and the
project adopts those constraints. Do not load all review checklists at startup.

For design and test work load the `java-best-practices` references on demand:
engineering principles (no speculative patterns or layers), Java standards and
testing standards. Coverage/CRAP/format gates are fixed bars: fix the cause, never
the threshold.
