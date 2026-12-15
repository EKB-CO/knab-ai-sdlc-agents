---
name: conv-appian-ui-to-angular
description: Kind knowledge for converting the UI of an Appian application (SAIL interfaces, sites, record views, task forms) to Angular standalone components that call only the converted Spring OpenAPI - inventory, suite manifest oracle, mapping rules, capability catalog and upstream linking. Load with conv-workflow for any appian-angular slice.
---

# Appian UI to Angular (`appian-angular`)

Frontend slice that depends on an approved `appian-spring` slice (`run.json` `upstream`). Target: `conv-target-angular`.

| Stage | What is specific | Where |
|---|---|---|
| discovery | sites, pages, interfaces, task forms (from process user tasks), SAIL features | [inventory](references/inventory.md) |
| oracle | suite manifest from the inventory; optional live capture after sign-in; screen recordings | [oracle](references/oracle.md) |
| decide | component library, grid, form, dialog, group guards; `ui.component-library` and `security.groups` always reviewed | [capabilities](references/capabilities.md) |
| scaffold | Angular app plus the typed client generated from the upstream OpenAPI | [upstream](references/upstream.md) |
| plan, convert | units `interface page task-form record-view routing`; rules attached by features | [mapping rules](references/mapping-rules.md) |
| verify | converted app may call only endpoints that exist in the Java OpenAPI | [upstream](references/upstream.md), `conv-verify-triage` |

## Rules of the kind

- **Appian is read-only evidence.** Work from the export and saved artifacts; live Appian (non-production) is reached only
  for evidence, with credentials from the user's environment, never in files.
- Keep behaviour identical to the Appian interface: same labels, same required fields, same validation messages, same
  buttons and their actions. Do not invent API paths; use the typed client.
- Do not re-implement expression rules in the browser when a Java endpoint exists for them.
- The upstream slice must be approved (final gate) before this slice starts the scaffold stage; discovery and the
  oracle manifest can run earlier.
- Optional pairing: when the project has the Knab Appian Style Library and the `appian-style-library` skill is installed
  (from the `knab-ai-sdlc-agents` library), the component library decision may choose it; the decision is always made
  by a person.
