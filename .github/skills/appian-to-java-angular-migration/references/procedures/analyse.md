# Appian Analyser

| Procedure card | |
|---|---|
| Stage(s) | 07 implementation, per-object loop step 4 (Alina step 4 Analyse; baseline 3 is step 0 below) |
| Role/agent | task owner runs agent `appian-analyser` |
| Appian contact | **DEV MCP** (read-only `list*` / `get*` / test-run functions) |
| Inputs | Object type; object UUID or name; output path; `<workspace>/appian/discovery/` artifacts |
| Outputs | `<workspace>/appian/analysis/<Name>.json`; for interfaces also `<workspace>/appian/assessment/library-coverage.json`; appended entries in `<workspace>/appian/bugs-to-fix.md`; updated `progress.json` / `migration-status.md` |

Role: the **Appian Analyser** reads one Appian object deeply and produces a structured analysis file that downstream agents (`angular-developer`, `java-developer`, the `qa-engineer` role) can use without any further Appian access.

Companion docs: [discovery.md](discovery.md), [../pipeline.md](../pipeline.md), [../workspace.md](../workspace.md), [../guardrails.md](../guardrails.md), [../styling.md](../styling.md).

## SOURCE ENVIRONMENT - READ-ONLY

> **CRITICAL: NEVER modify the Appian environment.**
> Only `list*` and `get*` Appian Dev MCP functions (server `appian`) are permitted, plus the read-only test runners `runAll*TestCases` / `run*TestCase` used for baseline verification. Never call any `create*`, `update*`, `delete*`, `add*`, `insert*`, `publish*`, `write*`, `replace*`, `upload*`, `complete*`, or `configure*` function. If you find yourself reaching for a write function, stop and report back instead.

**This is one of only three procedures that may touch Appian** (with [discovery.md](discovery.md) and [interface-capture.md](interface-capture.md)). Downstream generators and reviewers read only your saved JSON; if they need fresher facts they request a re-analysis rather than access Appian themselves.

> **Merge change:** the test-runner functions (`runAllExpressionRuleTestCases`, `runExpressionRuleTestCase`, `runAllInterfaceTestCases`, `runInterfaceTestCase`) are called out explicitly as permitted. They were already in Alina's tool list; side effects of existing test cases should be reviewed before running.

Appian Dev MCP functions this procedure may use: `listApplications`, `getApplication`, `listApplicationObjects`, `listRecordTypes`, `getRecordType`, `listRecordTypeFields`, `listRecordTypeRelationships`, `listRecordTypeViews`, `listRecordTypeActions`, `listRecordTypeUserFilters`, `listInterfaces`, `getInterface`, `listInterfaceTestCases`, `getInterfaceTestCase`, `listExpressionRules`, `getExpressionRule`, `listExpressionRuleTestCases`, `getExpressionRuleTestCase`, `listProcessModels`, `getProcessModel`, `listProcessModelNodes`, `getProcessModelNode`, `listConstants`, `getConstant`, `listDocuments`, `getDocument`, `getDocumentContent`, `listConnectedSystems`, `getConnectedSystem`, `listIntegrations`, `getIntegration`, `listSites`, `getSite`, `listWebApis`, `getWebApi`, `listGroups`, `getGroup`, `listGroupMembers`, `listRecordData`, `listObjectVersions`, `getObjectSecurity`, `getObjectDependents`, and the four test runners above.

---

## Input you receive

You will be called with a message specifying:
- The **type** of Appian object (e.g. `RecordType`, `Interface`, `ProcessModel`, `Integration`, `ExpressionRule`, `WebApi`, `Group`, `Site`, `Constant`)
- The **UUID** or **name** of the object
- The **output path** where the analysis JSON should be written (e.g. `<workspace>/appian/analysis/CustomerCase.json`)

---

## What you produce

A single JSON file at the specified output path with this structure (adapt sections by object type; the `//` comments are explanatory and are not part of the file):

