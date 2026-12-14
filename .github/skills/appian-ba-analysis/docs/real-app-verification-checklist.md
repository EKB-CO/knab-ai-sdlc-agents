> **Schema 3.0 (updated 2026-12-11).** The inventory agent uses this checklist at the start of the first run on a real application (rule 17). It checks the source and the environment, not the stories: the story checks of the verification agents are in `docs/verification-agent-criteria.md`, a separate list. The inventory has no PII, assessment or scope fields; do not add any while working through these items.

# Real-application verification checklist

## 1. What this is and who it is for

The inventory agent, its scripts and the Appian dictionary were built and tested on **community sample applications** (demo apps), because no real bank application was available. A demo is not a production application. Some of what we observed may be a property of the demo (its permissions, its quick-built design, its site), not of Appian or of the MCP interface.

This checklist lists **18 things that must be checked explicitly on the first real application**. For each one it says what it is, what the demo showed, why the real application may differ, exactly how to check, and **what to adjust in our tools if the result is different**. You do not need prior knowledge of the agent: read section 2 (terms), section 3 (procedure), then work through section 5.

Use: once at the start of the first run on each real application, and again whenever the Appian site, its plugin version or the access account changes.

## 2. Terms used below

| Term | Meaning |
|---|---|
| **Inventory agent** | The AI agent in `agents/appian-inventory/appian-inventory.agent.md` that produces `inventory.json`, a report and a workbook for one Appian application. |
| **MCP / plugin** | The interface through which the agent reads an Appian site: a plugin installed on the Appian site and a small server that exposes it as tools (`get...`, `list...`). Read-only here. |
| **Capture** | The raw answers of the plugin saved to disk (the evidence). Made by `tools/mcp_fetch.py`. Never edited. |
| **Extract** | The reduced version of the capture that the agent reads, made by `tools/inv_mcp_reduce.py` and `tools/inv_mcp_normalize.py` (`parsed.json`). |
| **Gap** | A fact the interface could not give (for example because of access rights). A gap is recorded as `UNKNOWN` plus an **open question** with an owner; it is never read as "nothing there". |
| **Open question** | A candidate issue of type Open Question in `inventory.json` (`candidateIssues`, temporary id `Q-xxx`) with a question, why it matters, an owner and a blocking flag; the registry import gives it its `KI-` code. |
| **Object** | One Appian design object: interface, expression rule, constant, process model, record type, integration, site, and so on. |
| **Process model** | An Appian workflow. **Record action**: a button on a record type that starts a process model or opens an interface. |
| **Designer** | The Appian design environment, where a person can open an object and see exactly what it contains. |
| **Export** | A ZIP file with an application's objects, taken from Appian. It is a second source next to the MCP. |
| **Locale** | A language/region variant (for example `en_US`, `de`). Names and labels in Appian can hold text for up to 19 locales. |
| **Service account** | A technical Appian user with read rights, used instead of a personal account. |
| **Checks record** | The place where you write the outcome of each item: `testing/<APP>/work/run.json`, key `realAppChecks`. |

## 3. Procedure

1. **Prepare.** Make sure the application folder `testing/<APP>/` exists and that the person who signs in to Appian has the agreed read-only account (item 13).
2. **Capture a small first batch** (about 40 objects of mixed types) with `tools/mcp_fetch.py`, then run `inv_mcp_reduce.py` and `inv_mcp_normalize.py` (see `tools/README.md`, "Script fetch and reduce").
3. **Go through section 5 item by item.** Each item names where to look. Many need only a look at one file (`fetch-log.json`, `reduce-report.json`, `parsed.json` field `mcpGaps`, or a response saved in the capture).
4. **Write the outcome** for each item in the checks record, in this form:
   ```json
   "realAppChecks": [
     {"item": 4, "result": "confirmed|different|not-checkable",
      "observed": "what you saw, in one or two sentences",
      "evidence": "file or call that shows it",
      "action": "what was changed or which question was opened"}
   ]
   ```
   `confirmed` = same as the demo; `different` = the real app behaves otherwise; `not-checkable` = the access or the data to check it is missing (say what is missing).
5. **Raise a candidate issue (Open Question)** in `candidateIssues` for every `different` or `not-checkable` item that could change scope, test basis or security (the owner is given in each item).
6. **Fine-tune.** For each `different` item, make the adjustment named under "If different" in section 5, then re-run the first batch and the check before capturing the whole application.
7. **Only then run the full capture.**

## 4. Overview

