# Appian logic to Spring Boot (`appian-spring`)

Backend slice. Source: an Appian export (folder or ZIP of XML objects), optionally Appian MCP evidence and a recorded
web API session. Target: `<spring>/targets/spring/overview.md` plus a BPMN engine for process models. The matching UI is a separate
`appian-angular` slice that depends on this one's OpenAPI.

| Stage | What is specific | Where |
|---|---|---|
| discovery | objects from the export, SAIL, requirements, capability keys, risk flags | [inventory](inventory.md) |
| oracle | web API contract (HAR or live), rule test cases, BA requirement examples; limits for process models | [oracle](oracle.md) |
| decide | workflow engine, groups and security, integrations; process engine and group mapping come from the profile | [capabilities](capabilities.md) |
| plan | units: `entity module client service process controller security`; processes get a generated BPMN | [mapping rules](mapping-rules.md) |
| convert | schema from data types, BPMN from process models, beans from rules and steps | [schema](schema-from-datatypes.md), [process to BPMN](process-to-bpmn.md) |
| verify, quality | `RuleCasesTest` from the rule test cases, contract replay | [rule cases](rule-cases.md) |

## Rules of the kind

- **Appian is read-only evidence.** Work from the export and saved artifacts. Reach Appian only through an MCP server or
  browser the user configured, for evidence, and save what you read. Credentials stay in the user's configuration and
  environment, never in files.
- **Lift and shift.** Reproduce SAIL behaviour including quirks (list indexing, null handling, text comparison); list each
  quirk in `quirks.md`. Do not "fix" business logic during conversion.
- **Architecture choices are preset**: the process engine and the group mapping come from the profile's `architecture`
  block; needed but empty means `decide` is `blocked` (see `<skill>/stages/05-decide.md`). The Java service split gets a recorded
  default (one service per slice). Cut-over of running process instances and clearance to use customer material with a
  model are listed as open release risks in the report.
- Process models become **generated BPMN plus a bean you write**; structure comes from the export, logic from SAIL
  expressions inside the steps.
- Real exports vary: the layout assumed here (`META-INF/manifest.xml`, `application/*.xml`, `content/*.xml`) was modelled
  on Appian packages and must be re-checked against the real export. Read what is there and record differences in
  `inventory.md`.
- BA requirements (`requirements/<app>/REQ-*.yaml`: id, title, objects, examples, criteria, open questions) link to units
  and appear in the report's coverage.
