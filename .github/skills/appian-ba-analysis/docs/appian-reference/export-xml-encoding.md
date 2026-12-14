# How an Appian export encodes objects (observed in the ICP export)

**Source:** this is *observed*, not documented. It comes from the real ICP export (Appian **21.4.400.0**, exported 2022-02-08), read directly from the XML. The Appian docs don't describe this format (see section 8). Treat it as a field guide for the ICP export. Check it again against any other export, especially one from a different Appian version.

**Scope of the sample:** 1 application, 4 process models (33 nodes), 6 CDTs, 1 data store, 1 record type, 1 site, 5 groups, 2 connected systems and 63 files in `content/`. Counts below are for this sample only.

## 1. Delivery layout

In this package the delivery sits in `testing/ICP/export/src/` and the unzipped export package in `testing/ICP/export/app/`. The delivery is not the export itself. It contains the export ZIP plus out-of-package files (file names are verbatim, including the odd capital I in `SQL FIle.sql`):

| File in the delivery | What it is |
|---|---|
| `appian-intelligent-decision-maker-21.4.zip` | The Appian export package (below) |
| `SQL FIle.sql` | Database script (tables, FKs) |
| `Customization File.properties` | Import customization file |
| `Deployment Instructions.docx` | Deployment guide |

Inside the export ZIP:

| Folder / file | Content | ICP count |
|---|---|---|
| `META-INF/MANIFEST.MF` | `Created-On` and `Appian-Version` | 1 |
| `META-INF/export.log` | A `Success (84):` list of every exported object (`type  id  uuid  "name"`), followed by DEBUG lines | 84 objects |
| `META-INF/plugins.txt` | Three lines per plugin: key, name, version | 1 plugin (AWS S3 Bucket Management 1.0.0.6) |
| `application/` | The application object and its **associated objects** list (`globalIdMap`: type → uuids) | 1 |
| `content/` | Rules, interfaces, constants, integrations, documents, folders, reports | 63 files |
| `datatype/` | One `.xsd` per CDT, named `{urn:com:appian:types:NS}Name.xsd` URL-encoded | 6 |
| `dataStore/`, `recordType/`, `site/`, `connectedSystem/`, `group/` | One XML per object | 1, 1, 1, 2, 5 |
| `processModel/`, `processModelFolder/` | One XML per model (file name is the model UUID), one per folder | 4, 3 |

Not present in this export (but the agent file expects them in others): `webApi/`, `tempoReport/`, `translationSet/`, `groupType/`.

## 2. Common XML patterns

- Every object XML has a `*Haul` root (`contentHaul`, `groupHaul`, `processModelHaul`…) holding a `<versionUuid>`, the object itself, a `<roleMap>` (security) and a `<history>` of version UUIDs. Process models and data types carry `isPublished` / `Metadata` too.
- Process model XML uses a second namespace (`http://www.appian.com/ae/types/2009`) with prefixes such as `a:`.
- **Display names are stored per locale** (`<string-map><pair><locale lang="en" country="US"/><value>…`). Read the `en` value. An empty `sv` (Swedish) locale is present everywhere.
- Rule bodies and all expressions are stored as **text** in `<definition>` or `<expr>`.
- **Secrets:** the connected system's `authDetails` and the integrations' `<definition>` are empty in the XML, consistent with the docs saying secret values are not exported. Environment values must therefore come from the customization file.

## 3. How object types are told apart

| Object type | Folder → root tag | Discriminator |
|---|---|---|
| Interface | `content/` → `contentHaul/rule` | `<preferredEditor>interface</preferredEditor>` (13 in ICP) |
| Expression rule | `content/` → `contentHaul/rule` | `<preferredEditor>legacy</preferredEditor>` (8 in ICP). *Both are the same root tag, so use `preferredEditor`.* |
| Constant | `content/` → `constant` | has `<typedValue>` + `<isEnvironmentSpecific>` |
| Integration | `content/` → `outboundIntegration` | `<integrationType>` (`system.http` or a plugin key) and `<isWrite>` |
| Process report | `content/` → `report` | has `<reportData>` |
| Document | `content/` → `document` | binary content is a separate file (`.png`, `.jpg`, `.ico`) |
| Rule folder | `content/` → `rulesFolder` | |
| Document folder | `content/` → `folder` | |
| Knowledge center | `content/` → `communityKnowledgeCenter` | has `<expirationDays>` |
| CDT | `datatype/*.xsd` | XSD `complexType` with `appian.jpa` annotations |
| Data store | `dataStore/` → `dataStore` | `<dataSourceKey>`, `<autoUpdateSchema>`, `<entities>` |
| Record type | `recordType/` → `recordType` | `<source xsi:type="a:RecordsReplica">` = synced record type |
| Site | `site/` → `site` | pages with `<uiObject xsi:type="a:ContentFreeformRule\|a:RecordType">` |
| Connected system | `connectedSystem/` → `connectedSystem` | `<integrationType>` |
| Group | `group/` → `group` | `<groupTypeUuid>`, `<memberPolicy>`, `<viewingPolicy>` |
| Process model | `processModel/` → `process_model_port/pm` | nodes under `<nodes>` |
| Process model folder | `processModelFolder/` | |

