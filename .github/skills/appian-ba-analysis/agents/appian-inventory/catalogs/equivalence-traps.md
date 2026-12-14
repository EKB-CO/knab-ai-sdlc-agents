# Platform and equivalence traps

Use while inventorying (so the logic is captured) and while writing the **test basis** (so old vs. new behavior is compared on the right things). Every item states a fact from the Appian docs with its source. Where the docs contradict themselves, the item says so, and the right answer is a **test**, not an assumption. Docs are version 26.10 (SAIL 24.4); an observed export was produced by **21.4**, and real applications may be older still. A model behaves like the version it was built with. Record the exact node/function version found and label older-version behavior as legacy (`sourceRun.legacyNotes`).

Source base: `https://docs.appian.com/suite/help/26.10/` (abbreviated `…/`). Full entries: `docs/appian-reference/process-nodes-and-smart-services.md`.

## A. Hidden write paths and entry points

| Trap | Fact (source) | Inventory action |
|---|---|---|
| UI or API can write without a process | Most data, process, document and identity smart services have an `a!` function that runs in a `saveInto` or a Web API (e.g. `a!writeToDataStoreEntity`, `a!writeRecords`, `a!startProcess`, `a!completeTask`) (`…/Write_to_Data_Store_Entity_Smart_Service.html`, `…/Start_Process_Smart_Service.html`) | Treat each as a rule, a possible state transition and an entry point; list in 3e downstream effects |
| `a!completeTask` skips the task form | Completes another process's task, passing inputs (`…/Complete_Task_Smart_Service.html`) | State-machine bypass candidate (3c) |
| Start Process from a link or button is an entry point | `a!startProcessLink` and `a!startProcess` start processes from UI/API (`…/Start_Process_Link…`, `…/Start_Process_Smart_Service.html`) | Entry point list |
| Role changes at runtime | Add/Remove Group Members/Admins, Modify User/Folder/Process Security, Change User Type | Security matrix; flag privilege escalation (Change User Type) |
| Constants can change at runtime | Update Constant, Increment Constant (`…/Update_Constant_Smart_Service.html`) | Treat the constant as data/config, not code; need a persistent store or sequence in any new system |

## B. Write semantics (what "same result" means)

| Trap | Fact | Test it |
|---|---|---|
| Insert vs. update | Write to Data Store Entity inserts when the primary key is empty, otherwise updates | empty PK, existing PK, non-existing PK |
| Partial updates | Write Records updates only the fields provided; nulls are not written for omitted fields | update with omitted fields |
| Cascade | CDTs from the designer or XSD default to cascade ALL on child CDTs; deleting a parent can delete children | delete a parent with children |
| Hard deletes | Delete from Data Store Entities and Delete Records permanently delete (soft delete only via a flag the app writes) | delete, then read |
| Transactions | Write to Multiple Data Store Entities, Write Records and Delete Records are one transaction (all or nothing); separate nodes are not | force a failure mid-way |
| One row at a time | Data store writes are row by row; "Bulk inserts and updates are not supported" | volume tests |
| Stored procedures | Auto-commit defaults to **off**; changes are **not** auto-synced to record types; Query Database also not synced | check state after the call |
| Raw SQL | Query Database returns **10 rows by default**; one SELECT per node; multi-value variables capped at 1,000 | large result sets |

## C. Limits and silent defaults

| Item | Value (source) |
|---|---|
| MNI (multiple node instances) default maximum | 1,000 instances (`…/Process_Node_and_Smart_Service_Properties.html#multiple-instances`); subprocess and robotic MNI 150,000 (`…/looping.html`) |
| Empty or zero MNI count | process pauses by exception |
| Unattended node time limit | 60 minutes, then the process pauses |
| Synchronous Start Process | waits up to 30 s, then `onIncomplete` fires and the child keeps running |
| Start Process per node | 1,000 (10,000 with autoscale) |
| Activity chain | breaks after 10 minutes between attended tasks, more than 50 unattended nodes, a pause, a timer/rule/message event, or the user navigating away |
| Sync Records | 1,000 identifiers per call; an identifier missing in the source **deletes that record in Appian** |
| Records-powered components | show at most 5,000 rows |
| Read-only grid | default page size 10; query data needs `fetchTotalCount: true` |
| Export Process Report | 10,000 rows, 50 columns |
| Integration | request body 5 MB, response 5 MB; SQL integration 1,000 rows per result set |
| Process archiving | system default 7 days after completion; archived data is **not available to reports**; subprocesses do **not** inherit the setting; deleting leaves no audit trail (`…/Archiving_Processes.html`) |

