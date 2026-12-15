---
name: conv-appian-logic-to-spring
description: Kind knowledge for converting the logic of an Appian application (expression rules, constants, data types and stores, integrations, process models, web APIs, groups) to Spring Boot 3 with Flyway, a BPMN engine and Azure AD security - inventory from an export, web API contract and rule test cases as oracle, SAIL semantics, BPMN from process models, schema from data types. Load with conv-workflow for any appian-spring slice.
---

# Appian logic to Spring Boot (`appian-spring`)

Backend slice. Source: an Appian export (folder or ZIP of XML objects), optionally Appian MCP evidence and a recorded
web API session. Target: `conv-target-spring-gradle` plus a BPMN engine for process models. The matching UI is a separate
`appian-angular` slice that depends on this one's OpenAPI.

| Stage | What is specific | Where |
|---|---|---|
| discovery | objects from the export, SAIL, requirements, capability keys, risk flags | [inventory](references/inventory.md) |
| oracle | web API contract (HAR or live), rule test cases, BA requirement examples; limits for process models | [oracle](references/oracle.md) |
| decide | workflow engine, groups and security, integrations; `bpm.engine` is always reviewed by a person | [capabilities](references/capabilities.md) |
| plan | units: `entity module client service process controller security`; processes get a generated BPMN | [mapping rules](references/mapping-rules.md) |
| convert | schema from data types, BPMN from process models, beans from rules and steps | [schema](references/schema-from-datatypes.md), [process to BPMN](references/process-to-bpmn.md) |
| verify, quality | `RuleCasesTest` from the rule test cases, contract replay | [rule cases](references/rule-cases.md) |

## Rules of the kind

- **Appian is read-only evidence.** Work from the export and saved artifacts. Reach Appian only through an MCP server or
  browser the user configured, for evidence, and save what you read. Credentials stay in the user's configuration and
  environment, never in files.
- **Lift and shift.** Reproduce SAIL behaviour including quirks (list indexing, null handling, text comparison); list each
  quirk in `quirks.md`. Do not "fix" business logic during conversion.
- **Architecture choices are made by a person**: the workflow engine (`bpm.engine`), the Java service split, security
  group mapping, cut-over of running process instances, clearance to use customer material with a model. Record them as
  escalated decisions; stop at the decisions gate.
- Process models become **generated BPMN plus a bean you write**; structure comes from the export, logic from SAIL
  expressions inside the steps.
- Real exports vary: the layout assumed here (`META-INF/manifest.xml`, `application/*.xml`, `content/*.xml`) was modelled
  on Appian packages and must be re-checked against the real export. Read what is there and record differences in
  `inventory.md`.
- BA requirements (`requirements/<app>/REQ-*.yaml`: id, title, objects, examples, criteria, open questions) link to units
  and appear in the report's coverage.
