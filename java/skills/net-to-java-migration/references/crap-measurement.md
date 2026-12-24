# CRAP measurement

CRAP combines cyclomatic complexity (CC) and coverage per method:

```
CRAP = CC^2 * (1 - coverage)^3 + CC
```

A fully covered method scores its own complexity; an uncovered method of
complexity 4 scores 20. The approved limit is a maximum of 8 per method.

## Tooling status
No Gradle-compatible implementation is bundled. `crap4java` is Maven-only and is
deliberately not imported. A consumer must select and pin an approved measurement
at intake, or stage 09 is `blocked`. Complexity-only metrics are not a substitute,
and a metric must never be invented.

## Possible approaches for a consumer to evaluate and approve
- A Gradle-native CRAP/complexity plugin or tool, pinned by version/digest.
- Computing CRAP in trusted CI from the JaCoCo XML report: each `<method>` element
  carries `COMPLEXITY` and `INSTRUCTION`/`LINE` counters, so CC and coverage per
  method are available without a separate tool. The formula and counter choice
  (instruction vs line coverage) must be approved and recorded.
Record the chosen tool and version in `quality.crap` of `migration.config.json`
(stage 09 cannot complete without it). Either way, write the per-method results to the evidence file named in the stage 09
`quality.evidence.crap` field (for example `method-crap.json`).

## Interpreting findings
- Low coverage on complex code: add meaningful unit tests for uncovered branches first.
- High complexity: simplify only after tests protect the behaviour (extract cohesive
  methods, guard clauses, flatten nesting).
- Coverage only from integration tests: unit-test-based measurement will not see it;
  add unit tests or move logic into a unit-testable class.
- Methods with no coverage data: determine whether they are untested, excluded, or
  the coverage agent was dropped (for example a Gradle `jvmArgs`/`argLine` override).
- Never fix a finding by splitting a method only to lower its score while leaving
  the logic untested.
