# Raw notes: SAIL 2a - input components

### Barcode Component
- URL: https://docs.appian.com/suite/help/24.4/Barcode_Component.html
- Function: a!barcodeField
- Definition: "Displays and allows entry of a barcode value using a barcode scanner or manual input."
- Parameters: label, labelPosition, instructions, acceptedTypes, value, saveInto, refreshAfter, required, requiredMessage, readOnly, disabled, validations, validationGroup, align, placeholder, helpTooltip, masked, accessibilityText, showWhen
- Used inside / with: not stated
- Notes: Saves text (value type Text). acceptedTypes valid values: "CODE39", "CODE93", "CODE128", "DATAMATRIX", "EAN8", "EAN13", "PDF417", "QRCODE", "UPCA", "UPCE"; null accepts all types. Mobile: the native device's camera is used on mobile devices to scan barcodes. Barcode scanning is not supported on Appian's web user interfaces; users can manually enter values instead. The masked parameter is ignored on offline interfaces on Android devices (shown un-masked). helpTooltip max 500 characters; help icon not shown when labelPosition is "COLLAPSED". Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Date Component
- URL: https://docs.appian.com/suite/help/24.4/Date_Component.html
- Function: a!dateField
- Definition: "Displays and allows entry of a single date (year, month, day). When the field is editable, users can input dates by typing or by picking from a calendar."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, validationGroup, requiredMessage, align, labelPosition, helpTooltip, accessibilityText, showWhen
- Used inside / with: align - "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves a Date (value type Date). For date and time use the date & time component; for time use a time component; for a read-only date with custom format use a text component. The date is shown in the current user's time zone and calendar format. Keyboard shortcuts on calendar: P previous month, N next month, T today, Delete clears value. Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Date and Time Component
- URL: https://docs.appian.com/suite/help/24.4/Date_and_Time_Component.html
- Function: a!dateTimeField
- Definition: "Displays and allows entry of a single date and time (year, month, day, hour, minute, second). When the field is editable, users can input dates by typing or by picking from a calendar and then select the time from a dropdown."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, validationGroup, requiredMessage, labelPosition, helpTooltip, accessibilityText, showWhen
- Used inside / with: not stated
- Notes: Saves a Date and Time (value type Date and Time). "The date and time is shown in the current user's time zone and calendar format." For a date only use a date component; for time use a time component; for custom read-only format use a text component. Same calendar keyboard shortcuts (P, N, T, Delete). Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Decimal (Floating Point) Component
- URL: https://docs.appian.com/suite/help/24.4/Floating_Point_Component.html
- Function: a!floatingPointField
- Definition: "Displays and allows entry of a single decimal number, stored with a floating point representation."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, validationGroup, requiredMessage, align, labelPosition, refreshAfter, placeholder, helpTooltip, accessibilityText, showWhen
- Used inside / with: align - "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves Number (Decimal). For an integer use an integer component; for custom number format (thousand separators, currency) use a text component. Placeholder clearing on focus/input varies by device and browser. Page title is "Decimal (Floating Point) Component". No feature compatibility table on the page (not stated). No deprecation stated.

