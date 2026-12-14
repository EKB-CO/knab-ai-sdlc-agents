# Verification Checklist: User Story Quality Criteria

## Purpose

This document defines every check the Requirements Verification Coordinator applies to user stories. The checks are organized into four dimensions: **completeness** (does the story cover what it must?), **comprehensiveness** (are all required sections present and populated?), **consistency** (is the story internally coherent and consistent with other stories and the source?), and **correctness** (do all facts trace to the source?).

The checks are mechanical wherever possible — resolvable by id lookup, regex, or cross-reference against the inventory — so the Verification Agent can run them deterministically. Semantic checks that require judgment are flagged for human review.

**Count (V3, 2026-12-11).** Dimensions 1 to 5 hold **36 checks**: 1.1 to 1.3 (3), 2.1 to 2.6 (6), 3.1 to 3.11 (11), 4.1 to 4.6 (6), 5.1 to 5.10 (10). The inventory group IV1 to IV13 adds **13 more**, **49 in total**. (History: 33 + 8 before 2026-12-10, 35 + 10 on 2026-12-10; the deck still says 28, the count of the first version.) Check ids are stable: reworded checks keep their id; new ones are 3.11, IV11, IV12 and IV13.

**Known Issue model (2026-12-10, V3 2026-12-11).** Known Issues have three types: **Open Question**, **Defect Candidate** and **Legacy Defect**; they live in one project-level registry with codes `KI-xxx`; similar or related issues are **linked in groups** (`GR-SIM`, `GR-BLK`, `GR-CAU`, `GR-LNK`), never merged. Stories have two sections, "Legacy defects" (Legacy Defects only) and "Open questions" (every non-closed Open Question and Defect Candidate, labelled by type). Model: `agents/shared/known-issue-handling.md`.

**Temporary ids (V3).** The inventory (schema 3.0) carries only **candidate** issues with temporary ids (`Q-xxx` for an Open Question, `LD-xxx` for a Defect Candidate) and candidate risks (`R-xxx`). The registry import allocates `KI-` and `RK-` codes and writes `inventory/issue-map.json`. Stories cite only `KI-` and `GR-` codes; a temporary id in a story is a High finding (IV10). No `KI-`, `GR-` or `RK-` code may appear in an inventory (IV11). The Risk Register is not cited in stories. Roles in the registry (Legacy Defect approval) are never written by an agent.

---

## Dimension 1: Completeness — is every required section present?

A story is incomplete if a mandatory section is missing, empty, or marked "TODO." The required sections vary by story type.

### 1.1 Mandatory sections by story type

| Section | Type A (Capability) | Type B (Behavior) | Type C (Data) | Type D (Integration) |
|---------|:---:|:---:|:---:|:---:|
| Epic | ✓ | ✓ | ✓ | ✓ |
| Role | ✓ | ✓ | ✓ | ✓ |
| Story statement (As a / I want / so that) | ✓ | ✓ | ✓ | ✓ |
| Trigger / entry point | ✓ | ✓ | ✓ | ✓ |
| Behavior | ✓ | ✓ | ✓ | ✓ |
| Service definition | ✓ | — | — | — |
| Endpoint contract | ✓ | — | — | — |
| UI fidelity | ✓ | ✓ | ✓ | — |
| Rules and data | ✓ | ✓ | ✓ | ✓ |
| Conditions of satisfaction | ✓ | ✓ | ✓ | ✓ |
| Legacy defects | ✓ | ✓ | ✓ | ✓ |
| Dependencies | ✓ | ✓ | ✓ | ✓ |
| Source objects | ✓ | ✓ | ✓ | ✓ |
| Open questions | ✓ | ✓ | ✓ | ✓ |
| Size | ✓ | ✓ | ✓ | ✓ |

**Check:** For each story, verify every mandatory section for its type exists and is non-empty. Mark `missing section "<name>"` if absent, `empty section "<name>"` if present but blank or "TODO."

**Severity:** High for missing; medium for empty.

### 1.2 Section content requirements

Each mandatory section must meet a minimum content standard:

| Section | Minimum content |
|---------|----------------|
| **Epic** | `CAP-xx <name>` — both the ID and a name, not just the ID. |
| **Role** | A persona reference (`PER-xx`) or "System." Not a generic noun like "user" unless it is the generic persona `PER-USER`, which then carries its remark (see 3.11). |
| **Story statement** | All three parts: As a `<role>`, I want `<action>`, so that `<outcome>`. The outcome must state business value, not a technical result. |
| **Trigger / entry point** | Where and how the story starts, with at least one source object ID. "n/a" only valid for Type C data-definition stories. |
| **Behavior** | At least 3 numbered steps in plain language, as many as the flow needs (no upper limit). No object names or product names in the sentence; each step ends with a bracket of object types and inner codes, e.g. `(process model OBJ-0076, interface OBJ-0081).` |
| **Service definition** (Type A) | Service name, responsibilities, type (sync/async), consumers, service dependencies. All five sub-fields. |
| **Endpoint contract** (Type A) | At least one entry point row. Each row: method, conceptual path, purpose, consumer, auth required. Cross-reference to the behavior or integration story ID. |
| **UI fidelity** | Either a structured description (sections, fields, buttons, validations, navigation) or an explicit "n/a" with a reason. |
| **Rules and data** | At least one BR, SM, EP, or table reference per story. Pure-data definitions (Type C) may use table/column references instead. |
| **Conditions of satisfaction** | At least 3 numbered conditions, as many as the logic needs (no upper limit), each one sentence, each ending with a bracket of object types and inner codes, then register ids, e.g. `(interface OBJ-0081, BR-014).` |
| **Legacy defects** | Either "none" (with verification that no Legacy Defect touches these objects) or explicit KI-xxx references to Legacy Defects with a description of what the system does today. Suspected defects (Defect Candidates) are **not** listed here; they are in Open questions. |
| **Dependencies** | Other story IDs or external systems. At least one dependency unless the story has no upstream dependency (rare). |
| **Source objects** | Every OBJ referenced in the story, with name and type. Must equal the set of objects cited in the steps and conditions. |
| **Open questions** | Every Known Issue that is not Closed, of type Open Question or Defect Candidate, whose components intersect the story's source objects, labelled by type with status, owner and blocker; plus any new NOT IN SOURCE item, which must carry a KI code. A group may be cited once instead of every member. A Closed issue is not listed (its answer is applied to the conditions that cite its code). |
| **Size** | S or M, consistent with the condition and object counts (see 2.6, 3.6). Never L. |

**Check:** For each section, verify the minimum content. Flag violations with the specific section and what's missing. Also check that every Behavior step and condition ends with a bracket of object types and inner codes, that every code exists in the inventory, and that the type word matches the object's type.

**Severity:** High for a missing required sub-field or a step or condition with no reference bracket; medium for a code that does not exist or a wrong type word; low for a malformed bracket.

### 1.3 Back-end coverage by story type

Each story type is expected to cover specific sections of the back-end requirements checklist (§1–§14). The matrix `docs/story-coverage-matrices.xlsx` defines which coverage level (FULL, PARTIAL, GAP, NOT NEEDED) applies. The Verification Agent checks that each story type covers what it should.

| Checklist section | Type A | Type B | Type C | Type D |
|-------------------|:------:|:------:|:------:|:------:|
| §1 User Story | FULL | FULL | PARTIAL | PARTIAL |
| §2 API Endpoints | FULL | NOT NEEDED | NOT NEEDED | PARTIAL |
| §3 Service Definition | FULL | NOT NEEDED | NOT NEEDED | NOT NEEDED |
| §4 Input Requirements | NOT NEEDED | FULL | PARTIAL | FULL |
| §5 Processing Requirements | NOT NEEDED | FULL | NOT NEEDED | PARTIAL |
| §6 Data Format | NOT NEEDED | NOT NEEDED | FULL | PARTIAL |
| §7 Output Requirements | PARTIAL | PARTIAL | FULL | FULL |
| §8 Business Logic/Rules | PARTIAL | FULL | PARTIAL | PARTIAL |
| §9 Business Scenarios | PARTIAL | FULL | NOT NEEDED | PARTIAL |
| §10 Error Handling | NOT NEEDED | FULL | NOT NEEDED | PARTIAL |
| §11 Dependencies | PARTIAL | NOT NEEDED | PARTIAL | FULL |
| §12 Security | PARTIAL | PARTIAL | PARTIAL | NOT NEEDED |
| §13 NFRs | NOT NEEDED | PARTIAL | NOT NEEDED | PARTIAL |
| §14 Acceptance Criteria | PARTIAL | FULL | PARTIAL | PARTIAL |

**Check:** For each story, verify that every section marked FULL in the matrix above is substantively covered in the story's conditions. A FULL section means the story type is the *primary source* of that content — if it's missing, the developer has nowhere else to get it.

- For FULL sections: at least one condition or behavior step must address the section's topic.
- For PARTIAL sections: flag if the content is entirely absent (the story type should contribute *something*, even if another type is primary).

**Severity:** High for missing a FULL section; medium for missing a PARTIAL section entirely; low for a PARTIAL section that's present but thin (fewer than 2 conditions addressing it).

---

## Dimension 2: Comprehensiveness — is the set of stories complete?

A single story may be complete, but the set of stories across an application may have gaps. This dimension checks the portfolio, not the individual story.

### 2.1 Object coverage

