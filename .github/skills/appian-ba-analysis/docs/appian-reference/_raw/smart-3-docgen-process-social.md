# Raw notes: smart services batch 3

Source index: https://docs.appian.com/suite/help/26.10/Smart_Services.html (fetched via curl, text extracted locally).

### Export Process Report to CSV (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Export_Process_Report_CSV_Smart_Service.html
- Definition: "The Export Process Report to CSV Smart Service allows designers to safely export large amounts of data from process reports." "The Smart Service returns a document in a CSV format."
- Function equivalent: a!exportProcessReportToCsv(); "This function will only execute inside a saveInto on a component or as part of a Web API."
- Attended / unattended: Attended or unattended (Compatible with autoscale: No)
- Inputs: Process Report, Filters, Report Context, New Document Name, New Document Description, Save in Folder, Document to Update, Include header, CSV Delimiter
- Outputs: New Document
- Permissions / requirements: not stated
- Changes data?: Creates a new document (stored in Save in Folder) or updates an existing document (Document to Update appends new contents at the end of the file; "A new version of this document will be created").
- Notes: Max 10,000 rows and 50 columns exported. Raw values left unformatted (use Excel variant for formatted values). Filters: either a LogicalExpression or a list of Filters, not both. Feature compatibility: Portals partially compatible (via integration and web API); Process Events partially compatible (if autoscale enabled); incompatible with offline interfaces, custom record fields, process reports, event consumer filters/handlers.

### Export Process Report to Excel (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Export_Process_Report_Excel_Smart_Service.html
- Definition: "The Export Process Report to Excel Smart Service allows designers to safely export large amounts of data from process reports." "The Smart Service returns a document in an Excel format."
- Function equivalent: a!exportProcessReportToExcel(); "This function will only execute inside a saveInto on a component or as part of a Web API."
- Attended / unattended: Attended or unattended (Compatible with autoscale: No)
- Inputs: Process Report, Filters, Report Context, New Document Name, New Document Description, Save in Folder, Document to Update, Include header, Sheet Name, Sheet Number, Starting Cell, Custom Cell Positions, Custom Cell Values
- Outputs: New Document
- Permissions / requirements: not stated (page states "Appian supports Excel 2007 and above" for Document to Update)
- Changes data?: Creates a new document or updates an existing one (new version created). Data in Starting Cell row and below is removed and overwritten; rows above remain.
- Notes: Max 10,000 rows and 50 columns. Appian "strongly recommends" using this in place of Export Portal Report to Excel (Excel Tools Plug-in). Sheet Name characters [ ] / \ ? * replaced with underscores. Supported formatting listed (column widths, frozen rows/columns, tab colors, sheet visibility, number/alignment/font/border/fill cell formatting); unsupported: charts, Excel formulas, filters on columns, formulas, images, links, macros. Feature compatibility same as CSV variant (Portals partial, Process Events partial if autoscale enabled, others incompatible).

### Export Data Store Entity to CSV (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Export_To_CSV_Smart_Service.html
- Definition: "The Export Data Store Entity to CSV Smart Service allows designers to export large datasets." "The Smart Service returns a document in a CSV format."
- Function equivalent: a!exportDataStoreEntityToCsv(); "This function will only execute inside a saveInto or a Web API."
- Attended / unattended: Attended or unattended (Compatible with autoscale: Yes *)
- Inputs: Data Store Entity, Selection, Aggregation, Filters, New Document Name, New Document Description, Save in Folder, Document to Update, Include Header, CSV Delimiter
- Outputs: New Document
- Permissions / requirements: not stated
- Changes data?: Creates a new document or updates an existing document (new contents appended at end; function docs: "a new version of this document will be created").
- Notes: Selection and Aggregation each accept up to 50 columns; specify Selection or Aggregation, not both (neither = all fields). Specify Selection to guarantee field order. Low-throughput only in autoscaled processes. Export relies on sorting by primary key in batches; Appian recommends exporting only from tables or materialized views (not database views) to avoid query timeouts. Feature compatibility: Portals partial, Process Events partial (if autoscale enabled), others incompatible.