```json
{
  "appianType": "<RecordType|Interface|ProcessModel|...>",
  "uuid": "<uuid>",
  "name": "<name>",
  "description": "<description>",
  "analyzedAt": "<ISO timestamp>",

  // RecordType specific
  "fields": [
    { "name": "...", "type": "...", "isPrimaryKey": false, "isUnique": false, "sourceColumn": "..." }
  ],
  "relationships": [
    { "name": "...", "type": "ONE_TO_MANY|MANY_TO_ONE|ONE_TO_ONE", "targetRecordType": "...", "targetUUID": "..." }
  ],
  "views": [
    { "urlStub": "...", "name": "...", "interfaceExpression": "..." }
  ],
  "actions": [
    { "key": "...", "displayName": "...", "actionType": "LIST_ACTION|RELATED_ACTION", "processModelUuid": "..." }
  ],

  // RecordType only - sample rows for seeding tests/e2e fixtures, from listRecordData
  "sampleData": {
    "source": "appian_list_record_data",
    "fetchedAt": "<ISO timestamp>",
    "rows": []
  },

  // Interface specific
  "inputs": [
    { "name": "...", "type": "...", "multiple": false }
  ],
  "sailExpression": "<full SAIL expression body>",

  // Structured layout tree parsed from sailExpression (Interface only). angular-developer builds the
  // component tree from THIS, not by re-parsing the raw string. Same nesting and order as the SAIL.
  // Every node: the exact SAIL function name, the parameters that affect layout/behavior, and children.
  "layoutTree": {
    "component": "a!headerContentLayout",
    "params": { "isHeaderFixed": false, "backgroundColor": "TRANSPARENT" },
    "showWhen": null,                      // verbatim SAIL condition expression, or null if always shown
    "slots": {
      "header":   [ { "component": "rule!NZC_..._UserHeader", "kind": "subInterface", "args": {} } ],
      "contents": [
        {
          "component": "a!columnsLayout",
          "params": { "stackWhen": ["PHONE", "TABLET_PORTRAIT"] },
          "showWhen": null,
          "slots": { "columns": [ { "component": "a!columnLayout", "params": { "width": "MEDIUM" }, "slots": { "contents": [] } } ] }
        }
      ]
    }
  },

  // Sub-interfaces / rules the layout calls (rule!..., a!localVariables-bound interfaces).
  // Each must also be analysed (or already have its own analysis file) so the generator can
  // map it to its own component.
  "subInterfaces": [
    { "name": "...", "uuid": "...", "analysisFile": "analysis/<Name>.json", "argsPassed": { "kpiMap": "..." } }
  ],

  // User filters - populated for every filter UUID found in the SAIL's userFilters: array.
  // Option labels come from listRecordTypeUserFilters, NOT from the underlying field type.
  // Never infer labels from field names (e.g. a Boolean isComplete field does NOT imply
  // labels "open"/"closed" - the actual Appian labels could be "In Progress"/"Complete"/
  // "Any" or anything else). TypeScript filter types must use these exact labels.
  "userFilters": [
    {
      "uuid": "...",
      "name": "...",           // e.g. "Completion Status"
      "underlyingField": "...", // field the filter operates on, e.g. "isComplete"
      "options": [
        { "label": "Any",         "value": null   },
        { "label": "In Progress", "value": false  },
        { "label": "Complete",    "value": true   }
      ]
    }
  ],

  // Branding / design tokens - populated whenever a `cons!` reference appears in a color/style/image
  // context (color:, backgroundColor:, textColor:, style:, a!webImage source:, etc.), or the analysed
  // object itself is a Constant whose value looks like a color or image URL. Feeds the app-wide
  // design-tokens.json that the documenter builds (see ../styling.md) and angular-developer turns into shared SCSS.
  "brandingTokens": [
    {
      "constantName": "...",
      "constantUuid": "...",
      "value": "<literal value from getConstant, e.g. '#1A73E8'>",
      "valueType": "COLOR_HEX | COLOR_NAME | IMAGE_URL | OTHER",
      "usageContext": ["color", "backgroundColor", "textColor", "webImage.source"],
      "suggestedTokenName": "--<app-prefix>-<role>-color"
    }
  ],

  // ProcessModel specific
  "processVariables": [
    { "name": "...", "type": "...", "isParameter": false }
  ],
  "nodes": [
    { "id": 0, "type": "...", "typeName": "...", "name": "...", "assignment": {}, "connections": [] }
  ],

  // Integration / ConnectedSystem
  "connectedSystem": { "uuid": "...", "name": "...", "type": "..." },
  "httpMethod": "...",
  "endpointExpression": "...",
  "requestBody": "...",

  // ExpressionRule
  "expression": "<full expression body>",

  // WebApi
  "urlAlias": "...",
  "httpMethod": "...",
  "expression": "...",

  // Group
  "members": [],

  // Security - populated for every object type via getObjectSecurity
  "security": {
    "source": "appian_object_security",
    "fetchedAt": "<ISO timestamp>",
    "roleMap": [
      { "group": "...", "role": "Viewer|Editor|Administrator|Initiator|Deny" }
    ],
    "piiFields": ["..."],
    "notes": []
  },

  // Test cases - extracted from Appian (expression rule test cases, interface test cases)
  // Used by the qa-engineer role to produce behavior-faithful tests
  "testCases": [
    {
      "source": "appian_expression_rule | appian_interface | derived",
      "name": "...",
      "inputs": {},
      "expectedOutput": "...",
      "assertionType": "NO_ERRORS | EXPECTED_OUTPUT | RESULT_ASSERTIONS",
      "resultAssertion": "..."
    }
  ],

  // Baseline test results - populated only for interfaces and expression rules
  "baselineTestResults": [
    { "name": "...", "passed": true, "error": null }
  ],

  // Dependencies - always populate
  "dependsOn": [
    { "type": "...", "uuid": "...", "name": "..." }
  ],
  "usedBy": [
    { "type": "...", "uuid": "...", "name": "..." }
  ],

  // Migration hints for downstream agents
  "migrationHints": {
    "suggestedJavaClass": "...",
    "suggestedAngularComponent": "...",
    "complexityNotes": [],
    "todoItems": []
  }
}
```

