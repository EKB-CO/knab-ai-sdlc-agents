# Raw notes: smart services batch 1

Source index: https://docs.appian.com/suite/help/26.10/Smart_Services.html (26.10). Index "Function Name" column is quoted per service.

### Execute AI Agent (AI Agents)
- URL: https://docs.appian.com/suite/help/26.10/Execute_AI_Agent_Smart_Service.html
- Definition: "The Execute AI Agent smart service allows you to run a configured AI agent from within a process model, enabling you to seamlessly integrate generative AI capabilities into your automated workflows. Use this smart service to pass data to the agent and receive structured output."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: not stated
- Inputs: [Agent input variables] (one per agent input), Usage Groups
- Outputs: [Agent output variables] (one per agent output), Success, Error Message, Run Summary, Run ID, AI Actions Consumed
- Permissions / requirements: Setup tab Agent picker lists agents "you have access to"; selected agent must be a process agent (error otherwise). Usage Groups validated that each group exists. Model/provider configured on the agent design object (Advanced tab).
- Changes data?: not stated
- Notes: Appian 26.8 introduced a new node version (type-ahead picker, typed inputs/outputs); nodes created before 26.8 keep the previous configuration (Agent UUID, Agent Inputs/Agent Outputs maps), are not auto-migrated, cannot be converted in place. Does not support MNI. Required outputs not guaranteed / not validated for presence; output types validated and cast failure fails the smart service. Guardrail Block does not stop or fail the agent.

### Advanced IDP Tools (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Advanced_IDP_Tools_Smart_Service.html
- Definition: "The Advanced IDP Tools smart service lets you integrate the Advanced IDP Tools AI skill into your process, to help you tackle your most complex document processing challenges. This smart service takes content as its input, uses artificial intelligence models to process that content, and then returns a map of comprehensive data according to the tools selected in the AI skill."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes (with caution about degraded performance).
- Inputs: Document, Search queries, Usage Groups
- Outputs: AI Actions Consumed; plus a map of data per tool type selected in the AI skill (page describes: Text, Page Metadata, Expense Data, Key-Value Pairs, Checkboxes, Tables, Signatures, Search Queries outputs; exact node output names for these not stated)
- Permissions / requirements: Executing user doesn't need access to the AI skill, but without it some configuration options are unavailable. To view results, need permission to the content analyzed. Setup tab: Select AI Skill. AI skill must have at least one tool type; Search queries only usable when Search Queries tool selected in skill.
- Changes data?: not stated
- Notes: Accepts PDF, JPEG, PNG, TIFF (incl. multi-page TIFF). Activity chaining supported. Limits: 15 search queries, 200 chars per query/key, 20 PDF pages, 25 MB PDF, 10MB image/PDF page, 10K x 10K px. Up to 100 usage groups; empty = unattributed. AI Actions Consumed output available without updating node version.

### Classify Documents (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Classify_Documents_Smart_Service.html
- Definition: "The Classify Documents smart service lets you integrate your Document Classification AI skill into your process. This smart service takes documents as its input, uses custom artificial intelligence models to analyze those documents, and then returns a prediction of the document type."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes.
- Inputs: Documents, Confidence Threshold
- Outputs: Above Threshold, Below Threshold, Failed
- Permissions / requirements: Executing user doesn't need access to the AI skill; without it some configuration options are masked. Need permission to the document to view results. Uses the published model in the selected AI skill.
- Changes data?: not stated
- Notes: PDF input only. Max 100 MB total, 100 PDFs. Activity chaining not supported to or from. Classification is asynchronous. Documents may be stored in Appian or externally.

### Classify Emails (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Classify_Emails_Smart_Service.html
- Definition: "The Classify Emails smart service lets you integrate your AI skill into your process. This smart service takes emails as its input, uses custom artificial intelligence models to analyze those emails, and then returns a prediction of the email type."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes.
- Inputs: Emails, Confidence Threshold
- Outputs: Above Threshold, Below Threshold, Failed
- Permissions / requirements: Executing user doesn't need access to the AI skill; without it some configuration options are masked. Need permission to the email to view results. Uses published model in the selected AI skill.
- Changes data?: not stated
- Notes: EML input only; EML must include Date and From header lines. Max 100 MB, 100 EMLs. Activity chaining not supported. Classification asynchronous.

