# Gradle baseline (foundation task)

Adapt to the approved architecture. Look up current stable versions when you use
this; do not copy versions from here. Use the Spring Boot plugin / BOM for managed
dependencies. Preserve existing consumer build conventions.

## Required characteristics
- Gradle Wrapper committed (`gradlew`, `gradlew.bat`, `gradle/wrapper`); CI and developers use it.
- Java toolchain from the intake decision (`java { toolchain { languageVersion = ... } }`).
- Unit tests (`*Test`) run by the `test` task; integration tests (`*IT`) by a separate
  `integrationTest` task (own source set or JVM test suite) wired into `check`.
- JaCoCo report plus `jacocoTestCoverageVerification` enforcing the approved minimum
  (default 0.90, counter LINE), wired into `check`. The minimum must equal
  `minimumLineCoverage` in `migration.config.json`.
- Spotless with google-java-format (or the consumer's approved formatter):
  `spotlessApply` formats, `spotlessCheck` verifies and is wired into `check`.
- A single module unless the architecture defines several. No plugins or
  dependencies the architecture does not need.

## Sketch (Kotlin DSL)
```kotlin
plugins {
    java
    jacoco
    id("org.springframework.boot") version "<current stable>"
    id("io.spring.dependency-management") version "<current stable>"
    id("com.diffplug.spotless") version "<current stable>"
}

java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }

tasks.test { useJUnitPlatform(); finalizedBy(tasks.jacocoTestReport) }

// integrationTest: dedicated source set/suite running *IT; tasks.check depends on it.

tasks.jacocoTestCoverageVerification {
    violationRules {
        rule { limit { counter = "LINE"; value = "COVEREDRATIO"; minimum = "0.90".toBigDecimal() } }
    }
    // exclusions: only those listed in the test strategy
}
tasks.check { dependsOn(tasks.jacocoTestCoverageVerification) }

spotless { java { googleJavaFormat(); removeUnusedImports() } }
```
Coverage that counts toward the gate should include integration tests only if the
test strategy says so and the JaCoCo execution data is merged explicitly.

## Notes
- Per-method CRAP needs unit-test coverage by default; keep business logic reachable
  by unit tests. See [CRAP measurement](crap-measurement.md).
- Add Java/Gradle version enforcement only if the consumer needs it.