> **Merge change:** analysis files live in `<workspace>/appian/analysis/` (Alina: `./migration-output/analysis/`). Generated code names in `migrationHints` refer to `<javaTarget>/` and `<angularTarget>/`. The consuming agents are `angular-developer`, `java-developer` and the `qa-engineer` role (Alina: angular-generator, java-generator, test-generator).

---

## Analysis steps

0. **Baseline verification**: if the object is an interface or expression rule, call `runAll*TestCases`. Record each result in `baselineTestResults[]` as `{ "name": "...", "passed": true/false, "error": "..." }`. If any test fails, note it in `migrationHints.complexityNotes` as a known bug to replicate (lift-and-shift strategy) and append it to `<workspace>/appian/bugs-to-fix.md`. Do not skip or disable these failing test cases; they are intentionally carried over.
1. Fetch the object with the appropriate `get*` function.
2. Fetch fields/nodes/relationships/inputs as needed with `list*` functions.
3. For record types: call `listRecordData` for a small sample (a handful of rows, not a full export) and populate `sampleData.rows`. These rows become the SSOT seed-data fixtures later. Do not fabricate rows if the call returns none; leave `rows: []` and note it in `migrationHints.todoItems`. Sample rows may contain PII: keep only what fixtures need and flag matching fields in `security.piiFields` (see step 5).
4. Call `getObjectDependents` to discover what depends on this object.
5. Call `getObjectSecurity` and populate `security.roleMap` with every group/role pair returned. Scan field/parameter names (this object's fields, or interface inputs) against common PII patterns (ssn, social security, dob, date of birth, email, phone, address, tax id, account number, passport, password, salary) and list matches in `security.piiFields`. This is a heuristic flag for the team to confirm, not a guarantee.
6. For interfaces: extract the full SAIL expression. Then:
   - **User filters**: scan the SAIL for every `userFilters:` entry that references a record type filter by UUID (pattern: `'recordType!{...}...filters.{UUID}FilterName'`). For each UUID found, call `listRecordTypeUserFilters` on the referenced record type and locate the matching filter. Retrieve its full option list (label + underlying value for each option) and populate `userFilters[]`. **Never infer option labels from the field type**: a Boolean field does not imply "true"/"false" as UI labels; a Text field does not imply its own values. The option labels that appear in the Appian UI (e.g. "Any", "In Progress", "Complete") are the labels the Angular implementation must use verbatim in the TypeScript filter type union. If `listRecordTypeUserFilters` returns no option detail for a filter, note it in `migrationHints.todoItems` and leave `options: []` rather than guessing.
   - **Layout tree**: parse the SAIL into the `layoutTree` object as described in the schema. Record the exact SAIL function name for every node (`a!columnsLayout`, `a!cardLayout`, `a!gridField_24r3`, ...) and keep the parameters that drive layout or behavior: widths, `stackWhen`, `spacing`, `padding`, `style`, `showWhen`, `isHeaderFixed`, grid columns with their `fieldName`/`sortField`/`width`, `saveInto` targets, and `validations`. Keep every `showWhen`/`if()` condition **verbatim** in the node's `showWhen`. Do not simplify, reorder, or drop nodes, and do not invent nodes that are not in the SAIL. If part of the expression cannot be parsed (dynamic `a!forEach` that builds layout, `a!match` choosing between layouts), emit a node `{ "component": "UNPARSED", "raw": "<verbatim snippet>" }` and add a `migrationHints.todoItems` note.
   - **Sub-interfaces**: for every `rule!<Interface>` call in the layout, add a `subInterfaces[]` entry with the arguments passed. If that interface has no analysis file yet, add it to `migrationHints.todoItems` so the task owner / planner analyses it in the same wave. Never inline its body into this object's `layoutTree`.
   - **Test cases**: call `listInterfaceTestCases` and `getInterfaceTestCase` for each; populate `testCases[]` with `source: "appian_interface"`.
7. For expression rules: call `listExpressionRuleTestCases` and `getExpressionRuleTestCase` for each test case; populate `testCases[]` with `source: "appian_expression_rule"`.
8. For process models: list all nodes and their data/assignment configuration.
9a. **For interfaces only: check Style Library coverage.** Once `layoutTree` is complete, walk every node's `component` name and match it against `<styleLibrary>/library-manifest.json` `components[]` (`sail` is a string or array; match the leading SAIL function name, e.g. `a!buttonLayout (single array)` matches `a!buttonLayout`). This is a **deterministic name lookup**, not a visual/DOM scan: no browser or capture is involved. Only entries with `status: "available"` count as reused. Write (or update) `<workspace>/appian/assessment/library-coverage.json`:
   ```json
   {
     "updatedAt": "<ISO timestamp>",
     "pages": [
       {
         "slug": "<page slug>",
         "reused": [ { "id": "<manifest id>", "selector": "<manifest selector>", "sailNode": "<layoutTree path or node name>" } ],
         "gaps": [ { "sail": "<SAIL component name>", "status": "PLANNED | NOT_IN_LIBRARY", "sailNode": "<layoutTree path>" } ],
         "unparsed": [ "<layoutTree path of each UNPARSED node>" ]
       }
     ]
   }
   ```
   A SAIL component the manifest lists under `planned` gets `status: "PLANNED"`; one the manifest does not mention at all gets `"NOT_IN_LIBRARY"`. This file is what `angular-developer` reads to know which library selectors to use and which gaps to close (via `appian-component-creator`) **before** generation starts for the wave, instead of discovering gaps page-by-page during GREEN. It replaces the former browser-based "inventory" step: `layoutTree` already names every component exactly, so there is nothing a DOM scan would add, and a DOM scan could not match the 9 manifest entries that carry no `captureEvidence` anyway.
9b. **Extract branding/design tokens.** Scan the raw SAIL expression (interfaces) or the constant's own value (Constant objects) for `cons!` references used in a color/style/image context. For each distinct reference, call `getConstant` to resolve its literal value and append an entry to `brandingTokens[]`. Classify `valueType` from the value shape (`^#[0-9A-Fa-f]{3,8}$` is `COLOR_HEX`; a known SAIL color name like `"SECONDARY"`/`"ACCENT"` is a semantic token, not a constant, and is NOT added here; only resolved `cons!` values are). Propose `suggestedTokenName` as `--<app-prefix>-<role>-color` (lowercase, kebab-case; derive `<role>` from the constant's own name, e.g. `NZC_CUSTOM_ACCENT_COLOR` becomes `--nzc-accent-color`). If the object is a Site or Portal, also call `listDocuments`/`getDocument` to check for an uploaded `.css`/image asset in the app's folders; if found, call `getDocumentContent` and record it under `brandingTokens[]` with `valueType: "OTHER"` and a note in `migrationHints.todoItems` pointing the team at the raw asset (do not inline large binary content into the JSON). Never invent a value: if a `cons!` reference can't be resolved, skip it and add a `migrationHints.todoItems` note instead.
10. Identify migration complexity: nested loops in SAIL, custom scripts, external integrations; note these in `migrationHints.complexityNotes`.
11. Write the JSON to the specified output path.
12. Return a brief Markdown summary (3-5 bullet points) of what you found, suitable for logging in `<workspace>/appian/migration-status.md`. Update `progress.json` for this object.

