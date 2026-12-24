# Appian logic oracle

Three sources, each with a stated limit. Say which exist at the gate.

## 1. Web API contract (HTTP)

The Appian site is never started here. Use a HAR file of a real session and/or a live non-production recording:
`<skill>/references/external-recording.md` with `sources/appian-logic/external.yaml`. Result: `oracle/contract.json`
(see `<skill>/references/contract-compare.md`). Rules:

- Paths stay as given including `/suite/webapi/`. Status codes are chosen by the SAIL expression
  (`a!httpResponse(statusCode: ...)`); record every status the expression can produce, not just the happy path.
- The credential check (API key header and service account) is part of the contract: record a request without it.
- Writes only if the route is in `allow_writes`. Remote data cannot be reset.

## 2. Rule test cases

Each expression rule may carry test cases (inputs and expected result). Together with BA requirement examples that name
**exactly one** rule, they are the behavioural specification of the converted rule. Collect them into
`oracle/rule-cases.json` as rows: `rule`, `case`, `inputs`, `expected`, `source` (`testCase` or `REQ-id`). Examples that
name several rules or have inputs the rule does not declare are not mapped; list them as open questions.

## 3. Process models

There is no recorded oracle for running process instances. State that limit. Verify process models by structure
(`<spring>/sources/appian-logic/process-to-bpmn.md` validation), by the bean's unit tests derived from the step expressions, and by an integration
test that deploys the BPMN and starts an instance through the happy path and each gateway condition. Anything that
depends on in-flight instances is a cut-over question for the gates.

## Baseline and gate

The original has no runnable test suite here; baseline coverage is `n/a`. The oracle gate shows: contract source and
limits, status codes covered, rule cases (count and rules without any case), requirement coverage, open questions
(for example whether weights in a rule are final).
