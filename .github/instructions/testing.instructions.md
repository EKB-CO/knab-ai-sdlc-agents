---
applyTo: "**/src/test/**,**/src/integrationTest/**,**/*Test.java,**/*IT.java"
---

Name tests after behaviour; arrange-act-assert, one behaviour per test, no logic in
tests. Keep them deterministic (inject `Clock`, no sleeps) with synthetic data. Never
add assertion-free tests, `@Disabled`, lowered thresholds or widened coverage
exclusions to pass a gate. Details: `java-best-practices` skill, `testing-standards.md`.