### Encrypted Text Component
- URL: https://docs.appian.com/suite/help/24.4/Encrypted_Text_Component.html
- Function: a!encryptedTextField
- Definition: "Allows entry of a single line of text that is encrypted when saved into a variable. The value remains encrypted while on the server and is only decrypted when displayed in the component."
- Parameters: label, instructions, required, readOnly, disabled, value, saveInto, refreshAfter, validationGroup, requiredMessage, align, labelPosition, placeholder, helpTooltip, masked, accessibilityText, showWhen, inputPurpose
- Used inside / with: align - "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves Encrypted Text; value and saveInto variables must be of type Encrypted Text (a!localVariables valid; literals/other types not valid). Value remains encrypted when stored on disk. No validation beyond requiredness is possible (no validations parameter). No modification of user input before storing is possible. Rule input values of type Encrypted Text are not displayed inline in the Data pane. Same appearance as text component. inputPurpose valid values: "NAME", "EMAIL", "PHONE_NUMBER", "STREET_ADDRESS", "POSTAL_CODE", "CREDIT_CARD_NUMBER", "OFF"; not supported when masked is true. Feature compatibility: Portals Incompatible; Offline Mobile Incompatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### File Upload Component
- URL: https://docs.appian.com/suite/help/24.4/File_Upload_Component.html
- Function: a!fileUploadField (old version listed: a!fileUploadField_17r1)
- Definition: "Allows users to upload one or more files. To upload files outside of a start form or task, use a!submitUploadedFiles() in the saveInto parameter of a submit button or link."
- Parameters: label, labelPosition, instructions, helpTooltip, target, fileNames, fileDescriptions, maxSelections, value, saveInto, required, requiredMessage, disabled, validations, validationGroup, buttonStyle, buttonSize, accessibilityText, showWhen, uploadMethods, buttonDisplay, placeholder, showVirusScanMessage
- Used inside / with: a!submitUploadedFiles() in the saveInto of a button or link outside start forms/tasks (not in the file upload's own saveInto); in start forms/tasks, submit button with submit set to true.
- Notes: Saves List of Document; removing all files saves a null document. Uploaded documents not accessible until after form submission; files are temporary until submitted; unsubmitted temp files deleted after 30 days. fv!file.name/size/extension and fv!index in fileNames/fileDescriptions; fv!files.name/size/extension in validations. Permitted extensions controlled in Admin Console File Upload settings. Users need at least Editor permissions on target (portals: portal service account). File size limit: 10 MB in portals, 1GB elsewhere. Cannot upload new versions of multiple files (use one component per file). uploadMethods is Mobile only (values "SIGNATURE", "CAMERA", "CHOOSE_PHOTO", "CHOOSE_FILE"). buttonDisplay default "LABEL" on web, "LABEL_AND_ICON" on mobile. Cannot save task as draft with uploaded file unless offline-enabled task on Appian Mobile. Virus scanning if enabled in Admin Console. Characters \ / " ; : | ? ' < > * in filenames replaced by underscores. Old version a!fileUploadField_17r1 - reason for update: "Multiple file upload is now supported directly within the component." Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible.

### Integer Component
- URL: https://docs.appian.com/suite/help/24.4/Integer_Component.html
- Function: a!integerField
- Definition: "Displays and allows entry of a single integer number."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, validationGroup, requiredMessage, align, labelPosition, refreshAfter, placeholder, helpTooltip, masked, accessibilityText, showWhen
- Used inside / with: align - "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves Number (Integer). For decimal use a decimal component; for thousand separator/currency formatting use the text component. Placeholder clearing varies by device and browser. Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Paragraph Component
- URL: https://docs.appian.com/suite/help/24.4/Paragraph_Component.html
- Function: a!paragraphField
- Definition: "Displays and allows entry of multiple lines of text. For a single line of text, use a text component."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, refreshAfter, labelPosition, validationGroup, requiredMessage, height, placeholder, helpTooltip, showWhen, accessibilityText, characterLimit, showCharacterCount
- Used inside / with: not stated
- Notes: Saves Text. height values "SHORT", "MEDIUM" (default), "TALL". characterLimit: emojis and some languages (e.g. Chinese, Arabic) may count as more than one character; must be maintained independently of CDT field limits; limit not displayed when readOnly is true. showCharacterCount default true, only applies if characterLimit set. readOnly true displays value without a box. Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Records Chat Component
- URL: https://docs.appian.com/suite/help/24.4/Records_Chat_Component.html
- Function: a!recordsChatField
- Definition: "Creates a chatbot for chatting on a record summary view. This component uses Appian AI Copilot to answer questions about a record and related record data, enabling users to interact with conversational AI to get quick insights."
- Parameters: label, labelPosition, instructions, additionalInstructions, helpTooltip, initialMessage, suggestedQuestions, recordType, identifier, fields, relatedRecordData, showWhen, height, buttonStyle
- Used inside / with: record summary view; a!relatedRecordData() in relatedRecordData; cannot be used in a Side by Side layout; a!aggregationFields() not supported (use a!queryRecordType() instead).
- Notes: Does not save data (no saveInto). Mobile: supported on mobile devices via web browsers, not supported on Appian Mobile. Available only on Appian Cloud; self-managed customers don't have access; must contact Appian Support to enable; available in select regions. Powered by private AI. Returns data according to record-level security. additionalInstructions max 5,000 characters. suggestedQuestions up to three. One-to-many related records max 100. labelPosition only "ABOVE" or "COLLAPSED". Responses may be inaccurate/inconsistent (generative AI). Feature compatibility: Portals Incompatible; Offline Mobile Incompatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Signature Component
- URL: https://docs.appian.com/suite/help/24.4/Signature_Component.html
- Function: a!signatureField
- Definition: "Allows users to capture and save a .png signature file. To upload signatures outside of a start form or task, use a!submitUploadedFiles() in the saveInto parameter of a submit button or link."
- Parameters: label, labelPosition, instructions, helpTooltip, target, fileName, fileDescription, value, saveInto, required, requiredMessage, buttonStyle, buttonSize, readOnly, disabled, validationGroup, accessibilityText, showWhen
- Used inside / with: a!submitUploadedFiles() in saveInto of a button or link outside start forms/tasks (not in the signature's own saveInto); submit button with submit true in start forms/tasks.
- Notes: Saves a Document (.png); removing a signature saves null. Cannot upload multiple signature files or a pre-existing signature file. Temporary until submission; unsubmitted temp file deleted after 30 days. Users need at least Editor permissions on target (portals: portal service account). Default file name is capture timestamp. Characters \ / " ; : | ? ' < > * replaced by underscores. Cannot save task as draft with signature unless offline-enabled task on Appian Mobile. buttonStyle values "PRIMARY", "SECONDARY" (default), "STANDARD", "LINK". Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Styled Text Editor Component
- URL: https://docs.appian.com/suite/help/24.4/Styled_Text_Editor_Component.html
- Function: a!styledTextEditorField
- Definition: "Allows users to enter and view styled text. Text is stored with HTML formatting."
- Parameters: label, labelPosition, instructions, helpTooltip, value, saveInto, readOnly, required, requiredMessage, disabled, validations, validationGroup, showWhen, accessibilityText, height, sizeLimit, placeholder, allowedFormats
- Used inside / with: To display text as a design element, use the rich text display component instead. Display read-only value in a styled text editor with readOnly true (other components show HTML tags). For grids, save an alternate value with stripHtml(). Value can be used in a Send E-Mail node. For large text, write via a!writeToDataStoreEntity() or a!writeRecords() in a button saveInto.
- Notes: Saves Text with HTML formatting. Supports bold, italic, underline, strikethrough, links, bulleted lists, numbered lists, tables, plus Markdown shortcuts. allowedFormats null allows all except "TABLE". Typed/pasted HTML tags stored as &lt; &gt;. Input stops at 100,000 bytes. sizeLimit is in bytes and includes HTML tags; recommended 4,000 or less; for synced record types field limit 4,000 (Long Text if >255). height values "EXTRA_SHORT", "SHORT", "SHORT_PLUS", "MEDIUM" (default), "MEDIUM_PLUS", "TALL", "TALL_PLUS", "EXTRA_TALL". Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.

### Text Component
- URL: https://docs.appian.com/suite/help/24.4/Text_Component.html
- Function: a!textField
- Definition: "Displays and allows entry of a single line of text. For a multiple line of text, use a paragraph component."
- Parameters: label, instructions, required, readOnly, disabled, value, validations, saveInto, refreshAfter, validationGroup, requiredMessage, align, labelPosition, placeholder, helpTooltip, masked, accessibilityText, showWhen, inputPurpose, characterLimit, showCharacterCount
- Used inside / with: align - "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves Text. Useful for displaying values of other types needing non-default formatting. characterLimit: emojis/some languages may count as more than one character; maintained independently of CDT limits; not displayed when readOnly. inputPurpose values "NAME", "EMAIL", "PHONE_NUMBER", "STREET_ADDRESS", "POSTAL_CODE", "CREDIT_CARD_NUMBER", "OFF"; not supported when masked is true. readOnly true displays value without a box. Feature compatibility: Portals Compatible; Offline Mobile Compatible; Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling Incompatible. No deprecation stated.
