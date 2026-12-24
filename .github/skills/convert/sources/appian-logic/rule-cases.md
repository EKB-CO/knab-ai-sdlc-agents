# Rule cases to a generated JUnit test

Rule test cases and requirement examples are the specification of the converted rules. Turn them into one table-driven
test, written from the export (not from the converted code), so a wrong conversion fails a known test.

## Source rows

`oracle/rule-cases.json`: rule name, case name, inputs by input name, expected, source (`testCase` or `REQ-<id>`).
A requirement example is included only if its requirement names exactly one rule, its input keys are inputs of that
rule, and it has an `output`.

## Test `src/test/java/<package path>/rules/RuleCasesTest.java`

- One `@ParameterizedTest` per rule class (or one overall with the class in the row), `@MethodSource` rows built from
  `rule-cases.json`: display name `<rule>: <case name>`, arguments in the rule's input order, expected value.
- Argument types follow the Appian types: Integer to `int` or `long`, Decimal to `BigDecimal` from a string literal
  (`new BigDecimal("0.10")`), Text to `String`, Boolean to `boolean`, Date to `LocalDate`. Missing inputs are `null`.
- Compare `BigDecimal` with `isEqualByComparingTo` (scale-insensitive: Appian `1` equals `1.00`), others with `isEqualTo`.
- Rules that need beans (clock, repositories, integrations) use the Spring context in an `*IT` with the same rows;
  pure rules are plain unit tests with the real class and a fixed `Clock` where needed.
- Name the criterion: cases also satisfy acceptance criteria of the unit; tests titled `AC<n>: ...` may reuse rows.

Never edit expected values to match the converted code. A mismatch is a finding about the code or about the export, and
is raised.