The inventory holds no disposition or scope field: every object is in scope. Every inventory object must either (a) appear as a source object of at least one story, or (b) be listed in the **Technical and shared objects** appendix of `<APP>-coverage-report.md` with a reason code: `container`, `security-principal`, `config-constant`, `shared-asset`, `not-referenced` (the object has `status: unreferenced` and a candidate issue with source `scope-undecided` exists) or `platform-object`. No story is expected for an object that only fits (b).

**Check:** Build the set of all OBJ-ids from all stories' "Source objects" sections. Subtract it from the inventory's `objects` array. Every remaining object must appear in the appendix with a valid reason code; check that the reason fits the object's type or status. Flag objects in neither place, and appendix entries whose reason does not fit.

**Severity:** High for an object in neither place; medium for an appendix entry with a wrong reason code or a `not-referenced` object without its candidate issue; low for a missing reason statement.

### 2.2 Register ID coverage

Every ID in the inventory's registers must appear in at least one story's Conditions of satisfaction or Rules and data section:

- **BR-xxx** (business rules): every rule ID
- **SM-xx** (state models): every transition ID
- **EP-xxx** (execution patterns): every pattern ID
- **EI-xxx** (external interfaces): every interface ID
- **CP-xxx** (couplings): every coupling ID
- **KI-xxx** (Known Issues, from the registry; components in this application): every Legacy Defect in Legacy defects; every Open Question and Defect Candidate that is not Closed in Open questions (individually or through a cited group)
- **TB-xxx** (stored test basis): every test basis item ID

**Check:** Extract all register IDs from stories. Compare against the inventory registers. Flag any ID that appears in the inventory but not in any story.

**Severity:** High for missing BR and for a missing Legacy Defect or blocker Known Issue (business logic and defects are the core of the migration); medium for a missing non-blocking Open Question or Defect Candidate and for missing SM, EI, CP, and TB; low for missing EP.

### 2.3 Journey coverage

Every journey step in the inventory's `journeys` register must map to at least one story. A journey step maps to a story if the story's trigger/entry point or behavior describes the same actor action.

**Check:** For each journey step, search for a story whose behavior describes the step's action with the step's actor. Flag unmatched journey steps.

**Severity:** Medium.

### 2.4 Persona coverage

Every persona (PER-xx) in the inventory must appear as the Role of at least one story.

**Check:** Count stories per persona. Flag personas with zero stories. The generic personas `PER-USER` and `PER-SYSTEM` count like any other.

**Severity:** Medium — a persona with no stories means no one has verified what that persona can do in the target system.

### 2.5 Capability coverage

Every capability (CAP-xx) in the inventory must have at least one story — at minimum a Type A capability story.

**Check:** Count stories per capability. Flag capabilities with zero stories.

**Severity:** High — an uncovered capability is a migration gap.

### 2.6 Size distribution

Stories are S (up to 12 conditions, up to 6 source objects) or M (13–30 conditions or 7–15 source objects). Completeness outranks size: a story is never trimmed to fit, and the verifier must not recommend trimming.

**Check:**
- Flag stories above 30 conditions or 15 source objects (split along natural seams, never by removing content).
- Flag any story labelled L.
- Flag stories with fewer than 3 conditions (merge review, not padding).
- Flag a story that appears trimmed: a source object, register id or flow path in its dossier that appears in no step or condition, or a step that joins two paths into one.
- Report the distribution: min, max, mean, median conditions per story type.

**Severity:** Medium for oversized or a story labelled L; high for evidence of trimmed content; low for undersized (merge review).

---

## Dimension 3: Consistency — is the story internally coherent?

### 3.1 No duplicate facts across sections

Within one story, no fact should appear in two different sections. The rules are:

- **Behavior** describes what happens in plain language — no object names, no literal values (codes appear only in the closing bracket).
- **Conditions of satisfaction** carries the detail — every fact with its source ID, literal values, timings.
- **UI fidelity** carries screen-level detail — field labels, order, visibility.
- **Rules and data** lists the IDs and data items the story uses — no prose restating what Conditions say.

**Check:** The closing bracket of object types and inner codes on each Behavior step and condition is the reference, not a fact; exclude it from this comparison. For each story, extract key facts (proper nouns, numbers, status values, object names) from Behavior. Check that none of these facts also appear verbatim in Conditions or Rules and data. Extract source IDs from Conditions. Check that Rules and data does not restate the condition text.

**Severity:** Medium for a fact appearing in two sections; low for a source ID repeated in Rules and data when it should only be there.

### 3.2 No duplicate conditions across stories

No two stories should contain the same condition of satisfaction. A condition is "the same" if it describes the same behavior with the same source IDs.

**Check:** For each pair of stories, compare their Conditions of satisfaction. Flag any condition that appears in both stories with the same BR/TB/SM IDs and substantially similar text.