| # | Topic | Type | Owner |
|---|---|---|---|
| 1 | Significant languages | Customer decision | BusinessOwner |
| 2 | Object security readable | Demo access rights | Security |
| 3 | Object list complete | Demo / shared objects | AppianSME |
| 4 | Groups, group members, connected systems | Demo access rights | Security |
| 5 | Process models that fail to load | Plugin version / demo design | AppianSME |
| 6 | Suspected defects in logic | Demo design / serialization | AppianSME |
| 7 | Object type coverage and limits | Real-app size | AppianSME |
| 8 | Secrets in clear text | **Security** | Security |
| 9 | Who starts a process, timers | MCP limit | AppianSME |
| 10 | Record type sync and data source | MCP limit | Architect |
| 11 | Platform version | MCP limit | AppianSME |
| 12 | Plugin version | Environment | AppianSME |
| 13 | Authentication and access path | Environment / security | Security |
| 14 | Confidentiality of the capture | Security | Security |
| 15 | Runtime data | Data protection | BusinessOwner |
| 16 | Reduce step is lossless | Tool proof | Architect |
| 17 | Cost and size | Tool tuning | Architect |
| 18 | Response shapes vs documentation | Plugin version | AppianSME |

## 5. The items

### 1. Significant languages
- **What it is.** Names and labels in Appian can carry text per language. If the bank's application is used in several languages, each language is part of the UI that must be reproduced, and of the test basis.
- **Demo showed.** Each name has 19 slots; in the sample only English had text, apart from two platform default names.
- **Why a real app may differ.** A bank may run several languages, with real translations.
- **How to check.** (a) Ask the customer which languages are in use and which are mandatory. (b) Open `reduce-report.json` in the capture folder: `localesWithText` lists every language that holds text anywhere, `localesAlwaysEmpty` lists the unused ones. (c) Check the application's translation sets. (d) Compare (a) with (b).
- **If different.** Record the customer's list in `sourceRun` and as a decision. If a language holds text but is not on the list, open a question. The reduce step already keeps every non-empty language; if you see a language lost, stop and report it (item 16).
- **Owner.** BusinessOwner.

### 2. Object security readable
- **What it is.** For each object Appian stores who may view, edit or administer it. The agent needs this for the security matrix and personas.
- **Demo showed.** `getObjectSecurity` returned roles with empty group lists for every object (even for a folder that does not inherit security) and failed with HTTP 500 on a process model. So an empty answer did not mean "unrestricted".
- **Why a real app may differ.** The demo account's rights. A real account may be an administrator.
- **How to check.** Call `getObjectSecurity` on five objects of different types (record type, interface, process model, constant, folder). Compare with the record-level security rules shown by `getRecordType`: if the record type lists groups there but `getObjectSecurity` is empty, the call is not reliable for that account.
- **If different.** If the answers are populated and consistent, let Pass 6 use them and drop the gap. If still empty or failing, keep the gap rule: security matrix and persona groups stay empty, an open question (owner Security) asks for an account with rights or an export, and `sourceRun.limitations` says so.
- **Owner.** Security.

### 3. Object list complete
- **What it is.** `listApplicationObjects` returns the objects of an application. The agent uses it as the expected scope.
- **Demo showed.** Record actions pointed to four process models that were not in the list, and some objects were also content of two other applications.
- **Why a real app may differ.** Real applications share objects with many others; lists may also be limited by rights.
- **How to check.** After the first batch, open `parsed.json` and read `unresolvedUuids` and `edgesOutOfSlice`: these are references to objects that were not in the captured set. For each, find the owning application (`getObjectDependents` shows applications that hold an object). Count: referenced but not listed.
- **If different (more missing objects).** Mark scope accordingly: shared objects are **external dependencies** of the in-scope application, not silently skipped. Open a question for each missing object that carries logic. Plan an export or admin cross-check to prove completeness.
- **Owner.** AppianSME.

### 4. Groups, group members, connected systems
- **What it is.** Groups give the roles of users; connected systems hold the integration endpoints and authentication type.
- **Demo showed.** HTTP 403 for `getGroup`, `listGroupMembers` and `getConnectedSystem`, including the application's own default groups.
- **Why a real app may differ.** Demo account rights.
- **How to check.** Call the three tools with the real account on one group, one group's members and one connected system.
- **If different.** If they work: add the objects and use them in personas, security and integration passes. If still denied: ask for a read-only service account (item 13) or an export; until then personas, security matrix and integration details are gaps.
- **Owner.** Security.