### Execute Generative AI Skill (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Execute_Generative_AI_Skill_Smart_Service.html
- Definition: "The Execute Generative AI Skill smart service lets you integrate your AI skill into your process. This smart service takes input and appends it to the prompt you created in the relevant AI skill."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes (with caution about degraded performance).
- Inputs: (vary by AI skill) Input Document, Input Email, Input Text, Input Spreadsheet, Runtime Prompt, Runtime Model, Enable Extended Thinking, Usage Groups
- Outputs: Success, Response, Model Thinking, Error Message, AI Actions Consumed, Model
- Permissions / requirements: Executing user doesn't need access to the AI skill; without it some configuration options are masked. Setup tab: Select AI Skill, Execution Mode (Standard / Long Running). Spreadsheet extraction requires a model that supports tool calling. Auto model selection requires models enabled for the provider by an administrator.
- Changes data?: not stated (page example shows a subsequent Write Records node saving data; the smart service itself is not stated to write)
- Notes: Execution modes: Standard (default; supports activity chaining; timeout 4.5 min, 1.5 min in autoscaled processes) and Long Running (no activity chaining; timeout 60 min). Page also contains contradictory sentence "You cannot use activity chaining when the node is running in standard mode." AI Skill Test button always runs standard mode. Previous version returned Input Tokens and Output Tokens; Usage Groups and AI Actions Consumed require dragging a new node (existing nodes keep previous version). Runtime Prompt replaces skill prompt and skill examples are not used. Invalid Runtime Model ID fails without fallback. Document limits per file type/mode (e.g. PDF text-only 25 MB/100 pages; TXT/MD/HTML/DOCX 4.5 MB; .doc unsupported); EML max 25 MB; spreadsheet: 10 MB, 2M cells, 40,000 rows, 200 columns, 100 sheets, 25 MB JSON response. Up to 100 usage groups. Limits retrievable via a!genAiModels().

### Extract from Document (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Extract_from_Document_Smart_Service.html
- Definition: "The Extract from Document smart service lets you integrate your AI skill into your process. This smart service takes a document as its input, uses machine learning models to analyze the data within the document, and then returns a map of the data it extracted based on the structure you defined in the skill."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes.
- Inputs: Document, Confidence Threshold, Usage Groups
- Outputs: Doc Extraction Id, Extracted Data, Confidence Scores, AI Actions Consumed
- Permissions / requirements: Executing user doesn't need access to the AI skill; without it some configuration options are masked. Need permission to the document to view results.
- Changes data?: not stated
- Notes: Activity chaining not supported. PDF up to 15 pages or 7 MB, larger fails. Cannot extract from RC4 encrypted PDFs in GovCloud. Recommended min 8pt font, 150 DPI. Extraction asynchronous. Output can be cast to CDTs or record types. Doc Extraction Id feeds Reconcile Doc Extraction. Up to 100 usage groups.

### Reconcile Doc Extraction (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Reconcile_Doc_Extraction_Smart_Service.html
- Definition: "The Reconcile Doc Extraction node allows you to assign an interface to review and update extracted data from a doc extraction run, started by the started by the Extract from Document smart service, which leverages the Document Extraction AI Skill." (sic, duplicated words on page)
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No.
- Inputs: Document Extraction Id, Title, Submit Button Label, Mark As Invalid Button Label
- Outputs: Reconciled Data, Is Submit, Is Invalid
- Permissions / requirements: Reconciliation interface can only be accessed by a user who has permissions to the original document.
- Changes data?: not stated
- Notes: Page property says "Category: Document Management" (index lists under AI Skills). New inputs in 23.2; older nodes must be removed and replaced. Appian deletes document extraction runs after 30 days or when total data surpasses 10 GB (uploaded documents not deleted).