**Severity:** Medium — one story owns the fact; the other should reference the first story, not repeat it.

### 3.3 Cross-story reference integrity

When Story A lists Story B in its Dependencies section, Story B must exist. When Story A cross-references a specific condition in Story B, that condition must exist.

**Check:** For every story reference in Dependencies (pattern: `<APP>-US-X-xx.yy`), verify the referenced story file exists and contains a story with that ID. For cross-references to specific conditions, verify the condition number exists in the target story.

**Severity:** High for a reference to a nonexistent story; medium for a reference to a nonexistent condition within an existing story.

### 3.4 Dependency ordering

Dependencies should be acyclic and follow the foundation-first order: data stories → integration stories → behavior stories → capability stories. A capability story should not depend on a behavior story that hasn't been written yet (unless it's a cross-reference, not a dependency).

**Check:** Build the dependency graph from all stories' Dependencies sections. Check for cycles. For each story, verify that its dependencies are of a "lower" type (data < integration < behavior < capability) or at least the same type with a lower sequence number.

**Severity:** High for cycles; low for ordering violations (may be intentional — a capability that references a specific sub-story by ID).

### 3.5 Actor consistency

The Role stated in the story must be consistent with the persona referenced in the Behavior, Conditions, and UI fidelity. If the story says "Campaign Manager (PER-04)" but the Behavior says "the Order Requester opens the form," the actor is inconsistent.

**Check:** Extract the persona from the Role field. Search the Behavior for other persona names. Search Conditions for "the user," "the actor," or other persona references. Flag any mismatch.

**Severity:** Medium.

### 3.6 Size label consistency

The Size field (S or M) must be consistent with the actual counts:

- **S**: up to 12 conditions, up to 6 source objects
- **M**: 13–30 conditions, or 7–15 source objects (the larger count decides)

**Check:** Compare the Size label against the actual condition and object counts. Flag mismatches.

**Severity:** Low — the size label is informational, but wrong labels mislead sprint planning.

### 3.7 Open question object intersection (reworded 2026-12-10)

Every Known Issue in the story's Open questions section (an Open Question or a Defect Candidate, not Closed) must have `components` that intersect with the story's Source objects, and must be of a type that belongs in that section. A Legacy Defect listed here is a section error; a Closed issue listed here is a section error. A question that doesn't touch any of the story's objects shouldn't be listed in this story.

**Check:** For each KI-xxx in the story's Open questions, look it up in the registry and verify type, status and at least one component matching an object in the story's Source objects. Flag issues with no intersection and issues of the wrong type or status.

**Severity:** Low for no intersection — the question may be relevant to the story's behavior even if the components don't match mechanically (human review); medium for an issue in the wrong section.

### 3.8 Legacy defect object intersection (reworded 2026-12-10)

Same check for Legacy Defects: every Legacy Defect in the story's Legacy defects section must have `components` that intersect with the story's Source objects, and only Legacy Defects (Closed, confirmed by the BusinessOwner) are listed there. A Defect Candidate listed here is a section error.

**Check:** For each KI-xxx referenced, look it up in the registry and verify type and object intersection. Flag defects with no intersection — the defect may be in the wrong story.

**Severity:** Medium — a defect assigned to the wrong story means the right story is missing it; medium for a Defect Candidate in the wrong section.

### 3.9 Shared facts agree (added)

When two stories state the same shared fact (a shared coupling, rule or constant), the statements must not contradict.

**Check:** Use the trace index to find stories that cite the same register id or object; compare the statements. Report contradictions with both quotes.

**Severity:** High for a contradiction on a rule, value or contract; low for different wording of the same fact.

### 3.10 Group citations (added 2026-12-10)

A story may cite a group of Known Issues once instead of every member (`KI-007 to KI-019, group GR-SIM-003`). The citation must be valid and complete.

**Check:** Every `GR-` code cited exists and is active (not closed); at least one member's components intersect the story's Source objects; the open members that touch the story's objects are all shown with their status (individually or by the range); a closed group is not cited. Mechanical.

**Severity:** High for a group code that does not exist; medium for a closed group, or for a member that touches the story and is not covered by the citation; low for a group cited together with all its members unnecessarily.

### 3.11 Generic persona remark (added V3)

A story whose Role is the generic persona `PER-USER` or `PER-SYSTEM` because no real persona data was found must say so next to the Role and cite the Known Issue that tracks the gap: "Real persona data was not found in MCP or application files (KI-xxx)". A story for a real, observed persona carries no such remark. `PER-SYSTEM` for an automated actor needs no remark when the inventory has persona data.