### 5. Process models that fail to load
- **What it is.** The agent reads each process model with `getProcessModel`.
- **Demo showed.** 3 of 6 models returned a server-side error (`'interfaceUuid'`). The fallback `listProcessModelNodes` gives nodes only, without lanes, variables or settings.
- **Why a real app may differ.** The plugin version, or the design of those demo models.
- **Cause found in the demo.** Through the REST interface all 6 models loaded; the 3 that failed through the MCP tool are the ones with a start form (probable parsing problem in the tool). So on the real app first check whether failures coincide with a feature (start form) before blaming the plugin; the script path avoids the problem.
- **How to check.** Count the failures per object type in `fetch-log.json` (status not 200) and in `parsed.json` `mcpGaps`. Compare with the plugin version (item 12).
- **If different.** If failures are rare, use the fallback and tag the affected fields `basis: interpreted` with their evidence. If frequent, ask the owner of the site to upgrade the plugin and re-run; plan an export for those models.
- **Owner.** AppianSME.

### 6. Suspected defects in logic
- **What it is.** The agent catalogs odd behaviour as "legacy defects" (kept as is, never fixed).
- **Demo showed.** Exclusive gateways whose condition was the constant `true` while the Yes/No labels contradicted the paths; repeated calls of the same view; a hidden action that starts an empty process; hard-coded numbers next to a constant of the same value; duplicate names.
- **Why a real app may differ.** Demo applications are built quickly and carry leftovers. In addition, the MCP may show a condition it cannot express as `true`, which would not be a defect at all.
- **How to check.** Before accepting any suspected defect, open the object in the designer, or compare with an export, and look at the actual condition. Only then keep it in the register.
- **If different.** If the defect is a serialization artifact, remove it and add a **tool note** to `docs/mcp/tool-spec-gaps.md` (which tool, which construct, how it appears). If real, keep as `preserve-as-is`.
- **Owner.** AppianSME.

### 7. Object type coverage and limits
- **What it is.** The object list returns a fixed set of types (17 in the demo) and may cut a long list at a limit (research says about 100 per type).
- **Demo showed.** No truncation (the biggest type had 55 objects).
- **Why a real app may differ.** Real applications hold more objects per type and more types (sites, web APIs, portals, decisions, translation sets, data stores).
- **How to check.** Compare the per-type counts of the list with the baseline of Pass 0. Suspect a cut when a type's count is a round number such as 100. For types not in the list, use the specific `list...` tools or the export.
- **If different.** Add the missing type to the agent's capture plan and to `tools/inv_mcp_normalize.py` (`LIST_KEYS`); record it in the dictionary.
- **Owner.** AppianSME.

### 8. Secrets in clear text (security)
- **What it is.** Constants, integrations and connected systems may hold credentials, keys or tokens.
- **Demo showed.** A map service key sat in clear text in a constant and was returned by both the list call and `getConstant`. The inventory masks it, but the raw capture keeps it in clear.
- **Why a real app may differ.** Real values can be far more sensitive (credentials, account numbers).
- **How to check.** Run the validator's secret check and look at the constant names in the extract (names with KEY, SECRET, PASSWORD, TOKEN). Search the raw capture the same way. Also check the import customization file.
- **If different / found.** Every hit is a **security finding**: mask it in the inventory (`***MASKED***` and its location), keep the raw capture confidential, add an open question (owner Security) and tell the customer's security contact. Add the new name pattern to the masking list in `tools/inv_mcp_normalize.py` (`SECRET_NAME`) if it was missed.
- **Owner.** Security.

### 9. Who starts a process, timers, schedules
- **What it is.** The agent must know what triggers each process (a user, a timer, an event, another process).
- **Demo showed.** No MCP answer shows start timers; one process had no visible starter.
- **Why a real app may differ.** Production applications rely on schedules, events and integrations.
- **How to check.** For every process model without an entry point in the inventory, look in the export or open it in the designer. Check sites and web APIs with the `list...` tools.
- **If different.** Record each unseen starter as an open question; if timers are common, make the export a required input for processes.
- **Owner.** AppianSME.

### 10. Record type sync and data source
- **What it is.** Whether a record type is synced to Appian's own store or reads its source directly, how often it refreshes, and which database it reads.
- **Demo showed.** Not in the response; the data source could not be resolved.
- **Why a real app may differ.** Real applications use both styles and shared data sources.
- **How to check.** Read the export or the Admin Console; ask for database scripts for the tables.
- **If different.** Set `subtype` for the record type by hand (never guess), open a question for each unresolved source.
- **Owner.** Architect.