Not in ICP, so no encoding observed: decisions, web APIs, translation sets, Tempo reports, group types, feeds, portals, AI objects.

## 4. Process model nodes

A node is `<node uuid=…>` under `<pm><nodes>`. **The node type is identified by two fields together:** `<icon id>` and the `<ac><local-id>` (activity class). The node's own name is just a label.

| Node type | `icon id` | `<ac><local-id>` | `<ac><name>` | ICP count |
|---|---|---|---|---|
| Start Event | 50 | `core.0` | Start Node | 4 |
| End Event | 51 | `core.1` | End Node | 5 |
| AND Gateway | 52 | `core.2` | AND | 1 |
| XOR Gateway | 58 | `core.4` | XOR | 5 |
| User Input Task | 21 | `internal.17` | User Input Task | 3 |
| Assign To Actor | 21 *(inside an `<assignee>`, not a node)* | `assignee-pool.101` | Assign To Actor | 1 |
| Script Task ("Unattended Multiple Questions") | 68 | `internal.16` | Unattended Multiple Questions | 5 |
| Call Integration | 202 | `internal3.integration` | Call Integration | 2 |
| Smart service: Write to Data Store Entity | 998 | `appian.system.smart-services.write-to-data-store` | Write to Data Store Entity | 6 |
| Smart service: Delete from Data Store Entities | 998 | `appian.system.smart-services.delete-from-data-store` | Delete from Data Store Entities | 1 |
| Smart service: Export Data Store Entity to CSV | 998 | `appian.system.smart-services.data-export-entity-csv2` | Export Data Store Entity to CSV | 1 |

How to read them:
- **Icon 998 is the generic "smart service" icon.** The real service is the `<local-id>`, so **`appian.system.smart-services.<slug>` is the smart service**. The slug is not always the node name (`data-export-entity-csv2`).
- **A Script Task is `internal.16`**, and its `<name>` in the file is "Unattended Multiple Questions", not "Script Task".
- **`<requires-user-interaction>` is `false` on all 3 User Input Tasks and `true` on every system node** (start, gateways, script, smart services, integrations). That is the opposite of what the name suggests, so don't use it to decide attended vs unattended. Use the `<assignments>` block and the `<local-id>`.
- Gateways are not distinguished by `icon` alone. 52 = AND and 58 = XOR here, but check `local-id`.
- Node types **not seen** in ICP (so no encoding to state): Timer, Rule, Receive Message and Send Message events (the timer in ICP lives inside an exception flow), OR and Complex gateways, Subprocess, and all other smart services.

### 4.1 Where the logic lives

| What | Where in the node XML |
|---|---|
| Node name | `<fname>` (per locale); also `<display>` |
| Lane | `<lane>N</lane>` = index into `<lanes>` of the model; `<overrideLaneAssignment>` |
| Outgoing flows | `<connections><connection><to>` = **`guiId` of the target node**; plus `<chained>` (activity chaining), `<overridesAssignment>`, `<synchronizeData>` |
| **XOR routing rules** | `<ac><acps>` → `acp name="rules"` → list of `acp name="rule"`, each with `acp name="expression"` (e.g. `=pv!isSubmit=true()`) and `acp name="node"` (target `guiId`); and `acp name="defaultNode"` = default target `guiId`. ICP's 5 XORs each have **one rule + a default**. |
| Node inputs | `<ac><custom-params><acp name=…><expr>` (`<assign-to-pv>` = write back to a variable) |
| **Node outputs (the logic of a Script Task)** | `<ac><output-exprs><el>target:expression</el>` e.g. `claimDetails.status:"Request Initiated"` or `claimDetails:AC!StoredValues` |
| Smart service parameters | `<ac><acps><acp name="DataStoreEntity"><expr>=#"_a-…"` |
| Assignee | `<assignments><assignee><type>5` + `<value><string>` = **group UUID** (`_e-…`); type `28` = an `assignee-pool.101` activity class. `<privilege>3` in all cases here |
| Attended vs unattended | `<assignments>` present = assigned task; `<run-as><performer id="0"/>` (every performer in the sample is id 0) |
| Task form | `<ac><form-map>` → `<uiExpressionForm><expression>` (a generated `a!formLayout` or a call to an interface `#"_a-…"(…)`) |
| Multiple instances (MNI) | `<multiple-instance>` (empty in all 33 nodes) |
| Escalations | `<escalations>` (empty in ICP) |
| **Exception flow / timer** | `<exception-flow>` → `<timer-trigger>` (`<schedule><interval><minutes>2`) + its own `<connection>`. ICP has one: the "Confirmation" task, with a 2-minute timer |
| End event trigger | `<event-producers>` → `<terminate-producer>` |
| Deadline | `<deadline><enabled>false` |
| **Start-event timer / schedule** | `<pre-triggers><timer-trigger>` on the Start node. `<schedule isRecurring="true">` plus `<recurrence><recurring-interval type="1"><daily>…</daily><timeExpr>` (the time of day, here a constant UUID) and `<timeZoneIdExpr>=pm!timezone`. ICP: the daily 03:00 export process |
| Timer position tells the kind | `pre-triggers` = start or pre-node trigger; `exception-flow` = exception timer; `escalations` = escalation (empty in ICP). Any other trigger element (`rule-trigger`, message trigger) is expected in the same holders but is not in ICP |