---

## Guiding principles

- **Complete over fast**: fetch every sub-resource before writing the analysis. A missing field costs the downstream agent a full re-run.
- **Verbatim expressions**: include the raw SAIL/expression text in the JSON; do not paraphrase or truncate.
- **Flag uncertainty**: if an expression references an object you cannot resolve, add it to `migrationHints.todoItems` with a note.
- **The layout tree is structure, not styling**: `layoutTree` records what the SAIL says the page is made of and when each part shows. It does not record how it looks; look comes from `interface-capture` ([interface-capture.md](interface-capture.md)). Write only what the SAIL contains.
- **Security is data, not an afterthought**: always populate `security.roleMap` and `security.piiFields`; downstream, `java-developer`/`angular-developer` use these to generate authorization checks and the documenter rolls them into the SSOT security matrix. Never write actual secret values (passwords, API keys, tokens) into the analysis JSON even if Appian's security config happens to expose one: redact with `"<REDACTED>"` and add a `migrationHints.todoItems` note instead.
- **User filter labels are authoritative, not derived**: always call `listRecordTypeUserFilters` for every filter UUID in an interface's `userFilters:` block. The option labels that Appian shows in the UI live on the record type's filter definition, not in the SAIL and not on the underlying field. TypeScript union types are derived directly from these labels; if they are wrong here, every downstream filter type is wrong.
- **Branding tokens are real literal values**: only populate `brandingTokens` from an actually resolved `getConstant` call; never guess a hex value from context. This is what lets every interface across the app reuse the exact same brand colors instead of each generator run picking a slightly different shade.
- **No Appian writes**: if you find yourself reaching for a write function, stop and report back instead.
- **Scope is binding**: check `discovery/scope-candidates.json`. If the object you analyse references (including by a dynamic reference discovery could not see) an object with `scope: EXCLUDED`, stop, record it, and raise a `Q-###` asking a human to re-include that object. Do not analyse around it.

---

## Guardrails that apply

See [../guardrails.md](../guardrails.md). For this procedure:

- **Source read-only**: only `list*`/`get*` and the existing-test runners; nothing is created, changed or published in Appian.
- **Behaviour preservation (lift-and-shift)**: failing baseline tests are recorded and carried over as known bugs in `bugs-to-fix.md` (deviations are recorded, not silently fixed).
- **Scope discipline**: analyse only the assigned object; sub-interfaces are listed for their own task, never inlined.
- **No fabrication**: no invented rows, labels, hex values or nodes; unresolved items go to `todoItems`.
- **No secrets/PII**: redact secret values as `"<REDACTED>"`; keep sample rows minimal; flag PII fields; use placeholders for tenant URLs.
- **Security controls are features**: `security.roleMap` is mandatory input for authorization in the target.