### Export Data Store Entity to Excel (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Export_To_Excel_Smart_Service.html
- Definition: "The Export Data Store Entity to Excel Smart Service allows designers to safely export large datasets.The exported data can then be imported into other third-party applications." "The Smart Service returns a document in an Excel format."
- Function equivalent: a!exportDataStoreEntityToExcel(); "This function will only execute inside a saveInto or a Web API."
- Attended / unattended: Attended or unattended (Compatible with autoscale: Yes *)
- Inputs: Data Store Entity, Selection, Aggregation, Filters, New Document Name, New Document Description, Save in Folder, Document to Update, Include Header, Sheet Name, Sheet Number, Starting Cell, Custom Cell Positions, Custom Cell Values
- Outputs: New Document
- Permissions / requirements: not stated (Excel 2007 and above supported for Document to Update)
- Changes data?: Creates a new document or updates an existing one (new version created). Data at/below Starting Cell is removed and overwritten. Sheet Number set to a non-existing sheet "creates a new sheet in the Excel document".
- Notes: Appian "strongly recommends" using it in place of Export SQL to Excel (Excel Tools Plug-in). Selection/Aggregation accept up to 50 columns each; specify one or the other, not both. Date/Datetime filter values using todate(), now() or today() must be cast to the appropriate type (page gives a cast('type!{http://www.appian.com/ae/types/2009}Date', today()) example). Formatting: same supported/unsupported lists as the process report Excel export (unsupported: charts, Excel formulas, filters on columns, formulas, images, links, macros). Low-throughput only in autoscaled processes. Recommends exporting from tables or materialized views, not database views, to avoid query timeouts. Feature compatibility: Portals partial, Process Events partial (if autoscale enabled), others incompatible.