**Check:** For each story with a persona whose inventory record has `generic: true`, find the remark and a `KI-` code that exists in the registry and whose type is Open Question. Flag a missing remark, a missing or wrong code, and a remark on a non-generic persona. Mechanical.

**Severity:** Medium for a missing remark or code; low for a remark on a non-generic persona.

---

## Dimension 4: Correctness — do all facts trace to the source?

These are the five existing criteria from the coordinator's quality bar, refined for machine-checkability.

### 4.1 Every condition has a source ID (Traceability)

Every condition of satisfaction line must end with at least one source ID in parentheses: `(BR-xxx, TB-xxx)` or `(OBJ-xxxx)`.

**Check:** Parse each condition line. Extract text in the final set of parentheses. Verify it contains at least one ID matching `BR-\d+`, `TB-\d+`, `SM-\d+`, `EP-\d+`, `EI-\d+`, `CP-\d+`, `KI-\d+`, `GR-(SIM|BLK|CAU|LNK)-\d+` or `OBJ-\d+`. Flag conditions with no source ID.

**Severity:** High.

### 4.2 Every source ID exists in the inventory (Object reference validity)

Every `OBJ-xxxx` reference in the story must resolve to an object in the inventory. The object's `type` must be consistent with how the story uses it.

**Check:** Extract every `OBJ-xxxx` from the entire story (not just Source objects — also Behavior, Conditions, Rules and data). Look up each in the inventory. Verify the type matches the context: a process model story should reference process model objects as its primary sources; a data story should reference record types, CDTs, and DB tables.

**Severity:** High for an unresolved ID; medium for a type mismatch.

### 4.3 No forbidden technology terms (Technology-agnostic language)

The story body (all sections except Source objects and Open questions) must not contain:

- **Product names:** Appian, Salesforce, AWS, Azure, Google Cloud, SAP, Oracle, SharePoint, OpenAI
- **Framework names:** Spring, React, Angular, Vue, Django, Express, NestJS, Hibernate, JPA
- **Language names:** Java, JavaScript, TypeScript, Python, C#, Go, Rust
- **Implementation terms:** REST endpoint, HTTP call, SQL query, CSS class, API gateway, load balancer, container, microservice, Kafka, RabbitMQ, Redis, MongoDB, PostgreSQL, MySQL

Legacy product names are allowed *only* in Source objects and Open questions for traceability.

**Check:** Scan the story body (all text outside Source objects and Open questions) against the forbidden-term list. Flag any match.

**Severity:** High for product names and framework names; medium for language names; low for implementation terms.

### 4.4 Every effective blocker is addressed (Blocker coverage; reworded 2026-12-10)

Every open Known Issue that is an **effective blocker** and whose `components` intersect the story's source objects must either be answered in the story or carried forward in the story's Open questions section. An effective blocker is an open issue with `blocker: Yes`, or an open issue blocked by another open issue through a `GR-BLK` group (derived; `agents/shared/known-issue-handling.md`, section 4). A story that cites an effective blocker must be marked draft.

**Check:** For each story, find all effective blockers with intersecting components. Verify each appears in the story (either as a resolution statement like "KI-xxx resolved: ..." or as a carried-forward entry in Open questions, individually or through a cited group). Flag any that is absent, and any story that cites an effective blocker but is not marked draft.

**Severity:** High.

### 4.5 Every defect touching the story's objects is accounted for (Defect coverage; reworded 2026-12-10)

Every Legacy Defect whose `components` intersect the story's source objects must be encoded in Legacy defects; every open Defect Candidate that intersects them must be listed in Open questions, labelled as a Defect Candidate. Individual citation or a cited group both count.

**Check:** For each story, find all Legacy Defects and open Defect Candidates with intersecting components. Verify each appears in the section its type requires, with a description of what the system does, or is explicitly deferred with a reason. Flag any that is absent.

Additionally, verify that a referenced defect or candidate is not "corrected" — the story must describe the *actual* (defective) behavior, not the *intended* (correct) behavior, before and after approval. This is a semantic check: search for language like "should," "ought to," "needs to be fixed." Flag any hint of correction.

**Severity:** High for an absent Legacy Defect or Defect Candidate; high for a corrected defect or candidate (violates the preserve-as-is policy).

### 4.6 Every statement matches the source: literals and meaning (revised 2026-12-11, decision D-R7)

Every Behavior step, condition and business statement of a story must be shown by the raw source of its cited objects: the files named in `sourceManifest.json`, export XML **and** MCP raw responses (a fact that came from MCP is not in the export and is not failed for that).

**Check, every statement (no sample):**
- every literal (label, status value, number, group name, timeout) equals the source;
- the five-perspective test: each **obligation** (must, only, never, required), **order** (before, after, until), **outcome** (approved, rejected, paid), **actor** (a person or role where the source names only a group or a system) and **intent** (to prevent, for compliance) the statement claims is shown by the source;
- the inventory record the statement cites says the same as the source; when it does not, the inventory record is reported too (`routeTo: inventory`).

