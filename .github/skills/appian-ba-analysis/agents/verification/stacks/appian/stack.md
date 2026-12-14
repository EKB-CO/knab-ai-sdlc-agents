# Stack plug-in: Appian

Loaded by the Verification Coordinator when the application under test is an Appian application. Everything that depends on the technology of the source lives here; the coordinator and the verifiers stay stack-neutral.

## Files

| File | Content |
|---|---|
| `coverage-matrix.json` | What each story type (A to D) must cover, per back-end section, with the level FULL, PARTIAL, GAP or NOT NEEDED. **Generated** by `tools/build_stack_matrix.py` from `docs/story-coverage-matrices.xlsx`, sheet "Appian (15 apps)". Do not edit by hand; regenerate when the workbook changes. |
| `stack.md` | This file: mandatory sections per story type, forbidden terms, how to read GAP cells, how to trace facts to source. |

## Mandatory sections per story type

Same as `docs/verification-agent-criteria.md`, check 1.1:

| Section | A | B | C | D |
|---|:---:|:---:|:---:|:---:|
| Epic, Role, Story statement, Trigger / entry point, Behavior | yes | yes | yes | yes |
| Service definition, Endpoint contract | yes | no | no | no |
| UI fidelity | yes | yes | yes | no |
| Rules and data, Conditions of satisfaction, Dependencies, Source objects, Open questions, Size | yes | yes | yes | yes |
| Legacy defects (Legacy Defects only; open Defect Candidates are in Open questions) | yes | yes | yes | yes |

## Reading GAP cells

Two cells are GAP for story type A: **API endpoints** and **service definition**. Appian has no explicit endpoint layer or service layer, so the story writer defines them (the Service definition and Endpoint contract sections of type A). A GAP is therefore not a defect of a story. The structure verifier checks that these two sections exist and are populated for every type A story, and reports the GAP once as a property of the stack.

**Note on PII (V3).** One note in `coverage-matrix.json` (the security section for type C) still reads "PII flags", because the workbook it is generated from says so. The V3 inventory carries no PII classification and stories do not guess one, so the verifier ignores that part of the note; correct the workbook when convenient and regenerate.

## Forbidden terms in a story body (check 4.3)

Everything except the Source objects and Open questions sections; those may name legacy products for traceability.

- **Products:** Appian, Salesforce, AWS, Azure, Google Cloud, SAP, Oracle, SharePoint, OpenAI.
- **Frameworks:** Spring, React, Angular, Vue, Django, Express, NestJS, Hibernate, JPA.
- **Languages:** Java, JavaScript, TypeScript, Python, C#, Go, Rust.
- **Implementation terms:** REST endpoint, HTTP call, SQL query, CSS class, API gateway, load balancer, container, microservice, Kafka, RabbitMQ, Redis, MongoDB, PostgreSQL, MySQL.
- **Appian-specific terms to flag in the story body:** SAIL, `a!` functions, `rule!`, `cons!`, process variable `pv!`, smart service, node names. A quoted label or status value from the source is allowed.

Severity per the criteria: High for products and frameworks, Medium for languages, Low for implementation terms. Appian-specific terms: Medium.

## Object type words used in the closing brackets

The type word of a bracket must equal the inventory object type mapped as follows: processModel = process model; interface = interface; expressionRule = expression rule; recordType = record type; cdt = CDT; dbTable = database table; integration = integration; connectedSystem = connected system; webApi = web API; constant = constant; group = group; site = site; document = document; folder = folder; plugin = plugin. Any other type is reported as an unmapped type word until the story coordinator's list is extended (and the object-type catalog is aligned).

## Tracing a fact to source

- Every inventory object has an entry in `work/sourceManifest.json` (keyed by uuid; the inventory no longer stores source paths) giving its raw source files (export XML and/or MCP response files, with sha256). Open those, not the inventory, when checking a literal.
- Where an export and the live interface disagree, the live interface wins for behavior; both values are in the inventory with provenance. A story that states the export-only value is a finding against the story.
- Export-only object types (connected systems, groups, data stores, CDTs) can only be checked against the export. Unreadable ones (HTTP 403) have a Known Issue (an Open Question, source "access denied"); a story that states a fact about them without citing its `KI-` code is a finding.
- A fact about the visual UI (layout, colors, exact text beyond the source) cannot be verified: the UI baseline is not captured. Do not fail a story for it.
