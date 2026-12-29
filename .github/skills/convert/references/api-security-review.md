# API and security review (backends)

Outputs: `review/api-inventory.json`, `review/api-review.md`.

## 1. Inventory of both sides

List every endpoint of the **source** (Node, .NET or Appian web APIs) and of the **converted Spring** app: method,
full path, handler, guards (middleware, filters, attributes, security config), request and response types, status codes
it can send, and every SQL statement it runs (table, operation, columns). Read the source and the target code; for the
target, `springdoc` or the running app's OpenAPI can help when available. Mark each endpoint `both`, `source-only`
(missing in target) or `target-only` (added).

## 2. Deterministic checks (always run, before any opinion)

- Mutating endpoint (POST, PUT, PATCH, DELETE) without a guard.
- A guard of the source that the conversion dropped.
- Endpoints missing or added in the target. The source side must equal the `endpoint` items of `ledger.json`.
- Request bodies without `@Valid`, and handlers that hide an unexpected error without logging it.
- SQL built from string interpolation or concatenation (injection risk).
- `UPDATE` or `DELETE` without `WHERE`.
- `SELECT *` where specific columns are needed; sensitive columns (password, token, secret, ssn, iban) selected or
  returned.
- Destructive migrations (drop, truncate) in the Flyway or SQL files.
- Secrets in code, configuration or test files.

## 3. Explanations and findings

For each endpoint write one or two sentences of what it does and, for each SQL statement, what it does and its risk.
Findings: severity (`critical`, `high`, `medium`, `low`, `info`), category, title, detail, a proposed fix, the SQL index
if relevant. At most three findings per endpoint. Findings may raise a deterministic check's risk, never lower it.
Unknown endpoint ids or SQL indexes are dropped.

## 4. Escalation

Critical and high findings become escalated decisions in `review/escalations.md`: fix before release or accept the
risk. They go to the final gate. Gate `gates.api_review` is `warn` by default.

## Limits to state

SQL captured from the source is read statically unless a statement log was recorded while the contract ran. Say which.
