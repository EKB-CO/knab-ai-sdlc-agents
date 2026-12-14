# Test and parity strategy

## 1. Principles
How equivalence to Appian behaviour is defined and the order of preference for evidence
(Appian baseline tests, approved runtime fixtures, captures, characterization tests).

## 2. Test pyramid per object type
| Object type | Unit | Integration | E2E (Playwright) | Visual verify | Notes |
|---|---|---|---|---|---|
| Interface | | | | PASS / PASS_WITH_GAPS / FAIL | |
| Record type | | | | | |
| Process model | | | | | |
| Expression rule | | | | | |
| Integration | | | | | |
| Web API | | | | | |

## 3. Tooling
| Level | Java | Angular |
|---|---|---|
| Unit | JUnit 5, AssertJ, Mockito | Jasmine/Karma or Jest |
| Integration (`*IT`) | Testcontainers / test slices | component + mock service |
| E2E | | Playwright |

## 4. Test data and fixtures
Synthetic data, seed data from approved samples (redacted), mock vs real database, contract stubs.

## 5. Feature test matrix
| Feature | Method | Levels | Key scenarios | Appian baseline tests |
|---|---|---|---|---|
| F-001 | | | | |

## 6. Risky semantics to test explicitly
| Area | Risk | Test approach |
|---|---|---|
| Null / empty handling | SAIL null vs Java null/Optional | |
| Dates and time zones | | |
| Decimals and rounding | | |
| Record-level security | | |
| Sorting / paging defaults | | |

## 7. Coverage policy
- Line coverage >= config `quality.minimumLineCoverage` for Java (JaCoCo) and Angular (Istanbul).
- Per-method CRAP <= config `quality.maximumMethodCrap`; Gradle- and Angular-compatible measurement approved at intake.
- Allowed exclusions with reason:
  | Class or package | Reason |
  |---|---|

## 8. Known baseline failures (lift-and-shift)
Link to `<workspace>/appian/bugs-to-fix.md` and how matching target tests are treated.

## 9. Testability findings for the architect
(None) or architecture change requests sent back to stage 04.

## 10. Gaps and risks
| Feature | Gap | Evidence used instead | Approved by |
|---|---|---|---|
