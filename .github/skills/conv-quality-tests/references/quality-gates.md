# Quality gates per target

Configured by the scaffold (see `conv-target-angular` and `conv-target-spring-gradle`); the stage only runs them.
The Spring table is the template flavor. With `versions.scaffold` = `libra` the gate is the generated build; see
`conv-target-spring-gradle` `references/libra.md`.

## Angular target

| Check | Command | Notes |
|---|---|---|
| Typecheck | `npm run typecheck` | strict TS and strict templates, extended diagnostics are errors |
| Lint | `npm run lint` | type-aware strict rules, Angular and template accessibility, complexity 10, no `any`, no `!` |
| Styles | `npm run lint:styles` | Stylelint Standard |
| Format | `npm run format:check` | Prettier |
| Build | `npm run build` | `ng build` |
| Tests | `npm test -- --coverage` (Vitest, jsdom, V8 coverage) | add `--watch=false` where the runner needs it |

Autofix first: `npx prettier --write src`, `npx eslint --fix "src/**/*.{ts,html}"`, `npx stylelint --fix "src/**/*.css"`.

## Spring target (Gradle wrapper, Java 21)

| Check | Command | Notes |
|---|---|---|
| Compile | `./gradlew compileJava compileTestJava` | `-Xlint:all -Werror`, Error Prone, NullAway (JSpecify mode) |
| Format | `./gradlew spotlessCheck` (fix: `spotlessApply`) | |
| Style | `./gradlew checkstyleMain checkstyleTest` | no wildcard or unused imports, braces, one statement per line |
| Bugs | `./gradlew spotbugsMain` | with FindSecBugs |
| Patterns | `./gradlew pmdMain` | error-prone category, for example duplicate literals |
| Architecture | part of `./gradlew test` | ArchUnit: web to service to repository, constructor injection |
| Tests and coverage | `./gradlew test integrationTest jacocoTestReport` | JaCoCo XML under `build/reports/jacoco/` |
| All | `./gradlew check` | wired so that every gate above runs |

Exemptions only through the profile's `gates.code_quality.disabled_rules`; every exemption is listed in the report.
A rule that fails often is fixed in the code or recorded as a lesson, never silenced.

## Coverage sources

- Angular: `coverage/lcov.info` (set the Vitest reporter to include `lcov`) or the V8 report your runner writes.
- Spring: `build/reports/jacoco/test/jacocoTestReport.xml`. Whether integration tests count toward the gate is a
  decision of the test strategy in `oracle/test-assessment.md`; merge execution data explicitly in the Gradle
  config if they do.
