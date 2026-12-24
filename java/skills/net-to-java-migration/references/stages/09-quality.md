# Stage 09: Quality gate (qa-engineer; software-developer fixes)

Template: [quality report](../../templates/artifacts/09-quality-report.md). Output: `09-quality/quality-report.md` plus the evidence files the contract requires (`build.txt`, `format.txt`, `jacoco.xml`, `method-crap.json` or as configured).

1. Confirm `quality.crap` (`tool`, `version`) is configured and approved ([crap-measurement](../crap-measurement.md)); otherwise `blocked`. The validator refuses completion without it.
2. Run `./gradlew build` (tests, JaCoCo verification, spotlessCheck). Record coverage as a ratio and the maximum per-method CRAP across in-scope methods.
3. Analyse failures: add meaningful unit tests first, simplify second; coverage that only integration tests provide does not help unit-based CRAP.
4. Task scope: fix now and re-run. Project scope: create remediation tasks in the plan (owner, definition of done, trace), set implementation back in progress and stop; re-run 08 and 09 afterwards.
5. Complete only when build, formatting, coverage >= minimum and CRAP <= maximum all pass with evidence. Exceptions need a human decision recorded in the report. CI independently recomputes measurements; the worker never invents them.