## D. Control flow

| Trap | Fact | Test it |
|---|---|---|
| Gateway condition order | XOR/OR/Complex pages say conditions are evaluated "in bulk, without regard to the order" **and** "top-to-bottom"; overlapping conditions are therefore **unspecified** | overlapping conditions |
| Non-boolean gateway result | pauses the process (XOR, OR, Complex) | null/empty inputs |
| Joining gateways | with several incoming flows, XOR/OR/Complex let the first token through and wait for the others | parallel arrivals |
| Loop into a gateway | do not loop into a gateway; use an upstream activity (OR/XOR/Complex/Gateways pages) | any back-edge (3d) |
| Exception flow | one per activity; evaluated **before** the activity runs; on unattended nodes the order of activity vs. exception is not determined | timer expiry races |
| Escalations | levels start their timers only after the previous level fires | multi-level escalation |
| Rule event | re-evaluated when a referenced variable or constant changes; a non-boolean result counts as false; evaluated only once in autoscaled processes | variable changes |
| Messages are lost | Receive Message conditions false, process paused, or no listener: the message is discarded; the docs prefer Start Process | send before/after listen |
| Subprocess data | mapped values sync back only when the child's End Event fires, unless "Pass as reference"; reference lost on archive | child failure mid-way |
| Subprocess version | always runs the **latest published** child version, even if published after the parent started | republish during a run |
| Variable overwrites | node outputs are written at the end of the activity; evaluation order of outputs is not guaranteed; if one output errors, none are written; parallel branches share variables | parallel writes to one variable |

## E. Time, identity, permissions

| Trap | Fact | Test it |
|---|---|---|
| Time zone | process time zone (`pp!timezone`, optional initiator zone); dates and date-times display in the user's zone | users in different zones, DST |
| Run-as identity | unattended nodes run as the **initiator** or the **designer** with that user's permissions; Initiator-only users get mostly empty results from a synchronous Start Process | different run-as settings |
| Permission-dependent results | queries return only what the running user may see; "Any user can invoke any interface/rule/decision used by an interface or process they can access"; hiding a component does **not** secure the data | users of each role |
| Service accounts | portals, event consumers and web API keys run as service accounts | account permissions |
| Reassignment | default privilege is "Allow reject or reassign to anyone"; managers and above can always reassign | reassign tests |

## F. Integration behavior

| Trap | Fact |
|---|---|
| No auto retry | Call Integration does not pause on error and does not retry; check Success/Error outputs (`…/Call_Integration_Smart_Service.html`) |
| Partial retry | Call Web Service retries 503 and 408 automatically |
| Kafka | Publish Event is at-least-once and **not transactional** with other nodes; event consumers rerun the handler when a failed event is reprocessed (needs idempotency) |
| Secrets not exported | Connected system and integration secrets are blank in the export and come from the customization file |

## G. Data representation

| Trap | Fact |
|---|---|
| Floating point | the decimal input component stores a floating-point number; money needs a precision decision in the new data store |
| By-index components | By-index dropdowns, radios and checkboxes save a **1-based position**, not a value; the meaning depends on list order |
| Encrypted text | stays encrypted on the server and is decrypted only for display |
| File upload | uploads are temporary until the form is submitted; unsubmitted files are deleted after 30 days; limits 1 GB (10 MB in portals) |
| Process-variable-only data | lost when a process is archived or deleted (see C) |

## H. Version behavior

| Trap | Fact |
|---|---|
| Old nodes keep old behavior | many pages say to drag in a new node to upgrade; versioned names (`(23.2)`, `_24r3`, `_19r1`) are kept so existing models work |
| Version-dependent semantics | e.g. Cancel Process 17.3 errors on an already-closed process, the current one returns `fv!alreadyClosed`; Write Records 23.2 writes one record type only, 23.4 adds related records |