### Redact Document (AI Skills)
- URL: https://docs.appian.com/suite/help/26.10/Redact_Document_Smart_Service.html
- Definition: "The Redact Document smart service permanently removes sensitive information from a PDF document using the rules configured in a Document Redaction AI skill. The Redact Document smart service takes a PDF as its input, detects sensitive text using the skill's keyword, regular expression, and semantic rules, and returns an image-only PDF with the detected text permanently removed."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: No.
- Inputs: Document, Folder, Usage Groups, Semantic Instructions, Keywords, Regex Patterns
- Outputs: Redacted Document, Matches, Success, Error Response, AI Actions Consumed, Model
- Permissions / requirements: Process starter doesn't need access to the AI skill; without it some configuration options are masked. To view the redacted document, the starter must have permission to the input document and to the folder where the redacted document is saved. Setup tab: select a Document Redaction AI skill.
- Changes data?: Saves a new document named redacted_<original-name>.pdf to the specified folder (image-only PDF); Matches output is a document (JSON details).
- Notes: Semantic Instructions/Keywords/Regex Patterns override skill rules at runtime. Limits: input 10 MB, 25 pages, output 25 MB, 100 keywords (200 chars each), 100 regex patterns (200 chars each), semantic instructions 150,000 chars. Every execution consumes AI Actions; semantic matching consumes more. Redacts union of all active methods. Fails if input exceeds limits.

### Execute Process Report (Analytics)
- URL: https://docs.appian.com/suite/help/26.10/Execute_Process_Report_Smart_Service.html
- Definition: "This activity reads a process report and saves the result(s) into a process variable. The process report must already exist within Appian."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: No.
- Inputs: not stated as node inputs; Setup tab fields: Report, Max Rows, Context, Additional Filters (Column, Operator, Filter Value)
- Outputs: one node output per column returned by the report (names = report columns)
- Permissions / requirements: Running user must have at least Viewer rights to the process report; otherwise error to process administrator and process pauses. Report must be a saved process report (.arf).
- Changes data?: Saves results into process variables (stored as / at index / appended to list); nothing else stated.
- Notes: Only first element saved when a cell holds multiple values. Analytics engine data may lag execution engines; page suggests delaying (chained user input form, looped subprocess, or timer). Suggested use in a subprocess to retain archival data so parent can be deleted.

### Increment Constant (Business Rules)
- URL: https://docs.appian.com/suite/help/26.10/Increment_Constant_Smart_Service.html
- Definition: "The Increment Constant Smart Service allows you to increase or decrease the value of a constant by a specified interval of type Number (Integer). The node returns an "Updated Constant Value" of type Number (Integer) on the Output tab."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: "Yes *" (asterisk as on page; see usage note).
- Inputs: Constant, Increment By
- Outputs: Updated Constant Value (named in the overview text; no outputs table on page)
- Permissions / requirements: Only users with permissions to update the specified constant can execute it; otherwise error to process administrator and process pauses. Constant must be of type Number (Integer). Do not select the constant from the Rules and Constants tab in the Expression Editor.
- Changes data?: Increases/decreases the constant's value (positive increases, negative decreases). Does not create a new version of the constant; if multiple versions exist, only the latest is modified.
- Notes: Recommended instead of Update Constant for global counters. Not intended for high throughput; use at low frequency in autoscaled processes.

### Update Constant (Business Rules)
- URL: https://docs.appian.com/suite/help/26.10/Update_Constant_Smart_Service.html
- Definition: "The Update Constant Smart Service allows you to change the value of a constant in a process to a specified value of any type. The smart service uses the context specified in the Assignment tab of the process model and creates a new version of the constant with the new value."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: "Yes *" (asterisk as on page; see usage note).
- Inputs: Constant, New Value, Create New Version
- Outputs: none ("there is no actual output")
- Permissions / requirements: Only users with permissions to update the specified constant can execute it; otherwise error to process administrator and process pauses. Do not select the constant from the Rules and Constants tab in the Expression Editor.
- Changes data?: Changes the value of one constant at a time. Overview says it creates a new version; the Create New Version input says if false (default) no new version is created, if true a new version is created (page text is inconsistent on this).
- Notes: Recommends Increment Constant for global counters. Not intended for high throughput; use at low frequency in autoscaled processes.

