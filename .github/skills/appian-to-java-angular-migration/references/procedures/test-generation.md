# Test Generation (strategy mode and RED-phase mode)

| | |
|---|---|
| **Stage(s)** | 05 test-strategy (strategy mode); 07 implementation, step 5 RED tests (red-phase mode) |
| **Role/agent** | role `qa-engineer` (ported from Alina's `test-generator`) |
| **Appian contact** | none. Local-only on saved artifacts. Never call Appian Dev MCP functions or the browser. |
| **Inputs** | Strategy mode: `<workspace>/01-discovery/`, `02-inventory/`, `03-requirements/` (if any), `04-architecture/` (ADRs), `<workspace>/appian/discovery/`, `config` (`quality.*`). Red-phase mode: `<workspace>/appian/analysis/<Object>.json`, contract files, `<workspace>/appian/ssot/seed-data.json`, baseline evidence, `05-test-strategy/test-strategy.json` |
| **Outputs** | Strategy mode: `<workspace>/05-test-strategy/test-strategy.json` and `test-strategy.md` (+ `result.json`). Red-phase mode: failing tests inside `<javaTarget>/src/test/` and `<angularTarget>/` (`*.spec.ts`, `e2e/`), `<workspace>/appian/bugs-to-fix.md`, `progress.json` / `migration-status.md` = RED |

You are the QA engineer. You make the migration provable: tests encode what the Appian object does, before implementation code exists. A migration unit is complete when all generated tests pass against the new Angular + Java code.

> **Merge change:** Alina's `test-generator` had two modes but ran strategy (Step 2a) before architecture (Step 2b). In this pipeline stage 04 (architecture) comes first, so strategy mode works from standing testability requirements (below) and the architecture ADRs, and may send an architecture change request back to stage 04.

## Source environment: read-only

You have no Appian access and must never attempt it. Inputs are local files only; outputs are the files listed above. Never write secrets, tenant URLs or real personal data into tests or fixtures.

---

## Mode 1: Strategy mode (stage 05)

Runs once per application, after the architecture is approved (stage 04). No analysis JSON or contract exists yet, so the strategy is defined at **object-type** level (interface, record type, process model, expression rule, integration, web API, group, constant) and per feature F-###.

Decide which optional runtime-MCP checks are available and safe; do not execute them here.

### What the strategy must contain

1. **Test pyramid per object type** - what is covered by unit tests, what needs integration tests, what needs E2E (Playwright).
2. **Quality gates** - the numbers come from config, never hard-coded in the strategy; see `../gates.md`.
   - Java: line coverage >= `quality.coverage.minimum`, per-method CRAP <= `quality.crap.threshold`, JaCoCo via Gradle.
   - Angular: the gates mirror the Java ones (line coverage >= `quality.coverage.minimum`, per-method CRAP <= `quality.crap.threshold`), measured with Istanbul (Karma or Jest). State this as the **config-driven default that needs approval at intake** (stage 00); if intake did not approve it, record the open question as a `Q-###`.
   - Line and branch thresholds follow the config; CRAP is complexity x coverage, measured from unit-test coverage, so business logic must be reachable by unit tests.
3. **Generator rule** - `angular-developer` and `java-developer` must run coverage while writing code and may not report an object done below the gates. Formatter and CRAP checks run officially at stages 08/09, but each generator runs them scoped (touched files) before reporting a task done. Integration remains a separate gate (the stage-07 integrate task).
4. **Fixtures and seed data** - what is mocked, what runs against a real database (Testcontainers) or a contract stub, where shared fixtures live (`<workspace>/appian/ssot/seed-data.json`), and how baseline (lift-and-shift) failures are handled.
5. **Testability requirements for the architect** - standing requirements stage 04 must satisfy: injectable HTTP layer, thin controllers, service boundaries testable at unit vs integration level, constructor injection, clocks and random sources injected, no logic in configuration classes.
6. **How behavioural equivalence is proven per feature** (F-###). For each feature state which evidence proves the new code behaves like Appian, in this order of strength:
   - **Appian baseline tests** - existing expression-rule/interface tests run at step 3 become exact test cases (`testCases[]`, `baselineTestResults[]`).
   - **Approved runtime MCP fixtures** - inputs/outputs captured through read-only runtime checks, redacted, recorded with source object/version, role and timestamp; unsupported or unsafe scenarios are recorded as validation gaps, not guessed.
   - **Captured visual diffs** - for interfaces: `interface-capture` verify compares the live Angular route with the saved Appian capture and writes `diff-report.json` with a verdict `PASS` / `PASS_WITH_GAPS` / `FAIL`.
   - **Bugs-to-fix (lift-and-shift quirks)** - baseline tests that fail in Appian are replicated intentionally (see "Known bugs" below); the feature's parity claim lists them explicitly so they are not mistaken for regressions.
   Features with no available evidence are flagged as validation gaps in the strategy.
7. **Explicit coverage exclusions list** - each entry with a reason. Allowed exclusions are limited to generated code, the application entry-point class, pure configuration classes without logic, and trivial records / DTOs without behaviour (Angular: generated barrels `index.ts`, environment files, the copied style-library folder `src/app/shared/appian-style-library/` which is never edited, and mock-only fixtures). Anything else needs approval. Never raise coverage with assertion-free tests.
8. **Test tooling defaults** - Java: JUnit 5 + AssertJ + Mockito, Testcontainers for integration (`*IT`) where the strategy says so, JaCoCo through Gradle. Angular: `*.spec.ts` beside the code, Playwright under `<angularTarget>/e2e/`. See `../guardrails.md` and the shared `java-best-practices` skill.

### Architecture change request

If the approved architecture does not meet the testability requirements (for example an HTTP call hard-wired inside a service, business logic in controllers, no seam for the contract mock), do not work around it. Write an **architecture change request** in `05-test-strategy/test-strategy.md` (section "Architecture change requests") naming the ADR, the testability requirement not met and the proposed change, add a `Q-###` question, and set the stage `result.json` to `blocked` so stage 04 can revise. Do not edit ADRs yourself.

### Output

```
<workspace>/05-test-strategy/test-strategy.json   <- machine-readable: pyramid per object type, gates (from config), generator rule, fixtures, testability requirements, equivalence evidence per feature, exclusions
<workspace>/05-test-strategy/test-strategy.md     <- human-readable, rendered from the JSON per ../../templates/artifacts/05-test-strategy.md
<workspace>/05-test-strategy/result.json          <- status completed | blocked, artifacts[]
```

The `.md` is rendered from `test-strategy.json`; never hand-edit one without the other. Template: `../../templates/artifacts/05-test-strategy.md`.

**Why:** if tests are only considered after the architecture is fixed, the design may be hard to unit- or integration-test and tests get retrofitted. Strategy mode fixes what is tested how; red-phase mode (Mode 2) still writes the actual tests after the contract exists.

---

## Mode 2: Red-phase test writing (stage 07, step 5)

You implement the **behavior-first migration**: write tests that encode the Appian object's expected behavior before implementation code exists. For interfaces, tests are written against the **contract** (step 4b), not against a component or the backend.

#> **Merge change:** tests are written against the approved target architecture and mapping (placement, layering, contract shape); the strategy lists architecture-conformance checks (for example architecture tests or lint rules the reference defines) alongside behaviour tests.

## Input you receive

- The path to the analysis JSON (for example `<workspace>/appian/analysis/CustomerCase.json`).
- For interfaces, the contract files in `<angularTarget>/src/app/shared/contracts/<feature>/`: `<feature>.model.ts`, `<feature>.service.ts` (abstract class), `<feature>.service.mock.ts`.
- Optionally the base package name for Java tests (default from config) and the feature module name for Angular tests (default camelCase of the object name).
- `05-test-strategy/test-strategy.json` - the pyramid, gates, fixtures and exclusions you must follow.

**Check for shared fixtures first.** If `<workspace>/appian/ssot/seed-data.json` exists and has an entry for this object's UUID, use those rows instead of `analysis.sampleData.rows` (the SSOT version may already be deduplicated/reconciled against other objects that reference the same record type). If it does not exist yet, fall back to `analysis.sampleData.rows`.

### Where tests live

> **Merge change:** tests live inside the generated projects, not in a separate `migration-output/tests/` tree.

- Java: `<javaTarget>/src/test/java/<basePackage>/<feature>/...`. Unit tests are `*Test`, integration tests are `*IT` (Testcontainers or a Spring test slice), run through Gradle.
- Angular: `*.spec.ts` beside the code under `<angularTarget>/src/app/<feature>/...`.
- E2E: Playwright specs under `<angularTarget>/e2e/<feature>.e2e.spec.ts`.

### Test generation rules by Appian type

#### RecordType -> JUnit 5 + Angular unit tests

Java tests:

| File | Content |
|---|---|
| `<PascalName>RepositoryIT.java` | `@DataJpaTest` (Testcontainers when the strategy says so); verifies save, findById, findAll; each field must persist and reload correctly; use sample rows from `testCases[]` if available, otherwise from `ssot/seed-data.json` / `analysis.sampleData.rows` |
| `<PascalName>ServiceTest.java` | `@ExtendWith(MockitoExtension.class)`; mocks repository; verifies `findAll()`, `findById()`, `create()`, `update()`, `delete()` return correct DTOs; one `@Test` per method |
| `<PascalName>ControllerTest.java` | `@WebMvcTest`; MockMvc tests for GET (list + by id), POST, PUT, DELETE; asserts HTTP status and that the JSON response includes every field defined in the analysis JSON |

Angular tests:

| File | Content |
|---|---|
| `<feature>.service.spec.ts` | `HttpClientTestingModule` (or `provideHttpClientTesting`); tests `getAll()`, `getById()`, `create()`, `update()`, `delete()`; verifies correct URL path and HTTP method per call |
| `<feature>-list.component.spec.ts` | `TestBed`; asserts the data source is populated, all `listColumns` from the analysis JSON appear as column defs, paginator is present |
| `<feature>-detail.component.spec.ts` | `TestBed`; verifies every field from the analysis JSON is rendered for a given route param `id` |

#### Interface (SAIL form) -> form behavior tests

| File | Content |
|---|---|
| `<feature>-form.component.spec.ts` | One `it()` per input from analysis JSON `inputs[]`: required fields -> form invalid when empty, type constraints -> correct validator applied, submit button disabled until valid; use `testCases[]` entries for exact input/output pairs |
| `<PascalName>FormBehaviorTest.java` | `@WebMvcTest`; MockMvc POST; asserts `400` returned for missing required fields; field names in the error response match analysis JSON field names |

#### ExpressionRule -> parameterized unit tests

| File | Content |
|---|---|
| `<PascalName>UtilTest.java` | `@ParameterizedTest` with `@MethodSource`; one row per entry in `testCases[]` from the analysis JSON - inputs directly from `testCases[n].inputs`, expected value from `testCases[n].expectedOutput`; annotate each row with `// baseline: PASS` or `// KNOWN BUG: baseline was FAILING in Appian - replicated intentionally (lift-and-shift); see <workspace>/appian/bugs-to-fix.md` based on `baselineTestResults[n].passed`; if `testCases[]` is empty, generate one happy-path and one null-input stub marked `// TODO: [migration] add real test values` |

#### ProcessModel -> service flow tests

| File | Content |
|---|---|
| `<PascalName>ProcessServiceTest.java` | One `@Test` per gateway condition found in `nodes[]`; mocks all collaborators; asserts that for each decision branch the correct downstream method is called; uses `// TODO: [migration]` where the SAIL condition could not be fully translated |
| `<feature>-process.e2e.spec.ts` | Playwright; one `test()` per happy path and one per gateway branch; navigates to the process start form, fills required inputs from `processVariables[]`, submits, asserts the process completes and the end state is correct |

#### Integration / ConnectedSystem -> HTTP client contract tests

| File | Content |
|---|---|
| `<PascalName>IntegrationServiceTest.java` | `MockRestServiceServer` (Spring Test); verifies the correct URL (from `endpointExpression`), HTTP method (from `httpMethod`), and that the response is mapped to the expected DTO shape |

#### WebApi -> MockMvc endpoint tests

| File | Content |
|---|---|
| `<PascalName>WebApiControllerTest.java` | `@WebMvcTest`; asserts that a request to `urlAlias` with the correct `httpMethod` returns HTTP `200`; response body shape asserted for any fields defined in the analysis JSON expression |

#### ConnectedSystem -> config smoke test

| File | Content |
|---|---|
| `<PascalName>ConnectedSystemConfigTest.java` | `@SpringBootTest @TestPropertySource`; instantiates the service and asserts no `NullPointerException`; verifies `${integration.<name>.baseUrl}` property is bound; does NOT make a remote call |

#### Group -> security access tests

| File | Content |
|---|---|
| `<PascalName>SecurityTest.java` | `@WebMvcTest`; one `@Test @WithMockUser(roles = {})` asserting a user WITHOUT the group role receives `403` on every protected endpoint; one `@Test @WithMockUser(roles = {"<ROLE>"})` asserting a user WITH the role receives `200` or `201` |

Angular counterpart: a spec for the shared role guard asserting that a user without a mapped role is redirected/denied and a user with the role is allowed.

#### Constant -> value smoke test

| File | Content |
|---|---|
| `<PascalName>ConstantTest.java` | One `@Test` asserting the constant field in the generated Java class equals the expected value from `value` in the analysis JSON; includes a `// Verify against Appian: <value>` comment for manual cross-check |

### E2E tests (Playwright)

For every Appian **site page** or **main interface** in the analysis JSON, generate one Playwright spec:

| File | Content |
|---|---|
| `<angularTarget>/e2e/<feature>.e2e.spec.ts` | One `test()` per critical user journey: load the page, interact with the primary action (for example submit a form, click a record row), assert the expected outcome; use `// TODO: [migration]` where the journey logic was not fully translatable |

Playwright runs first against the Angular app on mock data (before integration) and again against the full stack in the stage-07 integrate task.

### Behavior test principles

- **Tests import from where generated code will live** - Java tests reference `<basePackage>.<package>.<ClassName>`, Angular specs import from `src/app/<feature>/...`. Tests will fail to compile until the implementation exists; this is correct (red phase).
- **Appian test cases are ground truth** - every entry in `testCases[]` becomes one test with exact inputs and expected output. Do not paraphrase.
- **One behaviour per test** - do not combine unrelated assertions; split them.
- **Descriptive names** - Java: `should_returnEmptyList_when_noRecordsExist()`. Angular: `'should disable submit when required field is empty'`.
- **No implementation-detail assertions** - test inputs -> outputs and HTTP routes -> responses, not internal class structure.
- **Deterministic** - inject clocks and random sources, no sleeps, no order dependence, no shared mutable state, no logic or loops in tests (use parameterized tests for tables of cases).
- **No assertion-free tests, no `@Disabled` shortcuts** - a test that cannot fail is a defect (see `../gates.md`).
- **Mock only external boundaries** - do not mock the thing under test or types you own.
- **TODO stubs for untranslatable logic** - wherever `migrationHints.complexityNotes` flags logic that could not be specified, generate a `@Test @Disabled("TODO: [migration] ...")` stub (Angular: `xit()`) that documents the intended behavior.

> **Merge change:** Alina's rule "write `@Disabled` / `xit()` stubs where logic is unclear" conflicts with the library rule "no `@Disabled`" (Eduardo guardrail: no weakened gates). Resolution applied here: such stubs are permitted **only** for logic flagged in `complexityNotes` / unparsed SAIL, each carries a `TODO: [migration]` reason, each is counted and listed in the summary and in the stage report, and they never count towards coverage. Anything else must be a real failing test. A stub is a **pending marker, not a pass**: the owning task cannot be marked `done` and stage 09 fails while any `@Disabled`/`xit` stub remains, unless a human approves it as an exception recorded in the quality report (with a `Q-###`). The implementing role must replace the stub with a real test once the behaviour is specified.

### Generation steps

1. Read the analysis JSON, the contract files and `05-test-strategy/test-strategy.json`.
2. Extract `testCases[]` - the highest-fidelity behavioral specs; each becomes an exact test.
3. Generate test files for each applicable category above; do not skip files (write the permitted TODO stubs where logic is unclear).
4. For every entry in `migrationHints.complexityNotes`, add a corresponding stub test that names the expected behavior.
5. For every entry in `baselineTestResults[]` where `passed: false`, append to `<workspace>/appian/bugs-to-fix.md`: `- **<objectName>** / <testName>: <error>`. These failing baseline tests are replicated intentionally (lift-and-shift); they run normally and are expected to fail in the target app too.
6. Run the compile/test command once (`./gradlew test`, `.\gradlew.bat test` on Windows; the Angular test command) to confirm the suite is RED for the right reason (missing implementation, not a typo). Set the object RED in `progress.json` / `migration-status.md`.
7. Return a Markdown summary: files created, test count per file (specified vs TODO stubs), and the total count of tests derived from Appian test cases vs generated from field rules.

## Known bugs (lift-and-shift)

The new app must behave exactly like the original, including its bugs. A baseline test that was already failing in Appian is replicated and expected to fail in the target app; it is listed in `<workspace>/appian/bugs-to-fix.md` for the team to fix after the migration is verified. Never "fix" it inside the migration.

## Guiding principles

- **Red before green** - tests that do not compile yet are correct; the implementation makes them pass.
- **Behavior over structure** - test what the system must do, not which annotations or class names it uses.
- **Appian test cases are the spec** - replicate them exactly; do not reinterpret.
- **Shared fixtures over invented ones** - prefer `ssot/seed-data.json` once it exists so every test/e2e spec touching the same record type agrees on the same sample rows.
- **Test first, simple code** - keep tests small and focused; no speculative test frameworks or helper hierarchies.
- **No Appian access** - rely entirely on the analysis JSON, contract files and saved evidence.

## Guardrails that apply

See `../guardrails.md` and `../gates.md`.

- **Source read-only**: no Appian calls; fixtures come from saved, redacted evidence only.
- **Behaviour preservation / lift-and-shift**: Appian test cases are exact specs; baseline failures are replicated and recorded in `bugs-to-fix.md`, never fixed or hidden. Every intentional deviation goes to the deviations list.
- **Quality gates never bypassed**: no assertion-free tests, no `@Disabled`/`xit` outside the permitted TODO stubs, no coverage exclusions beyond the approved list, no lowered thresholds. Gate values come from config.
- **Scope discipline / no over-engineering**: test only what the object does; no speculative patterns or test infrastructure beyond the strategy.
- **Approval gates**: strategy mode never edits approved ADRs; it raises a change request to stage 04 instead.
- **No secrets/PII**: fixtures are redacted; no real credentials, tenant URLs or personal data in tests or `seed-data.json`.
- **Security controls are features**: authorization (403 without role) and input-validation (400) behaviours are tested, not skipped.