### 4.2 Process model level

| What | Where |
|---|---|
| Name, description | `pm/meta/name`, `pm/meta/desc` |
| Process variables | `pm/pvs/pv name=… ` with `<parameter>`, `<required>`, `<hidden>` and a typed `<value>` |
| Lanes | `pm/lanes/lane` with `<laneLabel>`. Models have 3 lanes (Claim Initiator, Pre-Auth Assessor, Final Auth Assessor) or 1 ("System") |
| Alerts | `pm/meta/pm-notification-settings` (`custom-settings`, `notify-initiator`, `notify-owner`, `recipients-exp`) |
| Archiving / deletion | `pm/meta/cleanup-action`, `auto-archive-delay`, `auto-delete-delay`. Values seen: `cleanup-action` 1 (1 model) and 2 (3 models); archive delay 3 days (3 models) and 7 (1); delete delay 0, 1 and 7. **The code-to-meaning mapping of `cleanup-action` is not documented** (open question for the Appian SME) |
| Time zone | `timeZoneId`, `useProcessInitiatorTimeZone` |
| Public events | `pm/isPublic` (false in the model checked) |
| Security | top-level `<roleMap><role name="ADMIN_OWNER\|EDITOR\|VIEWER\|MANAGER\|INITIATOR\|EXPLICIT_NONMEMBER">` with `<groups><groupUuid>` |
| Start form | `pm/form-map` |

## 5. Security encoding

Role names depend on the object family, so don't assume one scheme:

| Family | Role names in `<roleMap>` |
|---|---|
| Process model | `ADMIN_OWNER`, `EDITOR`, `VIEWER`, `MANAGER`, `INITIATOR`, `EXPLICIT_NONMEMBER` |
| Content and connected systems | `readers`, `authors`, `administrators`, `denyReaders`, `denyAuthors`, `denyAdministrators`, each with `inherit` and `allowForAll` attributes |
| Data store | `administrators`, `authors`, … `denyAdministrators` (same family) |

Members are `<groupUuid>` entries. Groups themselves are `_e-…` UUIDs; other objects are `_a-…`.

## 6. How references are written

| Syntax | Meaning | Count in ICP |
|---|---|---|
| `#"_a-<ns>_<n>"` | Reference to an object by UUID (constant, rule, entity, folder, document, process model…) | 77 |
| `#"SYSTEM_SYSRULES_<name>"` | Appian **system function or component** (e.g. `queryEntity_v1`, `formLayout_v1`, `boxLayout`). Versioned names end in `_vN` | 359 |
| `#"urn:appian:function:v1:a:<name>?okey=a!<name>"` | `a!` function stored as a URN (e.g. `a!isUserMemberOfGroup`) | 10 |
| `'type!{urn:com:appian:types:ICP}Name'` | CDT type reference | 10 |
| `#"urn:appian:record-type:v1:<guid>"` | Record type reference | 3 |
| `#"urn:appian:record-field:v1:<recordTypeGuid>/<fieldGuid>"` | Record field reference | 79 |
| `_e-<ns>_<n>` | Group UUID | 69 |
| bare GUID | Process model, record type, site, entity and UI-object UUIDs | 300 |
| `pv! / ac! / ri! / tp! / pp!` | Process variable, activity class parameter, rule input, task property, process property | 166 |
| `rule! / cons!` | Only 2 uses: **the export stores references to rules and constants as UUIDs, not as `rule!Name` / `cons!Name`**, so every UUID must be resolved to a name | 2 |

