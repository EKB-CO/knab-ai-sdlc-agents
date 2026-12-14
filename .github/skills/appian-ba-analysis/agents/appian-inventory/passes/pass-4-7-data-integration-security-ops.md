# Passes 4-7: data, external interfaces, security, configuration

Read this file before Pass 4. Reference lookups by entry only (`docs/appian-reference/`).

## Pass 4: data

**Sources.** MCP first (read-only: record types and fields, data sources, database tables and columns, connected systems, integrations, group members, object security, object dependents); then export files; then out-of-package files (DB scripts, customization file). Set `source.origin` on each object. Where a fact exists only in an export, the more recent application wins and older-version specifics are kept and labelled legacy (`sourceRun.legacyNotes`). A fact that would need an MCP write or execute tool becomes a candidate issue (agent rule 13). Database tables and columns also come from MCP (`listDatabaseTables`, `listDatabaseTableColumns`) when MCP is a source; documents are metadata only (no content calls).

- Map **CDT ↔ data store entity ↔ DB table ↔ record type** in one table, field by field for persisted types.
- From the DB scripts: tables, columns, PK/FK, indexes, views, stored procedures, triggers, sequences/auto-increment, database-specific types (record the source database and type as found, no conversion).
- Flag: tables without CDTs (and the reverse); data kept only in process variables (**lost when processes are archived**: the default is 7 days after completion; archived data is not available to reports); JSON/text blobs; documents in Appian Document Management (record-managed documents are not deployed); reference/lookup and seed data; floating-point money fields (equivalence trap G). **The inventory does not classify personal data**: no PII flag on objects or fields; data classification is the client's decision.
- Record how each synced record type refreshes: automatic sync after writes through record or data store smart services; **no auto-sync** after stored procedures or Query Database.
- Data volume and history (row counts, active process instances) are needed for data migration. Get them from MCP if possible; otherwise raise a candidate issue (source `missing-property`).

## Pass 5: external interfaces and external dependencies

- For every integration, connected system, Web API, plugin, email (in/out) and file exchange (CSV export, object storage, SFTP) write **one `externalInterfaces` entry** (integrations are merged into this register, no separate `integrations` register): `locality` (`external`, `database` or `internal`), direction, counterpart, protocol, `auth`, data exchanged, trigger and frequency, **error handling and retries** (Call Integration has none), `envSpecific` (differs per environment), who calls it (`objectIds`), **modifies data or only queries**, `consumerKnown`.
- **Plugins:** name, key, version (`plugins.txt`), the functions/smart services/components used and where. Each needs a replacement decision by the Architect (not made here; no recommendation in the inventory).
- Hidden external dependencies: hard-coded URLs in constants/expressions/properties, external ML/AI endpoints, cloud services, SMTP, LDAP/SSO/SAML.
- The **import customization file**: list each active property by key pattern and object; record **where secrets sit and never their values**. Flag a secret that appears in plain text in a delivered file (security finding).
- One source of truth: the `externalInterfaces` register (the 3e draft from `inv_derive.py` and your Pass 5 entries are the same register). A missing contract, owner or auth detail of an external counterpart is a candidate issue (source `external-counterpart-unknown` or `missing-property`); the Portfolio Index later links the same counterpart across applications.

## Pass 6: security and access

- Matrix: **observed role (group) × action** (start process, view record, perform task, see page, edit config, admin). Personas come only from observed groups and roles; when no persona data exists in any source, use the generic `PER-USER` and `PER-SYSTEM` (see Pass 3) and one `securityMatrix` row per object-security level. Every row carries `enforcedBy` and a record-level `basis`.
- Object-level security (role maps, noting which object families do not inherit: process models and process model folders), record-level and field-level security, UI-level checks (`a!isUserMemberOfGroup`, site page `visibilityExpr`), task assignment and reassignment privilege, **run-as identity** of unattended nodes.
- **Runtime role changes** (Add/Remove Group Members, Change User Type, Modify User/Folder/Process Security): who can grant what.
- Authentication assumptions (SSO/SAML/LDAP, service accounts used by integrations, Web APIs, portals, event consumers).
- Flag anything that is not a plain group-to-action rule (expression-based checks, run-as, runtime role changes): the new system must reproduce it.

## Pass 7: configuration (operations now live in Pass 3d)

`pass7.json` holds the `configuration` register: environment-specific values (customization file keys, per-environment constants; secrets masked), what changes per environment and the deployment steps from the guides.

What earlier schemas kept as the `operations` register is now recorded as **execution patterns** (Pass 3d, kinds `timer`, `schedule`, `alert`, `notification`, `archiving`, `sla`, `export`, `audit`, `platform`), each with an `explanation` and an `evidence` quote:
- scheduled/timer processes and their schedules (often in constants), SLAs, deadlines, escalations;
- process alerts and notifications (to whom), emails and templates;
- process archiving/retention, document retention (knowledge center expiration), audit needs (process history used in reports);
- reporting/analytics consumers, exports (CSV/Excel with the 10,000-row ceiling), queries inside loops and missing paging as plain facts;
- **implicit platform behavior** that a new system will not give for free: activity chaining, task reassignment/escalation, process archiving, record sync, audit/history, paging in grids, file upload handling, document security.

If you meet one of these while writing Pass 7, add it to `pass3d.json` as an execution pattern; do not create a separate register.