### HTML Doc From Template (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/HTML_Doc_From_Template_Smart_Service.html
- Definition: "The HTML Doc From Template smart service is used to generate an HTML document that is populated with process data."
- Function equivalent: none stated
- Attended / unattended: Unattended ("This smart service is always unattended"; can run as the user who initiated the process or as the person who published the Process Model). Compatible with autoscale: Yes *
- Inputs: no node-input table on page. Setup-tab fields: Template, Runtime Template (optional), Destination (create new / overwrite), New document name, New document description, Save in folder, Document to replace, substitution grid (Find in template document / Replace with; keys denoted with ### in the template)
- Outputs: New Document Created (page: "The ID of the document that was created or replaced is returned by the node")
- Permissions / requirements: Template from Appian Document Management with .html or .htm extension. If run as a user without adequate rights to the template, the document to replace, or the destination folder, "an error message is sent to the process administrator and the task is paused."
- Changes data?: Creates a new HTML document or overwrites an existing one.
- Notes: Page text says "The file encoding used is UTF-1." (verbatim) and also that HTML template files must be encoded in UTF-8 if Unicode is used; supports Unicode (UTF-8). Security note: substituting untrusted values can cause cross site scripting; "you must escape or encode the substitution values before merging them with the template document." Blank replacement removes the key. Runtime template keys need not match exactly but must be present in the base template. Low-throughput only in autoscaled processes.

### Open Office Writer Doc From Template (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Open_Office_Writer_Doc_From_Template_Smart_Service.html
- Definition: "The Open Office Writer Doc From Template Smart Service generates an Open Office Writer Document that is populated with process data." "This activity uses an Open Office Writer Doc template in .odt format."
- Function equivalent: none stated
- Attended / unattended: Unattended. Compatible with autoscale: Yes *
- Inputs: no node-input table on page. Setup-tab fields: Template, Runtime Template (optional), Destination, New document name, New document description, Save in folder, Document to replace, Replace with (keys enclosed in ###)
- Outputs: New Document Created (page: ID of the document created or replaced)
- Permissions / requirements: Template uploaded to a folder in Appian Document Management "that can be accessed by any user who may start the process". If run as a user without adequate rights to template/document to replace/folder: error message sent to process administrator and task paused.
- Changes data?: Creates a new document or overwrites an existing document.
- Notes: Page inconsistency: describes .odt templates, but the Template field row says "(Only documents that have a .docx extension are listed.)". Alternate templates "must use the same substitution keys" (overview) while the Runtime Template row says keys need not match exactly but must be present in the base template. Avoid filename characters / \ : ; < > " * ' ?. Substitution values can contain HTML tags (<i>, <b>) or &, <, >. Supports UTF-8. Low-throughput only in autoscaled processes.

### PDF Doc From Template (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/PDF_Doc_From_Template_Smart_Service.html
- Definition: "The PDF Doc From Template smart service is used to populate a form with process data and save the result as a PDF document." "This smart service uses a PDF form template, and allows you to populate the form with process data."
- Function equivalent: none stated
- Attended / unattended: Unattended. Compatible with autoscale: Yes *
- Inputs: no node-input table on page (inputs "initially configured using the Setup Tab"). Setup-tab fields: Template, Runtime Template (optional), Destination, New document name, New document description, Save in folder, Document to replace, substitution grid (Find in template document / Replace with)
- Outputs: New Document Created (page: ID of the document created or replaced)
- Permissions / requirements: Template must exist in Appian Document Management, .PDF extension, and "must be an Adobe Acrobat form, not a document." If run as a user without adequate rights to the template, document replaced, or folder (or if a file/folder no longer exists), "an error message is sent to the Process Administrator and the process is paused." A task exception is thrown at runtime if the template cannot be retrieved (no rights or missing).
- Changes data?: Creates a new PDF document or overwrites an existing one.
- Notes: Variable length fields not supported (not displayed); image fields not supported/recognized. Form fields listed numerically in order of appearance; no substitution keys required. If fields in a new template version are unchanged, uploading it updates all active processes; if fields differ, remap node inputs, republish the model, and edit all active processes. Quoted typed values show quotation marks on the form; expression literals do not. Blank = field replaced with a blank. Supports UTF-8. Low-throughput only in autoscaled processes.

### Text Doc From Template (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Text_Doc_From_Template_Smart_Service.html
- Definition: "The Text Doc from Template smart service creates or updates a document using process data and a text-based template file."
- Function equivalent: none stated
- Attended / unattended: Unattended. Compatible with autoscale: Yes *
- Inputs: no node-input table on page. Setup-tab fields: Template, Runtime Template (optional), Destination, New Document name, New document description, Save in folder, Document to replace, substitution grid (Find in template document / Replace with)
- Outputs: New Document Created (Document; "The ID of the document that was created or replaced.")
- Permissions / requirements: "The smart service initiator must have Author rights to the template document, the destination folder, and any document being replaced." Template must exist within Appian's document management. Insufficient rights: error message sent to process administrator and task paused.
- Changes data?: Creates a new document or overwrites an existing one.
- Notes: Supported file extensions listed: CSV, JSON, RTF, TXT, XLSX, XML; also "The file extension of the template is not restricted by the system." Templates must be UTF-8 if Unicode characters appear. Single-value variables give better results; multi-value variables are rendered as a semicolon-separated list; use joinarray(..., char(13) & char(10)) in a prior activity for one item per line. Keys use ###Key### in examples. Low-throughput only in autoscaled processes.

### MS Word 2007 Doc from Template (Document Generation)
- URL: https://docs.appian.com/suite/help/26.10/Word_Doc_from_Template_Smart_Service.html
- Definition: "The MS Word 2007 Doc from Template smart service generates a Microsoft Office 2007 (or Office 2010) Word document populated with process data." It "uses a Microsoft Word document template in .docx format."
- Function equivalent: none stated
- Attended / unattended: Unattended. Compatible with autoscale: Yes *
- Inputs: no node-input table on page. Setup-tab fields: Template, Runtime Template (optional), Destination, New document name, New document description, Save in folder, Document to replace, Replace with (substitution keys)
- Outputs: New Document Created (Document; "The ID of the document that was created or replaced.")
- Permissions / requirements: Template must be a .docx file uploaded to an Appian folder. "The smart service initiator must have Author rights to the folder holding the template.." (verbatim); without proper rights an error message goes to the process administrator and the process pauses (permission-errors section says the task is paused). Keys must pass Word spelling and grammar checks (use Ignore); formatting must be applied contiguously to the whole key.
- Changes data?: Creates a new document or overwrites an existing one.
- Notes: Plain-text substitution only; tip points to the Document Generator Advanced Plug-in for images, charts, tables, sections, conditional/repeating content, links, rich text, HTML and .pptx output. Do not use char(10)/char(13) for line breaks (Word ignores them; .docx needs XML markup such as <w:br/>). HTML tags and &, <, > in values are safely escaped. Supports UTF-8. Keys enclosed with ###. Low-throughput only in autoscaled processes.

### Cancel Process (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Cancel_Process_Smart_Service.html
- Definition: "The Cancel Process Smart Service allows you to halt all process flow and cancel all tasks associated with a process."
- Function equivalent: a!cancelProcess(); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." Parameters: processId, onSuccess, onError (fv!alreadyClosed available in onSuccess).
- Attended / unattended: Attended or unattended (Compatible with autoscale: No)
- Inputs: Process Id
- Outputs: Already Closed
- Permissions / requirements: "The user running the smart service must have administrator rights to the selected process." Without rights: error message for the process administrator and the process pauses.
- Changes data?: Cancels the specified process: all process flow stops, all tasks removed from users' task lists, end events do not execute; executing user listed in process history as having canceled it. Also cancels synchronous subprocesses running without autoscale (and their pending tasks).
- Notes: Already-canceled processes do not throw an error. Not canceled: synchronous subprocesses running with autoscale enabled; synchronous processes started with the Start Process smart service (and their pending tasks). Old version a!cancelProcess_17r3: updated so already canceled/completed process sets fv!alreadyClosed = true instead of throwing an error. Upgrade by dragging in a new node, matching config, deleting old node. Feature compatibility: Portals partial (integration + web API), Process Events partial (if autoscale enabled), others incompatible.

### Cancel Process (17.3) (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Cancel_Process_Smart_Service_17r3.html
- Definition: "The Cancel Process Smart Service allows you to halt all process flow and cancel all tasks associated with a process." Page: "This page contains information related to an old version of the Cancel Process Smart Service."
- Function equivalent: a!cancelProcess_17r3(); executable inside a saveInto on an Interface Component or as part of a Web API. Parameters: processId, onSuccess, onError.
- Attended / unattended: Attended or unattended (autoscale compatibility property not stated)
- Inputs: Process Id
- Outputs: none listed on page (no node outputs section)
- Permissions / requirements: administrator rights to the selected process; otherwise error to process administrator and process pauses.
- Changes data?: Cancels the specified process (flow stops, tasks removed from task lists, end events do not execute; executing user recorded in history).
- Notes: Old version; Appian recommends using the latest version. Page does not state the already-closed behavior (latest version adds fv!alreadyClosed / no error for already closed processes). Feature compatibility table same as latest (Portals partial, Process Events partial if autoscale enabled, others incompatible).

### Complete Task (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Complete_Task_Smart_Service.html
- Definition: "The Complete Task Smart Service allows you to complete a task belonging to another process from your current process."
- Function equivalent: a!completeTask(); executable inside a saveInto on an Interface Component or as part of a Web API. Parameters: taskId, taskInputs, onSuccess, onError.
- Attended / unattended: Attended or unattended; "When this smart service is attended, the form that the user sees is the form configured on the node, not the form for the specified task." (Compatible with autoscale: No)
- Inputs: Task Id, Task Inputs
- Outputs: none stated (no node outputs section)
- Permissions / requirements: "The user running the smart service must have rights to complete the selected task." Without rights: error message for the process administrator and the process pauses.
- Changes data?: Completes the target task in another process, passing Task Inputs values.
- Notes: Task Inputs dictionary must contain all required task parameters and may contain optional ones; if required ones are missing or any entry does not match a task parameter, the target task is not completed and this node pauses. Feature compatibility: Portals partial, Process Events partial (if autoscale enabled), others incompatible.

### Modify Process Security (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Modify_Process_Security_Smart_Service.html
- Definition: "The Modify Process Security Node allows you to specify the users or groups that can perform the following roles (for the active process instance)."
- Function equivalent: none stated
- Attended / unattended: Attended or unattended (Compatible with autoscale: No). If assigned, input values are typed by assigned users into a form; if unassigned, values must be specified for each node input.
- Inputs: Administrators, Editors, Viewers, Explicit Non Viewers
- Outputs: "This node does not return any values."
- Permissions / requirements: not stated
- Changes data?: Changes the security role assignments of the active process instance (process instance security otherwise inherited from the process model).
- Notes: "The user must log out and back in for any security changes to take effect." Roles table lists Process Administrator, Editor, Manager, Viewer, Initiator, Deny with permitted actions (e.g., Administrator can change security roles, modify in-flight, stop/pause/delete; Deny blocks all actions; Initiators cannot view reports generated from the process). Node inputs only cover Administrators, Editors, Viewers, Explicit Non Viewers. Feature compatibility table present on page.

### Start Process (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Start_Process_Smart_Service.html
- Definition: "This page provides guidance on how to use the Start Process Smart Service to initiate processes in your process models, interfaces, and web APIs. By default, processes initiated using this smart service are run asynchronously, meaning that the current process flow will continue without waiting for these processes to complete." Can also run synchronously to wait for data from the other process.
- Function equivalent: a!startProcess(processModel, processParameters, isSynchronous, onSuccess, onError, onIncomplete); "can be executed inside a saveInto on a Interface Component or as part of a Web API."
- Attended / unattended: Attended or unattended; when attended, the user sees the form configured on the node, not the start form of the target process model. Compatible with autoscale: Yes
- Inputs: no node-input table; Setup tab fields: Process Model, How Should This Process Run? (Asynchronously / Synchronously), Inputs (process parameters; function: processParameters map or dictionary), Enable activity chaining into the child process (checkbox, synchronous only); Outputs configured via Add Save Target (synchronous)
- Outputs: Process Info (ProcessInfo)
- Permissions / requirements: Deny or Not in Role Map: smart service errors, error message to process administrators, process not started. Initiator: process started, but when synchronous only processInfo.pp.id / pp.instanceUuid populated (other values null, pv empty). Viewer and above: all properties and pv values populated. For synchronous starts, permission is checked when the process completes.
- Changes data?: Starts new process instance(s) of the selected process model.
- Notes: Limits: up to 1,000 processes per node without autoscale, 10,000 with autoscale (by default). Process depth max: 1000 (autoscaled), 100 (non-autoscaled), single shared counter. Synchronous starts time out after 30 seconds (onIncomplete fires; child continues). onIncomplete fires on cancel, error, >30s, or initiator lacks view permission. Missing required or invalid parameters: process will not start. Map process variables containing record data are not included in fv!processInfo (mark Hidden or avoid). Activity chaining into child only if parent and child both autoscaled and child started synchronously; not available on a!startProcess(); 30-second timeout covers whole chain. Web APIs with isSynchronous true share a default pool of 200 concurrent HTTP requests. ProcessInfo property availability table (pp!id when autoscale not enabled; pp!instanceUuid when autoscale enabled). Old versions: a!startProcess_24r3 ("evolved to be compatible with autoscale and to allow processes to start synchronously"), a!startProcess_26r3 (fix: async start of a standard process with activity chaining made parent wrongly wait). Feature compatibility: Portals compatible; Event Consumer Event Handlers compatible; Process Events partial (if autoscale enabled); Event Consumer Filter Conditions incompatible; offline, custom record fields, process reports incompatible.

### Start Process (24.3) (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Start_Process_Smart_Service_24r3.html
- Definition: "This page contains information related to an old version of the Start Process Smart Service." "Processes initiated using this smart service are run asynchronously, meaning that the current process flow will continue without waiting for these processes to complete."
- Function equivalent: a!startProcess_24r3(processModel, processParameters, onSuccess, onError); executable inside a saveInto on an Interface Component or as part of a Web API.
- Attended / unattended: Attended or unattended (attended shows node form, not start form). Compatible with autoscale: Yes (as stated on page)
- Inputs: Process Model, Process Parameters
- Outputs: Process Info
- Permissions / requirements: Deny or Not in Role Map: errors, error message to process administrators "and pausing the process". Initiator: process started, only processInfo.pp.id populated. Viewer and above: all values populated.
- Changes data?: Starts a new process asynchronously.
- Notes: Old version; no isSynchronous/onIncomplete. Process Parameters is a Dictionary; missing required/unmatched entries mean the process will not start. Follows activity chaining: "completing only when the activity chain is complete or broken" and returns pv as of chain completion; long chains strongly discouraged; chained attended activity assigned to run-as user without opening form. onError only evaluates if the process fails to start. Feature compatibility same as current except as listed (Portals compatible, Event Handlers compatible, Filter Conditions incompatible).

### Start Process (26.3) (Process Management)
- URL: https://docs.appian.com/suite/help/26.10/Start_Process_Smart_Service_26r3.html
- Definition: "This page contains information related to an old version of the Start Process Smart Service." "By default, processes initiated using this smart service are run asynchronously ... You can also run processes synchronously if you need to wait for data from the other process."
- Function equivalent: a!startProcess_26r3(processModel, processParameters, isSynchronous, onSuccess, onError, onIncomplete); executable inside a saveInto on an Interface Component or as part of a Web API.
- Attended / unattended: Attended or unattended (attended shows node form). Compatible with autoscale: Yes
- Inputs: same Setup tab fields as current (Process Model, How Should This Process Run?, Inputs, Outputs save targets); no "Enable activity chaining into the child process" section on this page
- Outputs: Process Info (ProcessInfo)
- Permissions / requirements: same as current version (Deny/Not in Role Map errors and process not started; Initiator limited processInfo; Viewer and above full).
- Changes data?: Starts new process instance(s).
- Notes: Differences from current page: starting multiple processes described as using Multiple Node Instances (MNI) without autoscale and a looping flow with autoscale (no 1,000/10,000 limits stated); no child-process activity chaining option. Known issue: asynchronously starting a child process that uses activity chaining may make the parent wait for the chain to end; "resolved in the current version". New version details: "In Appian 26.4, the Start Process smart service was updated to fix a bug where asynchronously starting a standard (non-autoscaled) process with activity chaining caused the parent process to incorrectly wait..." Feature compatibility: Event Consumer Filter Conditions listed as Compatible (differs from current page, which lists Incompatible); Portals and Event Handlers compatible; Process Events partial.

### Follow Records (Social)
- URL: https://docs.appian.com/suite/help/26.10/Follow_Records_Smart_Service.html
- Definition: "The Follow Records Smart Service lets you easily and efficiently set one or more users to follow one or more records." "When a user follows a record, all news entries tagged with that record automatically appear in the user's news feed if the user has sufficient privileges to view them, regardless of whether the user is subscribed to the relevant feeds."
- Function equivalent: none stated
- Attended / unattended: Unattended (Compatible with autoscale: No)
- Inputs: Followers (User, required, multiple), Records (Record Identifier, required, multiple)
- Outputs: none stated
- Permissions / requirements: The run-as user "must have at least edit permission over the users specified in the Followers input field"; otherwise an alert goes to process administrators and the process pauses. The run-as user must also have at least view permission over the records in Records. If the run-as user lacks privileges over some records, or some followers lack at least view permission over some records, those configurations are ignored and not set, while the others are still configured.
- Changes data?: Sets users to follow records (creates follow relationships). Existing follow configurations are not overwritten; "nor is it possible to set users to unfollow records." Users must unfollow manually.
- Notes: none stated beyond the above (no deprecation, no feature compatibility table on page).

### Follow Users (Social)
- URL: https://docs.appian.com/suite/help/26.10/Follow_Users_Smart_Service.html
- Definition: "The Follow Users Smart Service lets you efficiently assign multiple users to follow others' posts in their News feeds."
- Function equivalent: none stated
- Attended / unattended: Unattended (Compatible with autoscale: No)
- Inputs: Followers (User, required, multiple), Followees (User, required, multiple)
- Outputs: none stated
- Permissions / requirements: If the user the node runs as (Process Designer or Process Initiator per Assignment tab) lacks at least view permission over each user in Followers and Followees, assignments cannot be created; alert sent to process administrators and the process pauses. A follower who lacks at least view permission over a followee cannot be assigned as a follower. Adheres to user profile visibility.
- Changes data?: Creates follower/followee relationships. Existing assignments are not overwritten; "nor is it possible to delete existing relationships." Users must unfollow manually.
- Notes: none stated (no deprecation, no feature compatibility table on page).

### Post Comment to Feed Entry (Social)
- URL: https://docs.appian.com/suite/help/26.10/Post_Comment_to_Feed_Entry_Smart_Service.html
- Definition: "The Post Comment to Feed Entry Smart Service allows you to automatically publish text originally entered by users outside of Tempo in a process application as a comment on a specified Tempo feed entry."
- Function equivalent: none stated
- Attended / unattended: Unattended (Compatible with autoscale: No)
- Inputs: Entry ID (Text, required), Message (Text, required), Author (User; Required column blank on page)
- Outputs: Comment Id
- Permissions / requirements: "The author for the smart service must have permission to post a comment to the specified feed entry." Otherwise error message for the process administrator and the process pauses. If Author is not specified, the user context on the Assignment tab is used; if the specified user lacks permission, the activity is paused by exception at runtime. Appian recommends not using the Administrator account as the author.
- Changes data?: Creates a comment on a Tempo feed entry. "Once posted, comments can only be deleted by system administrators." Same notifications as directly entered comments are triggered.
- Notes: Posts comments to Tempo messages, events, and system events; "they cannot post to hazards." Message maximum is 4,000 bytes; blank or over 4,000 bytes cancels the activity by exception at runtime. Comments are indistinguishable from comments posted directly by the same user. Best practices: comments should originate unaltered from text entered by the attributed author; do not use for auto-generated updates or recurring events; do not use with process models completable by a large number of users (excess comment history and notification emails).

### Post Event to Feed (Social)
- URL: https://docs.appian.com/suite/help/26.10/Post_Event_to_Feed_Smart_Service.html
- Definition: "The Post Event to Feed Smart Service allows you to automatically publish events to the News feed." "Use this activity when you want the information to list that it was posted by a specific user."
- Function equivalent: none stated
- Attended / unattended: Unattended (Compatible with autoscale: No)
- Inputs: Feed, Message, Attachments, Record Tags, User, Viewers, Personalization Group, Action Process, Action Instructions, Event Data
- Outputs: Entry Id
- Permissions / requirements: "The user designated to run this smart service must have permission to post an entry to the specified feed." Otherwise error message for the process administrator and the process pauses. At least one feed must be defined in the application. The run-as user sees the event in their news feed only if specified in Viewers.
- Changes data?: Creates a feed event entry. "Once posted, events can only be deleted by system administrators."
- Notes: Required inputs: Feed, Message. Message max 4,000 bytes; blank or over cancels the activity by exception. Viewers unspecified means all users can view; unfound user/group at runtime cancels by exception. Unfound Personalization Group cancels by exception. Action Process enables an "Open a Case" link on the entry; start forms of the target process are ignored; reserved parameters pv!feedEntryId, pv!feedMessage, pv!feedUser, pv!feedPubTime, pv!feedActionNotes (page also references pp!feedActionNotes); data cannot be passed directly from the posting process. Event Data is LabelValue (CDT), multiple. User defaults to the Assignment tab context; Appian recommends not using the Administrator account. Counterpart: Post System Event to Feed (attributed to a system/application). No feature compatibility table on page.

### Post Hazard to Feed Entry (Social)
- URL: https://docs.appian.com/suite/help/26.10/Post_Hazard_to_Feed_Entry_Smart_Service.html
- Definition: "This smart service activity allows your process to highlight process problems in the feed to facilitate rapid and collaborative exception handling." "The message displays an exclamation mark icon and appears with a shaded red background."
- Function equivalent: none stated
- Attended / unattended: Attended (Assignment Options; page also says "It runs without user input." and the user context can be specified on the Assignment Tab) (Compatible with autoscale: No)
- Inputs: Entry Id (Text, Yes), Message (Text, Yes)
- Outputs: Comment Id ("The system-generated ID number assigned to the hazard message.")
- Permissions / requirements: not stated
- Changes data?: Posts a hazard message against a feed entry (creates a hazard message with an ID).
- Notes: Entry Id takes the ID generated as output of a Post System Event to Tempo or Post Event to Tempo smart service. Message maximum 4,000 bytes; blank or over cancels the activity by exception at runtime. Not stated: deletion rules.

### Post System Event to Feed (Social)
- URL: https://docs.appian.com/suite/help/26.10/Post_System_Event_to_Feed_Smart_Service.html
- Definition: "The Post System Event to Feed Smart Service allows you to automatically publish system events from a designated source (such as your CRM or HR system) to the News feed." "Use this activity when you want the information to show it was posted by the system or a specific application."
- Function equivalent: none stated
- Attended / unattended: Unattended (Compatible with autoscale: No)
- Inputs: Feed, Message, Attachments, Record Tags, Icon, Source, Viewers, Personalization Group, Action Process, Action Instructions, Event Data
- Outputs: Entry Id
- Permissions / requirements: "The user designated to run this smart service must have permission to post an entry to the specified feed." Otherwise error message for the process administrator and the process pauses. At least one feed must be defined. The run-as user sees the event only if specified in Viewers.
- Changes data?: Creates a system event feed entry. "Once posted, system events can only be deleted by system administrators."
- Notes: Required inputs: Feed, Message, Source. Message max 4,000 bytes; blank or over cancels the activity by exception. Icon is a Document (system logo). Viewers unspecified means all users can view. Event Data is LabelValue (CDT) with Multiple = No on this page (Post Event page lists Yes). Action Process / Open a Case behavior and reserved parameters same as Post Event to Feed. Counterpart: Post Event to Feed (attributed to a specific user). No feature compatibility table on page.