Practical consequences:
1. Build a **UUID → name index of the whole export first** (names are in each object's `<name>`).
2. **SAIL components appear as `SYSTEM_SYSRULES_*`**, while newer `a!` components appear as `a!` in the text (both appear in ICP). Map them with [sail-components.md](sail-components.md).
3. An `_a-…` UUID that is not in the export is an **external reference** (another application, or a system object): list it in `unresolvedReferences`.

## 7. Other encodings worth knowing

- **CDT (`.xsd`):** table and column mapping is in `appian.jpa` annotations: `@Table(name="…")`, `@Id @GeneratedValue @Column(name="ID", nullable=false, unique=true, columnDefinition="INT")`. The `Metadata/versionUuid/history` block is the version history. The description is in `xsd:documentation`.
- **Constant:** `typedValue/type/name` is the data type (`string`, `time`, `Group`, `Group?list`, `Text?list`, `CollaborationDocument`, `CollaborationFolder`, `DataStoreEntity`, `ProcessModel`, `RecordType2`), and `<value>` is the literal or an object UUID. Of 23 constants, **only 1 is environment specific** (a `string`). In ICP, constants are mostly object pointers.
- **Integration:** `integrationType` = `system.http` (HTTP) or `plugin.[com.appian.ps.aws.s3.cst].[AWSS3ConnectedSystemTemplate].[AWSS3UploadFileIntegrationTemplate].WRITE@2` (plugin-based); `isWrite` = "modifies data".
- **Data store:** `dataSourceKey` (`jdbc/Appian`), `autoUpdateSchema`, and one `<entity>` per CDT (`type` = `{urn:com:appian:types:ICP}Name`).
- **Site:** each page has `staticName`, `urlStub`, `uiObject` (type + UUID), `iconId` and a **`visibilityExpr`**, which is where group checks such as `a!isUserMemberOfGroup(loggedInUser(), <group>)` hide pages.
- **Constants that point at objects:** a constant of type `DataStoreEntity` (and Group, folder, document, process model) keeps its target in an **attribute**, e.g. `<value a:id="<entityUuid>@<dataStoreUuid>"/>`, not as text. Resolve the target through the data store's `<entities>` (entity UUID → name). Nodes then reference the entity through the **constant's** UUID (`=#"_a-…"`), so a write node names the constant, not the entity.
- **Delete node parameter:** the delete smart service stores its entity in `acp name="DataToDelete"` (`={entity:#"_a-…",identifiers:…}`), the write node in `acp name="DataStoreEntity"`.
- **Record views reference interfaces:** a record type's detail view and list expressions call interfaces by UUID (`<detailView … #"_a-…"(…)`), so a record type is an **upstream** of those interfaces. Look for it when you decide whether an interface is an orphan.
- **Commented-out code is stored inside `<definition>`** between `/* … */`. A text search finds it, so candidate finders must flag matches inside comments (ICP has two commented-out loops and one commented-out export call).
- **Application:** `application/` lists all associated objects by type in `globalIdMap`, and has `<prefix>` (empty here).
- **export.log:** the first section `Success (84):` lists every object. Compare it to a file scan (Pass 0 reconciliation); content folders and documents may be counted differently.

## 8. The import customization file in the ICP delivery

`Customization File.properties` is the Appian-generated template. Of everything in it, **only 3 properties are uncommented** (all the instruction lines start with `##`):

| Property key pattern | Object | Value state |
|---|---|---|
| `content.<constant uuid>.VALUE` | Constant `ICP_AWS_URL` (Text), the one environment-specific constant | set (60 characters) |
| `connectedSystem.<uuid>.accessKeyId` | Connected system `ICP_AWS_S3_Connection` | **set (20 characters), in plain text** |
| `connectedSystem.<uuid>.secretAccessKey` | Same connected system | **empty** |

*Findings:*
- **A credential-like value is stored in plain text** in the delivered file (the access key ID). I did not copy the value here. Record it under "secret locations" with `***MASKED***`, and ask the Security owner whether it is a live credential.
- **The secret half is empty**, so the S3 connection cannot work from this file alone: the target environment needs its own secret.
- This matches the docs: environment-specific constants are the only constants that appear, and connected-system secrets are blank in the export and must be added manually.
- Property key patterns are the ones in section 9. The key names use the object's UUID, so resolve them with the UUID → name index.

## 9. What the Appian docs say about packaging

Source: the deployment pages below, read 2026-11-19. **The docs do not document the package ZIP's folder layout, the export log, or any manifest of the application ZIP.** Everything in sections 1–8 above about those comes from the ICP export, not from the docs. Evidence: `_raw/objects-3-workflow-org-other.md` (Part B).

| Topic | What the docs state | Source |
|---|---|---|
| Package | "A package is a collection of Appian application changes that you can deploy to another environment." Each object is exported to **one XML file**, and Appian bundles the XML files into a ZIP. "Information about related objects is preserved across the deployments. In most cases, the related objects themselves are not automatically exported." Object identity in the target is by **UUID**: versioned types get a new version, non-versioned types are overwritten. Three deployment types: direct, manual and external (deployment APIs). Package types: applications, database scripts and plug-ins, Admin Console settings. | [Deploy_to_Target_Environments](https://docs.appian.com/suite/help/26.10/Deploy_to_Target_Environments.html) |
| Manual export | An application export "includes application configurations and all associated objects". **A package export does not include database scripts or plug-ins** that were added to the package. Several packages go into a single ZIP. Exports are deleted after 30 days (configurable). Environment-specific Admin Console settings, "such as API keys or certificates", cannot be deployed. "Download Export Log" gives "a record of the export" (contents not described). Import must be inspected first; "you can't undo an import". | [manual-deployment](https://docs.appian.com/suite/help/26.10/manual-deployment.html) |
| Import customization file | "An import customization file allows you to change or configure the values of certain objects or settings during manual import, direct deployment, or external deployment." It sets "values that vary between environments or that are not exported for security reasons, such as passwords." Format: `.properties`; lines starting `#` are ignored and `##` marks instructions; an uncommented key with no value sets null. **One file per deployment**, even for several packages. Customizable: Admin Console settings, environment-specific constants, integrations, connected systems, AWS model provider credentials, event consumers, robotic task credentials. Sensitive values are blank in the template and "You'll need to add sensitive and environment-specific data manually." **Whether secrets inside the file are masked or encrypted: not stated** (the page's examples show plain text). | [Managing_Import_Customization_Files](https://docs.appian.com/suite/help/26.10/Managing_Import_Customization_Files.html) |
| Property key patterns | `content.<id>.VALUE` (constant); `content.<uuid>.username/.password` (integration); `connectedSystem.<id>.baseUrl/.username/.password`; `dataSource.<uuid>.USERNAME/PASSWORD/TYPE/CONNECTION_STRING`; `thirdPartyCredentials.<uuid>.username/.password`; `aiModelProvider.AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY/AWS_REGION`; `roboticTaskDesignObject.<uuid>.credential.<id>.username/.password`; `recordType.<UUID>.forceSync=true`, `.postDeploymentSync=true`; `importSetting.FORCE_UPDATE=true`, `updateSqlReferenceNames=true`; `report/dashboard/businessProcess.<UUID>.forceOverrideProtection=true`. Appian applies a property only if the package contains the related object. | same page |
| Database scripts | "You can modify the data sources in your target environment during deployment by deploying database scripts alongside your application objects." Types `.sql` or `.ddl`. **Manual deployments require running the scripts yourself against the data source.** Limits: 20 MB per script, 100 MB per package. A scripts ZIP holds the scripts and a **`script-order.xml`** manifest (execution order, data source, package metadata), which Appian "does not support or recommend modifying". If scripts affect a synced record type, force a full sync through the customization file. | [managing-database-scripts-for-deployment](https://docs.appian.com/suite/help/26.10/managing-database-scripts-for-deployment.html) |
| Plug-ins | "Plug-ins are maintained at the environment level, rather than the application level, which means a plug-in's affiliation with an application is dependent on objects within the application referencing the plug-ins." They are **not included like objects** and do not show up in missing-precedents analysis. Admin Console lists name, version, category and modules (component, connected system, function, smart service, data type, servlet), taken from the plug-in manifest file. How plug-ins are listed inside a package ZIP: not stated. | [prepare-deployment-packages](https://docs.appian.com/suite/help/26.10/prepare-deployment-packages.html) · [admin-plug-ins](https://docs.appian.com/suite/help/26.10/admin-plug-ins.html) |

**Not found in the docs** (so rely on the observed ICP export, section 1): ZIP folder layout, contents of the export log, a manifest for the application ZIP, masking of secrets in the properties file.

*Inventory consequences:*
- Out-of-package artifacts to inventory in Pass 0: the `.properties` file (record **where** secrets sit, not their values), DB scripts, plug-in list, deployment guide.
- Docs say a manual package export excludes plug-ins and database scripts, which is why ICP delivers `SQL FIle.sql` and `plugins.txt` separately.
