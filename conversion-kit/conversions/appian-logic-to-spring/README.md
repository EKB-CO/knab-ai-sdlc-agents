# Appian logic to Spring Boot

Converts the logic of an Appian application (expression rules, constants, data types and stores, integrations, process
models, web APIs, groups) to Spring Boot 4 on Java 21: Flyway schema, rule beans, BPMN plus delegates, REST controllers
with the Appian paths, Azure AD security. Kind `appian-spring`, source `sources/appian-logic/` and target
`targets/spring/`, both in the `java-spring-conversion` skill.

## Prerequisites

- The Appian export (folder or ZIP) in the repository or a path you give. Optional BA requirements in
  `requirements/<app>/REQ-*.yaml`.
- For the web API contract: a HAR recording and/or a non-production site with credentials in your environment.
  Appian is never started by the workflow.
- Optional: the Appian development MCP server for evidence (configured by you; credentials stay in your configuration).
- Scratch PostgreSQL from `conversion-kit/docker/compose.scratch.yaml`.

## Example

```text
Use conv-lead to start a conversion slice: the KYC periodic review objects of export/ (Appian logic) to Spring Boot.
Contract from recordings/webapi.har. Run continuously until done or blocked. Do not commit or push.
```

Expect the decisions gate to open almost always: the workflow engine, security group mapping and service split are
architecture decisions, and the workflow stops until you decide.

## What you get

`services/<app>-java/` with entities and Flyway `V1`, constants bean, rule classes, client components, BPMN files and
their beans, controllers under `/suite/webapi/...`, task API, security configuration, a table-driven `RuleCasesTest`,
the contract replay and the report with requirement coverage.

## Limits

No recorded oracle exists for running process instances; process models are verified by structure and integration
tests. SAIL functions without a mapping are open questions. Real exports can differ from the layout the kit assumes.
Cut-over of in-flight instances is a decision for the gates, not part of the code.