The verifier works per story batch: one story plus the inventory records it cites and their source files. It records the inventory records it verified (`inventoryRecordsVerified`); the Inventory Verifier checks the rest (IV6).

**Severity:** High for a claim the source does not show, a different literal, or an inventory record that contradicts the source; Medium for a claim the source supports only in part (for example an actor named more narrowly than the group), and for a value present in the export and different in the live interface where the story states the export one.

---

## Dimension 5: Cross-app consistency (the Verification Coordinator's own pass)

These checks run across all applications in the portfolio. They are what makes the Verification Coordinator a coordinator rather than a per-app validation script.

### 5.1 Shared connected system resolution

If two or more applications reference the same connected system (by UUID or by name match), and one application's inventory has the authentication type and base URL but another's says UNKNOWN, flag it. The known inventory resolves the unknown.

**Check:** Build a connected-system index across all applications. For each system that appears in multiple inventories, compare the captured fields (name, type, auth, base URL). Flag any field that is UNKNOWN in one inventory but known in another.

**Severity:** High — free information that should be propagated.

### 5.2 Duplicate integration detection

If two applications have integrations that call the same counterpart system with the same operation but different integration names, flag it as a potential duplicate. The target system may need only one implementation serving both apps.

**Check:** Build an integration index across all applications. Group by (counterpart system, HTTP method, path pattern). Flag groups with more than one integration that appear to serve the same purpose.

**Severity:** Medium — architectural decision, not a defect.

### 5.3 Shared data store conflicts

If two applications read from or write to the same database table, flag the coupling. The target migration must ensure both apps agree on the schema, and that neither app's writes break the other's assumptions.

**Check:** Build a data-store index from all `dataModel` registers. For each table that appears in multiple applications, list the reader and writer apps. Flag tables with writers in two different apps.

**Severity:** High for shared write access; medium for shared read access.

### 5.4 Orphaned connected systems

