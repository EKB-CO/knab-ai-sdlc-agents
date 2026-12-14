# Raw notes: smart services batch 4, document management

Source index: https://docs.appian.com/suite/help/26.10/Smart_Services.html (version 26.10). All pages fetched as raw HTML.

Common to all pages in this batch unless noted: each page states "Category: Document Management". Each page except Return External Document has a "Feature compatibility" table with identical content: Portals = Partially compatible ("Can be used with Appian Portals if it is connected using an integration and web API."); Offline Interfaces, Sync-Time Custom Record Fields, Real-Time Custom Record Fields, Process Reports, Event Consumer Filter Conditions, Event Consumer Event Handlers = Incompatible; Process Events = Partially compatible ("If autoscale is enabled, can be used to configure a supported process event node (such as a start event or timer event).").

"Low throughput" note (where marked below): page has usage consideration "Run at low throughput in autoscaled processes": "This smart service is not intended for high-throughput usage and should only be used at low frequency in processes with autoscale enabled."

### Create Folder (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Create_Folder_Smart_Service.html
- Definition: "The Create Folder smart service allows you to create a folder to store files within the Appian file system. The Modify Folder Security Smart Service allows you to specify user rights for the folder."
- Function equivalent: a!createFolder( name, parentFolder, parentKnowledgeCenter, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." onSuccess exposes fv!folder (Folder).
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes
- Inputs: Parent Knowledge Center, Parent Folder, New Folder Name (required). Page: "specify values for either the Parent Knowledge Center node input, or the Parent Folder node input. You cannot specify both."
- Outputs: The created folder (Folder) / AC!NewFolder
- Permissions / requirements: not stated
- Changes data?: creates a folder ("returns the folder object that was created")
- Notes: Folder names cannot contain \ / ; : " | ? ' > < * ]. If created with an invalid name, an alert is sent to configured alert recipients; you must change the name and re-execute the unattended create folder node.

### Create Knowledge Center (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Create_Knowledge_Center_Smart_Service.html
- Definition: "The Create KC smart service node allows you to create a knowledge center and configure its security from a process." (Context: "A knowledge center is a second-level container in Appian Document Management (below Communities). All folders and files are stored in knowledge centers.")
- Function equivalent: a!createKnowledgeCenter( name, description, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." onSuccess exposes fv!knowledgecenter (KnowledgeCenter).
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes * (low throughput note). If assigned, input values are collected from a form.
- Inputs: Knowledge Center Name (required), Knowledge Center Description
- Outputs: The created knowledge center (Knowledge Center)
- Permissions / requirements: not stated
- Changes data?: creates a knowledge center and configures its security (per definition)
- Notes: Low throughput note. Old version a!createKnowledgeCenter_17r4: "The securityLevel has been removed in the Appian 18.1 release. Knowledge center security is managed completely by normal object security." Upgrade: drag in a new node, configure matching settings, delete the old node.

### Create Knowledge Center (17.4) (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Create_Knowledge_Center_Smart_Service_17r4.html
- Definition: "The Create KC smart service node allows you to create a knowledge center and configure its security from a process."
- Function equivalent: a!createKnowledgeCenter_17r4( name, description, securityLevel, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." onSuccess exposes fv!knowledgecenter.
- Attended / unattended: Attended or unattended. Compatible with autoscale: not stated
- Inputs: Parent Community, Knowledge Center Name (required), Knowledge Center Description, Security Level (Deprecated) (required, Number)
- Outputs: The created knowledge center (Knowledge Center)
- Permissions / requirements: not stated
- Changes data?: creates a knowledge center and configures its security
- Notes: Older version of Create Knowledge Center (superseded per main page in 18.1, securityLevel removed). securityLevel (Deprecated): valid values "HIGH" (default), "MEDIUM", "LOW". Function parameter table lists securityLevel type as Text while node input type is Number (as stated).

### Delete Document (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Delete_Document_Smart_Service.html
- Definition: "The Delete Document node allows you to select a document and then completely remove it from a Knowledge Center or Folder, as well as the server file system."
- Function equivalent: a!deleteDocument( document, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes
- Inputs: Document (required)
- Outputs: not stated
- Permissions / requirements: "You must be a System Administrator, a member of the Document Administrators group, a Knowledge Center Administrator, a Folder Administrator, or the person who uploaded the document in order to execute the activity." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: deletes the document from KC/Folder and the server file system
- Notes: none stated

### Delete Folder (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Delete_Folder_Smart_Service.html
- Definition: "The Delete Folder node allows you to select a folder and then completely remove it from the system, along with its sub-folders."
- Function equivalent: a!deleteFolder( folder, deleteSubfolders, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto parameter on an interface component or as part of a Web API." deleteSubfolders Boolean, default false.
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Folder (required), Delete Subfolders (required, Number)
- Outputs: not stated
- Permissions / requirements: "Only a System Administrator, Knowledge Center Administrator, or a Folder Administrator (such as the user who created the folder) can perform this task." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: deletes the folder (and sub-folders when deleteSubfolders true)
- Notes: Low throughput note.

### Delete KC (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Delete_KC_Smart_Service.html
- Definition: "The Delete KC node allows you to select a Knowledge Center and then completely remove it from the system, along with any child folders."
- Function equivalent: a!deleteKnowledgeCenter( knowledgeCenter, deleteSubfolders, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a component or as part of a Web API." deleteSubfolders Boolean, default false.
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Knowledge Center (required), Delete Children (required, Number)
- Outputs: not stated
- Permissions / requirements: "You must be a System Administrator, a member of the Document Administrators group, or Knowledge Center Administrator to complete this task." Insufficient rights displays an error message and pauses the process.
- Changes data?: deletes the knowledge center (and child folders)
- Notes: Low throughput note.

### Edit Document Properties (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Edit_Document_Properties_Smart_Service.html
- Definition: "The Edit Document Properties node allows you to update the name and description of a selected document."
- Function equivalent: a!editDocumentProperties( document, name, description, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Document (required), Name, Description
- Outputs: not stated
- Permissions / requirements: "you must have either Editor or Administrator rights for the folder where the document is located." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: updates document name and description
- Notes: Low throughput note.

### Edit KC Properties (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Edit_KC_Smart_Service.html
- Definition: "The Edit KC node lets you update the name, description and/or expiration date of a selected Knowledge Center."
- Function equivalent: a!editKnowledgeCenterProperties( knowledgeCenter, name, description, expirationDays, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." expirationDays: Number (Integer), "The number of days after which documents in the selected knowledge center will expire."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Knowledge Center (required), Name, Description, Expiration Days
- Outputs: not stated
- Permissions / requirements: "you must be a System Administrator, a member of the Document Administrators group, or a Knowledge Center Administrator." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: updates KC name, description, expiration (days)
- Notes: Low throughput note. "The default file-expiration interval is 10000 days." When modifying expiration, enter number of days until it expires, not a date. Changes (such as a new name) "might not be visible until you have refreshed the page."

### Lock Document (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Lock_Document_Smart_Service.html
- Definition: "The Lock Document node allows you to select and check out a document so that no one else can upload a new version until it has been unlocked."
- Function equivalent: a!lockDocument( document, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Document (required)
- Outputs: not stated
- Permissions / requirements: "Only a System Administrator, a member of the Document Administrators group, a Knowledge Center Administrator, or the person who created the lock can break it." (Requirement to execute the lock itself: not stated.)
- Changes data?: locks (checks out) the document so no one else can upload a new version
- Notes: Low throughput note.

### Modify Folder Security (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Modify_Folder_Security_Smart_Service.html
- Definition: "The Modify Folder Security smart service allows you to select a user to be added to a specified folder as a reader, author, and/or administrator."
- Function equivalent: a!modifyFolderSecurity( folder, readers, authors, administrators, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." readers/authors/administrators typed List of User or Group.
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Folder (required), Readers, Authors, Administrators (People, multiple)
- Outputs: not stated
- Permissions / requirements: "Only a System Administrator or a Knowledge Center Administrator can add users in these roles." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: adds users/groups to reader/author/administrator roles on the folder; "The folder's existing readers, authors, and administrators, will not be removed when this smart service executes."
- Notes: Low throughput note.

### Modify KC Security (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Modify_KC_Security_Smart_Service.html
- Definition: "The Modify KC Security node allows you to select users and groups to be added to a Knowledge Center with one of a specific set of security roles." Roles: Readers, Authors, Administrators.
- Function equivalent: a!modifyKnowledgeCenterSecurity( knowledgeCenter, readers, authors, administrators, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto parameter on an interface component or as part of a Web API." Parameter descriptions say "access to the folder" (as stated on page).
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Knowledge Center (required), Readers, Authors, Administrators (People, multiple)
- Outputs: not stated
- Permissions / requirements: "Only the owner or administrator of a Knowledge Center, a member of the Document Administrators group, or a System Administrator can add users to these roles." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: adds users/groups to KC security roles; "You cannot remove users from a security role, using this smart service." "Prior security properties can be overridden by this node."
- Notes: Low throughput note.

### Move Document (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Move_Document_Smart_Service.html
- Definition: "The Move Document smart service allows you to select a document and move it to a different document folder or Knowledge Center. A document can only be moved to an existing document folder or Knowledge Center."
- Function equivalent: a!moveDocument( document, destination, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Document (required), Destination (Folder, required)
- Outputs: not stated
- Permissions / requirements: "Only a system administrator, a user with Administrator permission to the knowledge center, or the person who uploaded the document can move the document." Insufficient rights "will result in an error and pause the process."
- Changes data?: moves the document to a different folder/KC
- Notes: Low throughput note. Page includes example "Move documents to a document management record type": moves documents from an existing folder into the generated document folder of a document management record type using a!documentFolderForRecordType(recordType: ...), via a subprocess where the node runs multiple instances (one per document); the parent process queries 1,000 identifiers per batch because "we need to move more than 1,000 documents"; tip to run outside peak hours. Afterwards documents appear on the record type's Documents page and record-level security can be configured.

### Move Folder (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Move_Folder_Smart_Service.html
- Definition: "The Move Folder node allows you to select a folder and move it to a new Knowledge Center or folder (which must already exist)."
- Function equivalent: a!moveFolder( folder, destinationFolder, destinationKC, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto parameter on an interface component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Folder (required), Destination Folder, Destination KC
- Outputs: not stated
- Permissions / requirements: "Only a System Administrator or Knowledge Center Administrator is able to move it." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: moves the folder to a new parent KC or folder
- Notes: Low throughput note. "A folder cannot be moved in to a folder that is a descendant of itself."

### Rename Folder (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Rename_Folder_Smart_Service.html
- Definition: "The Rename Folder node allows you to select a folder and rename it."
- Function equivalent: a!editFolderProperties( folder, name, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Folder ID (Folder type, required), Folder Name (Text, required)
- Outputs: not stated
- Permissions / requirements: "The user running this node must have Author rights on the folder." Insufficient rights generates an error message for the Process Administrator and pauses the process.
- Changes data?: renames the folder
- Notes: Low throughput note. Function name differs from node name (a!editFolderProperties).

### Return External Document (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Return_External_Document_Smart_Service.html
- Definition: "The Return External Document smart service retrieves a document from an external system using a record."
- Function equivalent: a!returnExternalDocument( record, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API." onSuccess/onError take a!save() saves; fv!result available in both, fv!error in onError.
- Attended / unattended: Unattended. Compatible with autoscale: Yes
- Inputs: Record (Any Type, required), Pause on Error (Boolean, default true)
- Outputs: Document, Success, Error Message
- Permissions / requirements: "Required Object: A record type with a document download integration configured." "Required Permission: The node executer needs at least Viewer permissions for the record type."
- Changes data?: not stated as changing data; retrieves a document, files "are temporarily stored in Appian"
- Notes: Use when passing the document to process models, AI skills, expression rules; a!queryRecordType() cannot retrieve the actual file; not needed to display/download external documents in an interface (Document Viewer and Document Download Link handle them). Must pass a single record with record type and identifier; "does not support passing a list of records". Record can be passed via process variable, rule input, or record type constructor. "Appian automatically deletes these documents after 30 days." Possible errors: no document download integration configured; integration fails to return document; list of records provided. No Feature compatibility table on this page. Example: classify an external document (Return External Document, Classify Documents, Script Task, Write Records).

### Unlock Document (Document Management)
- URL: https://docs.appian.com/suite/help/26.10/Unlock_Document_Smart_Service.html
- Definition: "The Unlock Document node allows you to select a document that has previously been locked and alter the settings so that it becomes accessible."
- Function equivalent: a!unlockDocument( document, onSuccess, onError ); "available as an expression function that can be executed inside a saveInto on a Interface Component or as part of a Web API."
- Attended / unattended: Attended or unattended. Compatible with autoscale: Yes *
- Inputs: Document (required)
- Outputs: not stated
- Permissions / requirements: "Only a System Administrator, a member of the Document Administrators group, a Knowledge Center Administrator, or the person who created the lock can break it."
- Changes data?: unlocks a previously locked document
- Notes: Low throughput note.
