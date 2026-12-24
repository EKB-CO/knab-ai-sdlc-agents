# Stage 03: Requirements (business-analyst; optional)

Template: [requirements](../../templates/artifacts/03-requirements.md). Output: `03-requirements/requirements.md`. Disabling this stage does not disable feature traceability; result may be `skipped` with no artifacts.

1. For each feature write `R-###`: "The system shall ... when ...", Given/When/Then criteria per business rule and error path, cited `F-###`, `origin: observed|inferred`. Never invent behaviour the code does not show.
2. Extract evidenced non-functional requirements (security, timeouts, paging limits, availability, auditing, retention, localisation, contract stability).
3. Capture constraints, assumptions and data requirements.
4. For ambiguous items propose an interpretation, mark `inferred`, and ask a human to confirm those with design or behavioural impact.
5. Build the `F -> R` table: every feature has a requirement; every requirement traces to a feature or to intake.

Do not choose technology or "modernise". Default priority: all must preserve behaviour.