### Send E-Mail (Communication)
- URL: https://docs.appian.com/suite/help/26.10/Send_Email_Smart_Service.html
- Definition: "The Send E-Mail smart service is used to send an email to one or more recipients. The message body of the email supports HTML, in addition to normal text."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: Yes (with caution about degraded performance).
- Inputs: no node-inputs table on page; Setup tab fields: From (Process, Process Model, Process Initiator, Process Designer, Custom Sender with Sender Display Name and Sender Email Address), To, Cc, Bc, Attachments, Reply To, Subject, Priority, Message Body (typed text with header/footer templates, or base template + Runtime Template with substitution keys "###key name###")
- Outputs: Users with invalid email addresses, Invalid email addresses (Error Log Outputs); Valid To email addresses, Valid Cc email addresses, Valid Bcc email addresses (Additional Outputs); any expression can also be a node output
- Permissions / requirements: Data not encrypted. Note: use "Run as whoever designed this process model" if the email starts another process model. Node pauses with exception if the run-as user cannot view members of a recipient group, attachment expression returns no document, user lacks permission to attachments or template, template missing, or addresses/To-Cc-Bcc expressions can't be resolved (then notification to process administrators and initiator). With OAuth 2.0 enabled (Admin Console Email page), Exchange Online requires From to match the authorized mailbox, else message rejected; original From retained as Reply-To. Custom sender: use authorized "from" domain; SPF/DKIM/DMARC recommended. Base/runtime templates must be .txt or .html.
- Changes data?: Sends an email (with optional attachments). Nothing else stated.
- Notes: Wrap user-entered process variables in stripHtml() in message body to avoid malicious HTML. Emails to other Appian Cloud recipients stay in Appian's private network; mixed Cloud and external recipients must be split into separate nodes. Emails larger than the mail server allows fail without error notification or exception. Bounces not handled automatically (can go to custom sender or custom SMTP server). Recipients of Personal/Restricted/High-privacy groups shown as "Undisclosed Recipients". Runtime template keys not in base template returned as is; invalid runtime template ID falls back to base template.

### Send Push Notification (Communication)
- URL: https://docs.appian.com/suite/help/26.10/Send_Push_Notification_Smart_Service.html
- Definition: "The Send Push Notification smart service is used to send notifications to one or more Appian Mobile application users. You can specify a title, a message, and a link to open when users tap on the notification."
- Function equivalent: a!sendPushNotification() (syntax: a!sendPushNotification( recipients, title, body, link, onSuccess, onError )); "This function will only execute inside a saveInto." Feature compatibility: Portals partially compatible (via integration and web API); incompatible with Offline Interfaces, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events (start/timer event nodes), Event Consumer Filter Conditions and Event Handlers.
- Attended / unattended: Assignment Options: Unattended. Compatible with autoscale: No.
- Inputs: Recipients, Title, Body, Link
- Outputs: not stated
- Permissions / requirements: Mobile push notifications only available on Appian Cloud, encrypted end-to-end. Example note: recipient users need the server account configured on the Appian Mobile iOS/Android app and to have previously logged in. Supported link types: a!newsEntryLink(), a!pageLink(), a!processTaskLink(), a!recordLink(), a!reportLink(), a!userRecordLink().
- Changes data?: Sends a push notification to Appian Mobile users (duplicate recipients get one notification). Nothing else stated.
- Notes: Title truncated starting at 49 chars and body at 140 chars on some devices. Max recipients defaults to 100 (adjustable via the maximum notification recipients setting). Process pauses at node with exception if an expression is invalid, a required field resolves to null/empty, or link type unsupported. Function parameters onSuccess / onError accept saves or HTTP response.