### 11. Platform version
- **What it is.** The Appian version determines which objects, nodes and functions exist.
- **Demo showed.** Only the plugin version is available, not the platform version.
- **How to check.** Read it from the export manifest (`MANIFEST.MF`) or ask the customer.
- **If different.** Fill `source.appianVersion` with the real value; treat features newer than that version as impossible and older apps as legacy (see the agent's source-priority rule).
- **Owner.** AppianSME.

### 12. Plugin version
- **What it is.** The DevMCP plugin installed on the Appian site decides which tools and fields exist.
- **Demo showed.** 26.6.100 installed, 26.9.20 available, built from a non-mainline branch.
- **How to check.** Call `getDevMcpVersionInfo` at the start of the run and note version and branch in `sourceRun`.
- **If different.** Compare with `docs/mcp/`; if the version differs, repeat item 18 and item 5.
- **Owner.** AppianSME.

### 13. Authentication and access path
- **What it is.** `tools/mcp_fetch.py` signs in through a browser (single sign-on) and keeps the session for 8 hours.
- **Demo showed.** Sign-in worked on the community site with a personal account.
- **Why a real app may differ.** Bank sign-on with MFA, conditional access, restricted browsers, session rules.
- **How to check.** Try the sign-in on the first day; confirm the account is read-only; confirm the bank's security team accepts script-based read access (the script only issues GET requests to an allowlist of read paths).
- **If different.** The team decides how access is handled (approved account, approved method). The MCP stays the source of truth and the recommended access is the Python script; the agent asks the user before any MCP access. If the script cannot get access, the agent does **not** switch silently to model-driven MCP calls: it tells the user, warns about the large token spend, gives an estimate and waits for a decision. Do not work around controls.
- **Owner.** Security.

### 14. Confidentiality of the capture
- **What it is.** The raw capture contains full definitions and values of the bank's application.
- **How to check.** Confirm where `testing/<APP>/` is stored, who can read it, and that no raw file is sent to an outside service. Check the customer's retention rule.
- **If different.** Move the folder to the customer-approved location; delete after the project per the customer's rule.
- **Owner.** Security.

### 15. Runtime data
- **What it is.** Process instances, tasks and records (live data).
- **Demo showed.** Not read.
- **Why it matters.** Some test conditions need it, but it can contain personal data.
- **How to check.** Do not read it without explicit approval and a data-protection decision.
- **Owner.** BusinessOwner.

### 16. The reduce step is lossless on this application
- **What it is.** `inv_mcp_reduce.py` shrinks the capture (moves SAIL bodies to files, drops empty language slots, stores identical-language maps once).
- **Demo showed.** On a 40-call slice the extract built from raw data and from reduced data was identical.
- **Why a real app may differ.** More languages, different shapes, bigger responses.
- **How to check.** On the first real batch run the normaliser on the raw capture and on the reduced capture, then compare the two `parsed.json` files with `tools/inv_diff.py`.
- **If different.** Stop. Find the difference, fix the reduce rule, and re-run. Do not continue on a reduce step that loses data.
- **Owner.** Architect.

### 17. Cost and size
- **What it is.** How much data a whole application produces and how long capture and analysis take.
- **Demo showed.** One record type's dependents alone: 455 rows. A whole application was estimated at 1 MB or more of raw JSON.
- **How to check.** After the first batch note the raw size, the extract size and the time per call (`fetch-log.json`).
- **If different.** Adjust batch size, the subagent threshold (agent rule 16) and whether dependents are fetched for all objects.
- **Owner.** Architect.

### 18. Response shapes and documentation differences
- **What it is.** The agent's adapter expects certain response shapes. If a real site returns another shape, data can be lost silently.
- **Demo showed.** `getApplication` returned 5 default-object fields where the docs list 3; `listRecordTypeViews` wraps its list in a `result` object while other list tools do not; some list tools return an `items/total/limit/offset` envelope; empty lists return no output at all.
- **Why a real app may differ.** Another plugin version.
- **How to check.** Re-run the response-shape checks from the dictionary work (`docs/mcp/`, `tool-spec-gaps.md`) on the first batch; look at `parsed.json` `mcpGaps` for fields reported missing.
- **If different.** Record each difference as a tool note in `docs/mcp/tool-spec-gaps.md`, change the adapter, and add a regression check so the difference is caught next time.
- **Owner.** AppianSME.

## 6. Known tool gap (not demo-caused)

`tools/inv_candidates.py` has no MCP mode yet: candidates for execution patterns and interface flow are empty for MCP runs (the agent then writes those registers by hand from the SAIL files). This stays on the tool backlog and is independent of the real application.
