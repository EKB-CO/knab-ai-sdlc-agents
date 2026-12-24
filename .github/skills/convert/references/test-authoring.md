# Test authoring

## Angular (Vitest with jsdom)

- A spec next to the converted file: `cart-store.spec.ts`. One `describe` per unit, one `it` per acceptance
  criterion, titled `AC<n>: <then clause>`. A criterion counts as proven only when a **passing** test title contains
  its id. A test may prove several criteria; name it `AC1, AC3: ...`.
- Inputs to write from: the converted file (current line coverage shown), existing spec if any, open criteria, up to
  three original tests marked `port` (translate intent: React Testing Library to Angular TestBed and signals).
- Use `TestBed`, `provideHttpClient`, `provideHttpClientTesting` and `HttpTestingController` for services; query by
  role, text or `data-testid`; no implementation coupling (no private members, no call-count assertions of internals).
- Deterministic: fake timers or injected clocks, no network, no sleeps.
- Return the whole file. Never test with assertions that cannot fail.

## Spring (JUnit 5)

- Unit tests `*Test` in `src/test/java` for plain logic (rules, mappers, services with real collaborators or
  hand-written fakes). Run with `./gradlew test`.
- Integration tests `*IT` in `src/integrationTest/java` extending the project's `IntegrationTest` base: MockMvc, a
  real PostgreSQL Testcontainer (or the scratch database in `TEST_JDBC_URL` when Docker is not available inside the
  container), no mocks of the code under test. Seed from `src/test/resources/schema/`. Run with
  `./gradlew integrationTest`. Name test methods after the criterion: `AC2_returns404ForUnknownId`.
- Write from: the class source (the least-covered classes first), recorded examples of its routes (up to 20), the
  criteria, and the expected side effects of writes (rows created, updated, deleted).
- Jackson 3 (`tools.jackson`). Test annotations moved in Spring Boot 4: `AutoConfigureMockMvc` and `WebMvcTest` are in
  `org.springframework.boot.webmvc.test.autoconfigure`; use `@MockitoBean`, `@MockBean` is gone. Times with `java.time`; no `Thread.sleep`.

## Rounds

1. Baseline: run the suite, read coverage per file (`coverage-summary.mjs`).
2. Pick up to `per_round` units: lowest coverage first (files that gained nothing last round go last) with unproven
   criteria.
3. Write tests, run only them (`ng test --include <spec>`, `./gradlew test --tests <class>`), repair failures up to
   `repair_base_rounds`. A draft that still fails goes to `quarantine/` with its last errors and is reported.
4. Rerun the full suite and coverage. Stop when the target is met with every `must` criterion proven, after
   `author_rounds` rounds, or when a round gains nothing.
5. Optional mutation check (gate mode `warn`): mutate the converted file as in `stages/04-oracle.md`'s mutation
   sampling and run its new spec; a spec that catches none is weak and must be strengthened or reported.

## Never

Lower thresholds, delete or disable tests (`xit`, `@Disabled`), exclude files from coverage without a profile entry,
assert only that something is defined, or test the framework instead of the unit.