### Call Integration (Integrations & APIs)
- URL: https://docs.appian.com/suite/help/26.10/Call_Integration_Smart_Service.html
- Definition: "The Call Integration smart service allows you to call any integration object from within your process model. This is particularly important for integrations that modify data since they cannot be called in expressions elsewhere in your model."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: Yes.
- Inputs: the selected integration's inputs appear automatically as node inputs (names depend on the integration; refreshed on next view of Data tab)
- Outputs: Success, Result, Error
- Permissions / requirements: Setup tab: Select Integration, Edit Integration (View Integration for viewer access), Create HTTP Integration. Custom node icon requires the integration to use a connected system with a system logo, and at least viewer access to the integration, connected system and logo document (else default icon).
- Changes data?: depends on the integration called (page says it is for integrations that modify data); for Salesforce add/update/delete, changes auto-sync in record types sourced from that Salesforce object; changes to other web services are not automatically synced (use Sync Records smart service), but synced at next scheduled/manual sync.
- Notes: Does not pause by exception on integration error; use Success/Error outputs. Does not automatically retry failed requests. For Appian RPA integrations the page points to the Execute Robotic Task smart service. Dragging an integration object onto the canvas auto-creates and preconfigures the node.

### Call Web Service (Integrations & APIs)
- URL: https://docs.appian.com/suite/help/26.10/Call_Web_Service_Smart_Service.html
- Definition: "The Call Web Service Smart Service allows you to integrate data from web services within your process and automatically create a custom data type with it. This allows for more flexible mapping of web service inputs and outputs."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No. (If per-user credentials of the assignee are selected for UsernameToken, node must be attended or pauses by exception.)
- Inputs: Pause Node on HTTP Error (default true); plus inputs generated from the web service operation's custom data types (names depend on the service). Setup tab fields: WSDL URL, dynamic WSDL URL, Authentication required (Username, Password, Domain), HTTP Header, Service, Endpoint, Binding, Operation, WSDL Policy / Custom Username Token / Use Predefined Credentials.
- Outputs: HTTP Error Occurred, HTTP Status Code (default); others depend on the web service
- Permissions / requirements: Must be a member of the Process Model Creators group to configure the WSDL URL. Proxy can be enabled in Admin Console. Client certificates / trusted server certificates uploaded in Admin Console. Supported auth: basic, digest, NTLM, WS-Security UsernameToken 1.0/1.1; SAML, LDAP, x509 etc. not supported. WSDL 1.1 and 2.0, SOAP 1.1 and 1.2, RPC/literal or Document/literal (RPC/encoded not supported); validated against WS-I Basic Profile 1.1. Only HTTP 1.0 supported by the node. Data encrypted only over HTTPS.
- Changes data?: Calls external web service (effect depends on service); creates custom data types (CDTs) from the WSDL when the node is configured and the model saved and published. Refresh Services updates existing data types and their dependents (dependent data stores' schema not updated).
- Notes: 503 or 408 errors are automatically retried. Unsupported: RESTful APIs without WSDL, attachments, RPC/Encoded, xsd:union, choice groups, substitution groups, mixed content, notification/solicit-response operations, unsupported WS-Policy. XSD enumerations, simple types with attributes, occurrence constraint lists are ignored in CDTs. Only one Appian process model per installation can be consumed as a web service. Never delete WSDL data types. .NET DataSet can map to Text with xpathsnippet(). Large data sets: use a subprocess and archive/delete it.

### Invoke SAP BAPI (Integrations & APIs)
- URL: https://docs.appian.com/suite/help/26.10/Invoke_SAP_BAPI_Smart_Service.html
- Definition: "The Invoke SAP BAPI Smart Service allows designers to safely invoke BAPIs with side effects in process."
- Function equivalent: a!sapInvokeWithCommit() (per index). Page states: "The a!sapInvokeWithCommit() smart service function has been deprecated, and will be removed in a future release of Appian. Use an HTTP connected system to integrate with SAP instead." Page example uses it in a button saveInto with onSuccess/onError (fv!result, fv!errorTitle).
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No.
- Inputs: Scs External System Key, Use Per User Credentials, Hostname, Clientnumber, System Number, Bapi, Import Parameters, Table Parameters, Connection Properties, Commit Transaction
- Outputs: Success, Result, Error
- Permissions / requirements: Credentials from Third Party Credentials admin console page (Scs External System Key; per-user or site-wide credentials). Needs SAP host (ASHOST), client number, system number, BAPI name.
- Changes data?: Invokes a SAP BAPI "with side effects"; page says it enables unattended write calls to SAP; Commit Transaction (default true) executes a standard BAPI Transaction Commit (set false for a BAPI with built-in commit). Specific data changed depends on the BAPI.
- Notes: Result must be stored into a CDT process variable or the data field of a DataSubset using a!dataSubset(). For BAPI calls outside a process (e.g. on an interface), page says use an HTTP connected system. Function deprecation as above; the page does not itself label the node deprecated (index title has no [Deprecated] tag).

### Publish Event (Integrations & APIs)
- URL: https://docs.appian.com/suite/help/26.10/Publish_Event_Smart_Service.html
- Definition: "The Publish Event smart service publishes an event to a topic on an external Apache Kafka broker from within a process model. The node uses an Apache Kafka Connected System for authentication and connection details, and supports JSON and Text event formats."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: Yes.
- Inputs: Body, Body Format, Key, Partition (Setup tab, not on Data tab: Connected System, Topic)
- Outputs: Success, Error, Published Partition, Published Offset
- Permissions / requirements: Page banner: capabilities are in Appian's advanced and premium capability tiers; usage limits may apply. Requires an Apache Kafka Connected System with valid connection details/credentials; Topic is a Text constant (can be changed in import customization). The initiator (or run-as user in unattended mode) must have access to the connected system and its stored credentials. Compatible with any Kafka-compliant broker (e.g. AWS MSK, Confluent Kafka).
- Changes data?: Publishes an event to a Kafka topic on an external broker. Not transactional with other nodes: earlier writes not rolled back if publish fails; published event not retracted if later nodes fail.
- Notes: Executes synchronously (blocks until broker acknowledges or error). At-least-once delivery (all in-sync replicas confirm). Built-in retry for two minutes before timing out with error. Errors are caught and written to Success/Error outputs; node always completes (process does not pause by exception). Body Format valid values "JSON" (default) or "TEXT"; JSON validated as well-formed. Explicit partition overrides key hashing. Complements event consumers.

### Execute Robotic Task (Robotic Tasks)
- URL: https://docs.appian.com/suite/help/26.10/Execute_Robotic_Task.html
- Definition: "Appian RPA customers can initiate robotic tasks in their Appian process models. The Execute Robotic Task smart service streamlines the integration and executes the robotic task synchronously in the context of the overall process model."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No.
- Inputs: the robotic task's parameterized variables (names depend on task); Preferred Robot (shown when "Execute on a specific robot" selected). Setup tab fields: Robotic Task, Preferred Robot, Set Retries.
- Outputs: Success, ExecutionId, Status, Variables, Retries, FailureSection
- Permissions / requirements: Applies solely to Appian RPA (separate on order form). The process compares permissions required for the robotic task with permissions of the user initiating the process; no additional permissions to configure. Task search lists only robotic task design objects where you have at least viewer permission. Robot must be part of a robot pool.
- Changes data?: not stated (runs a robotic task; Variables output holds task variables)
- Notes: Page says a new version of this smart service was made available in Appian 24.1, configuring robotic tasks directly in the node without connected systems or integration rules. Retries up to 5. Status values ENQUEUED, RUNNING, SUCCESS, FAILURE, ABORTED (smart service status PENDING / DONE / FAILED). Robotic task keeps running in background if process paused; pause/cancel via Appian RPA console. If node canceled/deleted, a launched task not yet executing is canceled. Node times out after 96 hours with error and removes the task from queue.

### Execute Robotic Task (23.4) (Robotic Tasks)
- URL: https://docs.appian.com/suite/help/26.10/Execute_Robotic_Task_23r4.html
- Definition: "Appian RPA customers can initiate robotic tasks in their Appian process models. The Execute Robotic Task smart service streamlines the integration and executes the robotic task synchronously in the context of the overall process model."
- Function equivalent: none stated (index: "Not available for this smart service.")
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: not stated.
- Inputs: the selected integration's inputs (names depend on the integration). Setup tab fields: Select Integration, Edit Integration, Create RPA Integration, Set Retries.
- Outputs: Success, ExecutionId, Status, Variables, Retries, FailureSection, Error
- Permissions / requirements: Applies solely to Appian RPA. Calls the Execute Robotic Task integration set up using an Appian RPA Connected System object; executes using the connected system's service account, not the process initiator. Integration must use the Execute Robotic Task operation.
- Changes data?: not stated
- Notes: Version variant using an RPA integration (page does not label it deprecated; it says only 23.4 in the title). For asynchronous execution the page says to call the integration with the Call Integration smart service. Set Retries: dropdown "up to 1"; expression editor must evaluate to an integer between 0 and 5 inclusive (page text as stated). Task continues in background if process paused, cancelled or deleted. Node times out after 96 hours with error; queued task removed.

### Start Rule Tests (All) (Test Management)
- URL: https://docs.appian.com/suite/help/26.10/Start_Rule_Tests_All_Smart_Service.html
- Definition: "The Start Rule Tests (All) smart service executes the test cases configured for all expression rules within an Appian system. To limit the testing to specific applications, see Start Rule Tests (Applications)."
- Function equivalent: a!startRuleTestsAll( onSuccess, onError ); page says it executes tests "from web APIs and Interfaces" (example uses it in a button saveInto; returns Save). onSuccess exposes fv!testRunId. Feature compatibility: Portals partially compatible (via integration and web API); Process Events partially compatible (if autoscale enabled, can configure a supported process event node such as start or timer event); incompatible with Offline Interfaces, Sync-Time and Real-Time Custom Record Fields, Process Reports, Event Consumer Filter Conditions and Event Handlers.
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No.
- Inputs: none stated (no node inputs listed)
- Outputs: Test-run ID
- Permissions / requirements: Executes only tests for expression rules where the user has at least viewer rights. In a process model, the user context can be adjusted on the Assignment tab; from a web API, different credentials can be specified. a!testRunStatusForId() / a!testRunResultForId() can only be used by the user who initiated the test; administrator-type users can fetch results for all users.
- Changes data?: not stated (starts an asynchronous test run and returns a test-run ID)
- Notes: Asynchronous; returns test-run ID immediately. Status via a!testRunStatusForId() (page example loops until status COMPLETE with 1-minute delay), results via a!testRunResultForId().

### Start Rule Tests (Applications) (Test Management)
- URL: https://docs.appian.com/suite/help/26.10/Start_Rule_Tests_Applications_Smart_Service.html
- Definition: "The Start Rule Tests (Applications) Smart Service executes the test cases configured for all expression rules in the specified Appian application(s). To test all expression rules within Appian, see Start Rule Tests (All)."
- Function equivalent: a!startRuleTestsApplications( applications, onSuccess, onError ); page says it executes "from web APIs and interfaces"; returns Save. onSuccess exposes fv!testRunId. Feature compatibility same as Start Rule Tests (All): Portals partially compatible (via integration and web API); Process Events partially compatible (if autoscale enabled); incompatible with Offline Interfaces, Sync-Time and Real-Time Custom Record Fields, Process Reports, Event Consumer Filter Conditions and Event Handlers.
- Attended / unattended: Assignment Options: Attended or unattended. Compatible with autoscale: No.
- Inputs: applications (Application, required, multiple)
- Outputs: Test-run ID
- Permissions / requirements: Executes only tests in applications and expression rules where the user has at least viewer rights (results available for all applications other than those without viewer rights). User context adjustable on Assignment tab in a process model; web API can specify different credentials. Status/results functions only by the initiating user; administrator-type users can fetch results for all users.
- Changes data?: not stated (starts an asynchronous test run and returns a test-run ID)
- Notes: Page property says "Category: Business Rules" (index lists it under Test Management). Null applications input raises runtime error; deleted application raises runtime error; empty applications array runs as if the "startTestsAll" smart service was called; null element in array raises runtime error. Asynchronous; status via a!testRunStatusForId(), results via a!testRunResultForId().
