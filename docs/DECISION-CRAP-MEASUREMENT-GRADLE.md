# Decision Brief: CRAP Measurement for Gradle-Based Migrated Java Apps

Status: **Open, for discussion and decision**
Scope: `net-to-java-migration` skill, stage 09 (quality), and the SDLC quality gates for migrated apps.

## 1. Context

The migration pipeline enforces two quality bars on migrated Java code:
- line coverage >= 0.9
- per-method CRAP <= 8, where `CRAP = CC^2 x (1 - coverage)^3 + CC`

The pipeline is **Gradle-only** (Gradle Wrapper). Maven is deliberately not supported.

The reference toolkit (`eduardo-net-to-java-migration`) measures CRAP with `crap4java`, which is Maven-based. We have no approved way to measure CRAP on Gradle projects yet.

Current implementation state (on `main`):
- `project.config.json` has no `quality.crap` entry by design.
- `scripts/stage-contract.mjs` blocks stage 09 completion unless `quality.crap.tool` and `quality.crap.version` are set.
- The validator rejects any tool name matching `/maven|crap4java/i`.
- `references/crap-measurement.md` states the formula and notes there is no bundled tool.
- The guardrails forbid substituting complexity-only metrics for CRAP.

So the pipeline is wired to **require** an approved Gradle-compatible tool, but none is chosen.

## 2. Options

### Option A: `media.barney.crap-java` Gradle plugin (fork of `unclebob/crap4java`)
Source: https://github.com/fabian-barney/crap-java (Apache-2.0).

- Usage: plugin id `media.barney.crap-java` version `2.0.2`, task `crap-java-check`, config `crapJava { threshold.set(8.0) }`.
- Reads the JaCoCo XML at `build/reports/jacoco/test/jacocoTestReport.xml`.
- Complexity is source-level (javac AST). Coverage is the lower of JaCoCo instruction and branch coverage per method.
- Threshold default is 6, configurable; it warns outside 4 to 8, so 8 is allowed.
- Requires Gradle 8.14.6+ on JDK 21, or Gradle 9.8/9.9 on JDK 21/25.

Pros: closest to the original algorithm, Gradle-native, no second build tool.

Cons and risks:
- Very small project (about 3 stars, 1 fork, 564 commits): supply-chain and maintenance risk. Pin the version and review the source before approving.
- Its coverage metric is stricter than line coverage, so results will not match Eduardo's setup exactly.
- **Unconfirmed (from a web search and one page fetch, not from running it):**
  1. Whether the task runs `test` and `jacocoTestReport` itself or only reads an existing report.
  2. Whether a threshold breach fails the Gradle build.
  3. The latest release date and recent activity.

### Option B: Own script computing CRAP from the JaCoCo XML
Each `<method>` in the report has `COMPLEXITY` and coverage counters. A small script run in trusted CI applies the formula.

Pros: no third-party dependency; we control the metric and its definition.

Cons: JaCoCo complexity is bytecode-based, so it differs slightly from source-level complexity; we must write, test and maintain the script.

### Option C: crap4java with a CI-only Maven shim
Add a shim `pom.xml` (source and test dirs pointing at the Gradle ones, duplicated dependencies, JaCoCo plugin) and run `crap4java` against it. This is plausible but unverified; I have not run crap4java on a Gradle project.

Pros: uses the original, known tool.

Cons:
- Dependencies must be kept in sync by hand in two files; platforms/BOMs, version catalogs, `testFixtures` and the `integrationTest` source set map poorly to a pom.
- Tests run twice, and the Maven run can disagree with Gradle's, so the measured number may not describe the shipped build.
- CI needs Maven as well as Gradle.
- Requires changing policy: the validator, `guardrails.md`, `crap-measurement.md` and tests, plus an ADR per migrated app.

### Not viable
- Running crap4java unchanged on a Gradle project (it shells out to `mvn`).
- Complexity-only metrics (Checkstyle, PMD) as a substitute for CRAP; the guardrails forbid it.

## 3. Comparison

| Criterion | A: crap-java plugin | B: own script | C: Maven shim |
|---|---|---|---|
| Gradle-native | Yes | Yes | No (second build) |
| Third-party dependency | Yes (small project) | No | Yes (+ Maven) |
| Metric fidelity to crap4java | High | Medium (bytecode CC) | Highest |
| Maintenance effort | Low | Medium | High (pom drift) |
| Policy changes needed | None | None | Validator, guardrails, docs, ADR |
| Unknowns to resolve | 3 (see above) | None | Behaviour on Gradle projects |

## 4. Recommendation

1. Spike Option A on a sample Gradle project to settle the three unconfirmed points.
2. If it passes, approve it with a pinned version and record `quality.crap: { tool: "media.barney.crap-java", version: "2.0.2" }` in `project.config.json`. The current validator accepts this name, because it only rejects names containing `maven` or `crap4java`.
3. If the spike fails, use Option B.
4. Keep Option C as a last resort only.

## 5. Decisions needed

1. Which option is the approved approach (A, B or C)?
2. Is the stricter coverage metric in Option A (lower of instruction and branch) acceptable, or should the line-coverage gate remain the sole coverage measure?
3. Should the CRAP and coverage gates be aligned across the pipeline? Migration defaults are CRAP <= 8 and coverage >= 90%, while `.github/instructions/java/review_checklist.md` currently uses CRAP <= 12 and coverage >= 93%.
4. Who owns the spike and the version approval and review (supply-chain check)?

## 6. Follow-up work once decided

- Update `references/crap-measurement.md` with the chosen tool, its pinned version and verification caveats.
- Update `templates/artifacts/09-quality-report.md` and the stage 09 playbook if the tool's invocation or report differs.
- If Option B: add the script under the skill's `scripts/` with tests.
- If Option C: add the shim pom template, opt-in validator rule and ADR requirement, with updated tests and docs.
- Run `node --test` on `stage-contract.test.mjs` and `headless-adapter.test.mjs`.

## 7. Sources

- https://github.com/fabian-barney/crap-java
- https://gh.r-mj.com/fabian-barney/crap-java
- https://central.sonatype.com/artifact/tech.konnek.fast-crap/fast-crap-maven-plugin

Note: the facts about Option A come from public pages only and have not been verified by running the tool.