A connected system that appears in the inventory but is never called by any integration (in any application's inventory) is orphaned. It may be a configuration artifact, a decommissioned service, or an undocumented dependency.

**Check:** For each connected system, verify it is referenced by at least one integration or external interface in the same application. Flag orphaned systems.

**Severity:** Low — may be intentional (configuration that exists but isn't used in this environment).

### 5.5 Cross-app BR duplication

If two applications have business rules with identical or near-identical statements, flag them. The target system may implement the rule once as a shared service rather than duplicating it.

**Check:** Build a BR index across all applications. Compare rule statements using a similarity heuristic (same key terms, same conditions). Flag pairs with high similarity.

**Severity:** Low — informational; an optimization opportunity, not a defect.

### 5.6 Cross-app persona overlap

If two applications reference the same persona (by name or role, even if PER-xx IDs differ), the security model in the target system should grant that persona access to both migrated applications' functionality.

**Check:** Build a persona index across all applications. Group by persona name (case-insensitive). Flag groups with more than one application.

**Severity:** Medium — cross-app authorization is a design decision; the overlap should be explicit.

### 5.7 Application dependency edges (added)

Application-to-application edges (one application calls a process model, reads a record type, uses a rule, shares a group or constant of another) come from the Portfolio Index, which resolves the `unresolvedReferences` (the Inventory Coordinator builds it; check 5.10 verifies it). Every edge must be stated in the Dependencies of the stories of the calling application.

**Check:** Take the edges from the Portfolio Index, search each calling application's stories for the dependency.

**Severity:** Medium for an edge with no story reference; high when the called object carries a blocking Known Issue.

### 5.8 Shared external-system contract (added)

When several applications call one external system, the integration stories of each state the same contract: protocol, authentication type, timeout, error handling.

**Check:** Group integration stories by external system (the external-systems register); compare the stated contract fields. A field known in one and UNKNOWN in another is 5.1.

**Severity:** High for contradicting values; medium for a field stated in one application only.

### 5.9 Cross-application groups (reworded 2026-12-10; was "portfolio issue key")

The same Known Issue in several applications is linked by one `GR-SIM` group in the project registry, so one question is answered once for many applications. Records are never merged across applications, and there is no `portfolioIssueKey`.

**Check:** Group Known Issues by source and normalized statement across applications (candidate filter 80% similarity); verify that each such set is covered by a confirmed `GR-SIM` group; report sets that are not, with the proposed members and reasoning. The verifier proposes the group in a finding; it never creates it.

**Severity:** Low for an ungrouped set (informational); medium when the set contains an effective blocker.

### 5.10 Portfolio Index correctness (added 2026-12-10)

The Portfolio Index (external-systems register, shared-assets index, application-to-application edges) is built by the Inventory Coordinator and verified here.

**Check:** Re-derive from the inventories and compare with the index: every name-only match (no UUID tie; it carries a `matchConfidence`), every external system, and a stratified sample of the UUID matches (at least 20 edges or 20%; at least 10 shared assets); keys are unique; every edge end and every asset use resolves to an inventory object; every name-only match carries a `matchConfidence`; every external system lists its Known Issues and each of those issues lists the index id in its components.

**Severity:** High for an edge, asset or external-system cell the inventories contradict; medium for a missing link between an index entry and its Known Issues, or a name-only match without a `matchConfidence`; low for a formatting or ordering difference.

---

## Inventory checks (added, run by the Inventory Verifier)

On the inventory side a fresh **Inventory Reviewer** (`agents/appian-inventory/appian-inventory-reviewer.agent.md`) runs these checks on every record before output. The **Inventory Verifier** of the RVA is their auditor (decision D-R8, `docs/change-plan-inventory-reviewer.md`): it audits the Reviewer's files (IVR), re-runs every mechanical check itself, and runs IV6 in full on the records no story cites; the records stories cite are checked against the source by the Correctness Verifier (4.6). Files are located through `work/sourceManifest.json` (keyed by uuid); the field rules come from `agents/appian-inventory/schema/field-basis.json`.

| Id | Check | Severity |
|---|---|---|
| IVR | **Reviewer audit.** A review file exists for every batch, the cross-cutting passes and the application; none has an open finding; every `accepted` resolution holds in the inventory; no check the Reviewer reported clean fails when re-run | High |
| IV1 | Every id referenced anywhere resolves (`objectIds`, `covers`, `ruleIds`, `issueId`, `relatedIssues`, `capabilityId`, `candidateIds`, dependency ends, issue and risk components) | High |
| IV2 | Every evidence quote occurs in the source file of its object, found through `sourceManifest.json` (every quote, by script; no sample) | High |
| IV3 | Counts per type reconcile with the source baseline; no object missing | High |
| IV4 | Every UNKNOWN / NOT IN SOURCE remark in a story carries an existing `KI-` code; in an inventory it names an existing candidate issue (temporary id); a fact shown absent has none | Medium |
| IV5 | Candidate issues in the inventory and Known Issues in the registry: fields, type (only source `suspicious-behavior` is a Defect Candidate; an agent never writes a Legacy Defect), `category` only on defects, source, owner and blocker consistent with `agents/shared/known-issue-handling.md`; a Legacy Defect has approver and date and no blocker | Medium |
| IV6 | Every statement of every record is supported by the source, from five perspectives (obligations, order, outcomes, actors, intent), and its literals match: on the inventory side for every record (Inventory Reviewer); in the RVA for every record no story cites (the rest are covered by 4.6). No sample | High when unsupported |
| IV7 | No forbidden terms in business fields of the inventory (`purpose`, `description`, `statement`); candidate issues and candidate risks are excluded from the scan; the Appian-specific terms apply to story bodies only | Low to Medium |
| IV8 | No secrets in plain text | High |
| IV9 | **Group quality (new 2026-12-10; replaces "no missed consolidation").** Every group has at least 2 members that exist, a non-empty reasoning, roles on directed groups, no cycle in blocks or causes, at most one active SIM group per issue, a lowest similarity on SIM; every candidate the similarity script proposed is a confirmed group or a logged rejection; no record was merged or dropped | High for a cycle, a missing member or a dropped record; medium for the rest |
| IV10 | **Code allocation (new 2026-12-10).** Every `KI-` and `RK-` code unique and never reused; every temporary local id maps to exactly one code (`import-report.json`, `issue-map.json`); no story cites a temporary id or a code that does not exist | High |
| IV11 | **Schema 3.0 conformity (V3).** No field removed in 3.0 is present (`assessment`, `scopeDecision`, `confidence`, `containsPII`, `pii`, `testHint`, `risk`, `riskReason`, `mitigation`, `source.file`, `source.mcpCall`, `source.location`, `openQuestions`, `legacyDefects`, `risks`, `operations`, `observables`, `integrations`, `qualityGate`, `testBasis.priority`); `schemaVersion` is `3.0`; no `KI-`, `GR-` or `RK-` code appears in the inventory; `inv_validate.py` exit code is recorded | High for a removed field or a registry code in the inventory; medium for a wrong version string |
| IV12 | **Basis and evidence (V3).** Every record of a register in `recordLevelBasisRequiredIn` carries `basis`; every `interpreted` record or object field has `evidence` (an upgraded file, `sourceRun.upgradedFrom`, gets a Low finding instead); `testBasis.expectedLegacy` equals the text it covers | Medium; High for an interpreted statement with no evidence and no source support |
| IV13 | **Persona fallback (V3).** Personas come from observed groups or roles, or are the generic `PER-USER` / `PER-SYSTEM` with `generic: true`; a generic persona has its remark and a candidate issue (source `access-denied` or `missing-property`, owner Security, AppianSME, blocker No) in the inventory; no persona without an observed group or role is invented | Medium |

---

## Verification pass order

The Verification Agent runs passes in this order, because later passes depend on earlier ones:

```
Pass 1: Completeness (Dimension 1)
  → Per-story: all sections present, all minimum content met, back-end coverage.
  → Output: per-story pass/fail with specific section violations.

Pass 2: Comprehensiveness (Dimension 2)
  → Cross-story: object coverage, register ID coverage, journey/persona/capability gaps, size distribution.
  → Output: coverage matrix with gaps flagged.

Pass 3: Consistency (Dimension 3)
  → Per-story + cross-story: duplicate facts, duplicate conditions, reference integrity, dependency ordering, actor consistency, size label, Known Issue intersection and section, group citations.
  → Output: per-story and cross-story consistency violations.

Pass 4: Correctness (Dimension 4)
  → Per story batch: source ID on every condition, ID resolution, technology terms, effective-blocker coverage, defect coverage, and every statement against the raw source (4.6: literals and the five perspectives, the cited inventory records verified too).
  → Output: per-story pass/fail with specific violations, and the inventory records verified.

Pass 0 (before Pass 1): Inventory audit (IVR) and the mechanical inventory checks (IV1 to IV5, IV7 to IV13)
  → The Inventory Reviewer's files are complete with nothing open; inventory and project registry (types, groups, code allocation) against source. A High failure here blocks the story passes that depend on the failed records.

Pass 4b (after Pass 4): Inventory records no story cites (IV6)
  → Every record and object that no correctness result verified gets the full five-perspective check against the raw source.

Pass 5: Cross-app (Dimension 5)
  → Portfolio-wide: verification of the Portfolio Index, shared connected systems, duplicate integrations, shared data stores, orphaned systems, BR duplicates, persona overlaps, cross-application groups.
  → Output: cross-app dependency matrix and findings.
```

Each pass produces a section of the verification report. A story that fails Pass 1 does not proceed to Pass 4 (its correctness cannot be assessed if it's incomplete). A per-story pass that fails is reported with the specific violation, file path, story ID, and severity.

## Verification report format

```markdown
# Verification Report: <application>

## Summary
- Stories checked: <N>
- Passed: <N>
- Failed: <N>
- High: <N>, Medium: <N>, Low: <N>

## Pass 1: Completeness
### Missing/empty sections
| Story | Section | Severity |
|-------|---------|----------|
| <APP>-US-B-05.01 | Endpoint contract | Medium |

### Back-end coverage gaps
| Story | Missing FULL section | Severity |
|-------|---------------------|----------|
| <APP>-US-A-01.01 | §3 Service Definition | High |

## Pass 2: Comprehensiveness
### Uncovered objects
| Object | Type | In appendix? |
|--------|------|--------------|
| OBJ-0123 | interface | no |

### Uncovered register IDs
| ID | Register | Type |
|----|----------|------|
| BR-045 | businessRules | authorization |

... (continues for all passes)
```

## Severity definitions

| Severity | Meaning | Action |
|----------|---------|--------|
| **High** | The story is not ready for implementation. A developer would be blocked or misled. | Fix before handoff. |
| **Medium** | The story is implementable but has a quality issue — missing detail, potential conflict, unclear ownership. | Fix before handoff if time permits; otherwise carry as a known issue. |
| **Low** | Informational or cosmetic. The story is fine; the flag is for awareness or optimization. | No action required; note in the report. |

---

## Integration with the handoff contract

The Verification Agent reads `apps/<APP>/handoff.json` (shape: `docs/V3-CONTRACT.md` section 2.6) to find:
- All story file paths (`stories.paths`) and the story index (`stories.index`)
- The inventory path and hash (`inventory.path`, `inventory.hash`) and the object and register counts (Pass 2 coverage baseline)
- The source manifest (`sourceManifest.path`)
- The registry and the issue map (`registry.path`, `registry.issueMap`) and the Portfolio Index (`portfolioIndex.path`)

It writes to `handoff.json` under the `verification` key:
```json
"verification": {
  "status": "complete" | "failed",
  "passed": true | false,
  "path": "verification/<APP>-verification-report.md",
  "findings": {
    "high": <N>,
    "medium": <N>,
    "low": <N>
  }
}
```

If `status` is `"failed"`, the Story Writing Coordinator re-reads the verification report, fixes the high-severity findings, and re-runs verification. Only when `verification.passed` is `true` does the story backlog proceed to implementation.
