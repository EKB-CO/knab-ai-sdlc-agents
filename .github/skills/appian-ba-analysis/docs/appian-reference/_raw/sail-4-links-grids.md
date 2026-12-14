# Raw notes: SAIL 4 - links and grids

Source version: Appian 24.4 docs. Extracted via a fetch tool that summarizes pages; "quoted" definitions are as returned by that tool.

### Authorization Link
- URL: https://docs.appian.com/suite/help/24.4/authorization_link_component.html
- Function: a!authorizationLink
- Definition: "Defines a link to authorize a user for a connected system that uses OAuth 2.0 Authorization Code grant." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, connectedSystem, showWhen
- Used inside / with: charts, grids, hierarchy browsers, images, link fields, milestones, pickers, rich text. Examples place it in the `links` parameter of a!linkField. The connectedSystem value comes from an integration response when the user needs to authorize (dot notation for integrations that get data; fv!connectedSystem for integrations that write data).
- Notes: Deprecation/version: not stated. Opens in a new browser window; on mobile opens the device's default browser; authorization fails if the mobile user is signed in as different users in mobile browser and app. Incompatible: Portals, Offline Mobile, Sync-Time Custom Record Fields, Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Document Download Link
- URL: https://docs.appian.com/suite/help/24.4/Document_Link_Component.html
- Function: a!documentDownloadLink (page title "Document Download Link"; no versioned variants stated)
- Definition: "Defines a link used to download a document."
- Parameters: label, document, showWhen
- Used inside / with: use inside the Link component (link field) to display a single link or array of links; also in a Read-Only Grid column, a chart series, a document image or web image; also hierarchy browsers, milestones, pickers, rich text.
- Notes: Deprecation/version: not stated. showWhen false hides and does not evaluate (default true). Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Dynamic Link
- URL: https://docs.appian.com/suite/help/24.4/Dynamic_Link_Component.html
- Function: a!dynamicLink
- Definition: "Defines a link that triggers updates to one or more variables." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, value, saveInto, showWhen
- Used inside / with: "To display a single link or array of links, use inside the Link Field component." Also inside a grid text column, a document or web image, a!chartSeries(); hierarchy browsers, milestones, pickers, rich text. (Editable Grid page: addRowLink takes a!dynamicLink().)
- Notes: Deprecation/version: not stated. saveInto uses a!save(target, value). showWhen default true. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields (real-time must use Custom Field functions), Process Reports, Process Events, Process Autoscaling.

### News Entry Link
- URL: https://docs.appian.com/suite/help/24.4/News_Entry_Link_Component.html
- Function: a!newsEntryLink
- Definition: "Defines a link to news entries." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, entry, showWhen
- Used inside / with: charts, grids, hierarchy browsers, images, link fields, milestones, pickers, rich text. Entry ID comes from the Entry Id output of Post Event to Feed / Post System Event to Feed smart services, or from a post's timestamp URL in the news feed.
- Notes: Deprecation/version: not stated. showWhen default true. Incompatible: Portals, Offline Mobile, Sync-Time Custom Record Fields, Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Process Task Link
- URL: https://docs.appian.com/suite/help/24.4/Process_Task_Link_Component.html
- Function: a!processTaskLink
- Definition: "Defines a link to a process task." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, task, showWhen, openLinkIn
- Used inside / with: link field (single or array of links), grid text column, document/web image, chart series. Task IDs can come from the Execute Process Report smart service.
- Notes: Deprecation/version: not stated. openLinkIn: SAME_TAB (default) or NEW_TAB, browser only. Offline Mobile: partially compatible (works only if loaded at top of form; links to group-assigned and social tasks not supported offline, but a group task accepted online can be accessed offline). Incompatible: Portals, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Record Link
- URL: https://docs.appian.com/suite/help/24.4/Record_Link_Component.html
- Function: a!recordLink
- Definition: "Defines a link to a record view." "Record links must be used in a link parameter of another component, such as the links parameter in the link component."
- Parameters: label, recordType, identifier, dashboard, showWhen, openLinkIn, targetLocation
- Used inside / with: a link parameter of another component, e.g. `links` of a!linkField.
- Notes: Deprecation/version: not stated. recordType should reference the recordType! domain or a constant pointing to a record type. dashboard defaults to "summary"; openLinkIn default SAME_TAB, browser only; targetLocation accepts a site page reference or Tempo. Users without at least viewer rights to the record/record type see an error. Incompatible: Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Report Link
- URL: https://docs.appian.com/suite/help/24.4/Report_Link_Component.html
- Function: a!reportLink
- Definition: "Defines a link to a report." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, report, showWhen, openLinkIn
- Used inside / with: charts, grids, hierarchy browsers, images, link fields, milestones, pickers, rich text; example inside a!linkField(links: ...).
- Notes: Deprecation/version: not stated. report accepts a Report or Task Report. openLinkIn SAME_TAB (default) or NEW_TAB, browser only. Incompatible: Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Safe Link (page requested as Web_Link_Component)
- URL: https://docs.appian.com/suite/help/24.4/Web_Link_Component.html
- Function: a!safeLink (page title "Safe Link Component (a!safeLink)")
- Definition: "Defines a link to an external web page." "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."
- Parameters: label, uri, showWhen, openLinkIn
- Used inside / with: link component (single or array), grid text column, document/web image, chart series; example inside a!richTextItem link parameter (telephone link).
- Notes: Deprecation/version: not stated. Opens in a new tab by default; openLinkIn SAME_TAB or NEW_TAB. "tel:" links supported in Appian Mobile; browser behavior can differ by OS. Compatible: Portals. Incompatible: Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Start Process Link
- URL: https://docs.appian.com/suite/help/24.4/Start_Process_Link_Component.html
- Function: a!startProcessLink
- Definition: "Defines a link to start a process and navigates the user through any initial chained forms."
- Parameters: label, processModel, processParameters, bannerMessage, showWhen
- Used inside / with: charts, grids, hierarchy browsers, images, link fields, milestones, pickers, rich text; example inside a!linkField(links: ...).
- Notes: Deprecation/version: not stated. Links do not work on the mobile app for forms set "available offline". Processes started from links on autoscaled processes run without autoscaling. Banner shows only if bannerMessage provided, after successful start. Incompatible: Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Submit Link
- URL: https://docs.appian.com/suite/help/24.4/Submit_Link_Component.html
- Function: a!submitLink
- Definition: "Defines a link to trigger form submission."
- Parameters: label, confirmMessage, confirmButtonStyle, value, saveInto, skipValidation, validationGroup, confirmHeader, confirmButtonLabel, cancelButtonLabel, showWhen
- Used inside / with: charts, grids, hierarchy browsers, images, link fields, milestones, pickers, rich text; example in `links` of a!linkField.
- Notes: Deprecation/version: not stated. confirmButtonStyle PRIMARY (default) or DESTRUCTIVE; cancel button always SECONDARY; skipValidation default false; confirmButtonLabel default "Yes", cancelButtonLabel default "No"; validationGroup cannot contain spaces. If confirmHeader and confirmMessage both null, saveInto updates on click; otherwise update only on confirm. Compatible: Offline Mobile. Incompatible: Portals, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### User Record Link
- URL: https://docs.appian.com/suite/help/24.4/User_Record_Link_Component.html
- Function: a!userRecordLink
- Definition: "Defines a link to a user record." "User record links must be used in a link parameter of another component, such as the links parameter in the link component."
- Parameters: label, user, view, showWhen, openLinkIn, targetLocation
- Used inside / with: a link parameter of another component, e.g. `links` of a!linkField.
- Notes: Deprecation/version: not stated. Works for active and deactivated users; keeps working after username change if the user field references a variable rather than a username string. Viewers without at least viewer rights see an error. view default "summary"; openLinkIn browser only. Hover profile card shows email, supervisor, phone, address when present. Incompatible: Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Editable Grid
- URL: https://docs.appian.com/suite/help/24.4/Editable_Grid_Component.html
- Function: a!gridLayout (versioned variants: not stated)
- Definition: "Displays a tabular layout of SAIL components to provide quick inline editing of fields."
- Parameters: label, instructions, headerCells, columnConfigs, rows, validations, validationGroup, selectable, selectionDisabled, selectionRequired, selectionValue, selectionSaveInto, addRowLink, totalCount, emptyGridMessage, helpTooltip, labelPosition, showWhen, shadeAlternateRows, spacing, height, borderStyle, selectionStyle, rowHeader, accessibilityText
- Used inside / with: headerCells takes a!gridLayoutHeaderCell(); columnConfigs takes a!gridLayoutColumnConfig(); rows takes a!gridRowLayout(); addRowLink takes a!dynamicLink(); selectionSaveInto takes a!save(). Grid Text Column and Grid Image Column cannot be used in an editable grid. Components in cells ignore their own label, instructions, labelPosition.
- Notes: Deprecation/version: not stated. "Paging isn't supported in editable grids" (page suggests read-only grid for large datasets). Sorting: not stated. Selection off by default; selectionStyle CHECKBOX (default) or ROW_HIGHLIGHT. Images in grids cannot use FIT size; all images in a column share one size. With a!queryEntity() data, set fetchTotalCount true or totalCount may be -1. Help tooltip max 500 chars. Non-AUTO heights fixed on web, maximum on mobile. No row/column limits stated; performance depends on number of components. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Event History List
- URL: https://docs.appian.com/suite/help/24.4/Event_History_List_Component.html
- Function: a!eventHistoryListField
- Definition: "Displays the event history for one or more record types."
- Parameters: label, labelPosition, instructions, helpTooltip, emptyListMessage, eventData, eventStyle, formatTimestamp, displayUser, displayUserColorScheme, previewListPageSize, pageSize, showWhen, refreshAlways, refreshAfter, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, userFilters, eventFilters, CollapseDetailsByDefault (casing as returned), showSearchBox, showReverseSortButton, commentLayout, mentionableUsers, commentCardColor
- Used inside / with: eventData takes one or more a!eventData(). userFilters applies only with one a!eventData() instance and must reference user filters on that record type. Page recommends the Event History record type when record events are configured. PREVIEW_LIST style cannot be used in a dialog.
- Notes: Deprecation/version: not stated. Records-powered component; max 5,000 rows displayed (advises against displaying all). previewListPageSize 1-10 (default 5); pageSize 1-100 (default 10). showReverseSortButton default true. Users can delete only their own comments/replies; Administrators on the Event History record type can delete any. Help tooltip max 500 chars. Incompatible: Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Read-Only Grid (page requested as Paging_Grid_Component)
- URL: https://docs.appian.com/suite/help/24.4/Paging_Grid_Component.html
- Function: a!gridField; older versions a!gridField_19r1, a!gridField_23r3, a!gridField_24r3
- Definition: "Displays a grid of data as rich text, links, images, buttons, tags, record actions, or progress bars."
- Parameters: label, labelPosition, instructions, helpTooltip, emptyGridMessage, data, columns, pageSize, initialSorts, secondarySorts, pagingSaveInto, selectable, selectionStyle, selectionValue, selectionSaveInto, selectionRequired, selectionRequiredMessage, disableRowSelectionWhen, validations, validationGroup, showWhen, spacing, height, borderStyle, shadeAlternateRows, rowHeader, accessibilityText, refreshAlways, refreshAfter, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, userFilters, showSearchBox, showRefreshButton, showExportButton, recordActions, openActionsIn, actionsDisplay, actionsStyle, maxSelections, showSelectionCount, loadDataAsync
- Used inside / with: columns takes a!gridColumn(); recordActions takes a!recordActionItem(); validations takes a!validationMessage(); selectionSaveInto/pagingSaveInto take saves (a!save()). data accepts a record type reference, a!recordData(), a!queryEntity(), a!queryProcessAnalytics(), a DataSubset, or a list of Dictionaries.
- Notes: Versions: a!gridField_19r1 "now supports embedded queries, columns widths, and rich text"; a!gridField_23r3 adds record-field-only querying; a!gridField_24r3 adds detection of redundant relationship queries and updates default border/shading. Paging: pageSize default 10; paging controls hidden when all rows fit one page; first/last controls hidden under 3 pages; query data must include total count (fetchTotalCount: true); manual paging cannot use a datasubset with batch size -1. Sorting: initialSorts apply on initial load only with active-sort indicator; secondarySorts apply after every interaction, no indicator. Selection: selectionStyle default CHECKBOX; maxSelections disables further selection once reached; row highlight shows no cue when selection disabled. Records-powered grids up to 5,000 rows (advises against showing all); one-to-many related data max 10 related records per base record. showExportButton (Excel) default false. Heights fixed on web, max on mobile. Help tooltip max 500 chars. Portals compatible (cannot save filters; Manage filters becomes Clear Filters); loadDataAsync not compatible with portals or offline mobile. Offline: paging and sorting do not work, images do not render. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Editable Grid Column Configuration
- URL: https://docs.appian.com/suite/help/24.4/Grid_Column_Config_Component.html
- Function: a!gridLayoutColumnConfig
- Definition: "Defines a column configuration for use in an Editable Grid."
- Parameters: width, weight, showWhen
- Used inside / with: Editable Grid (a!gridLayout); page as returned names the grid parameter "columnConfigurations" (Editable Grid page lists it as columnConfigs). Configurations matched to columns by array position; counts need not match.
- Notes: Deprecation/version: not stated. weight integer 1-10 (default 1); width default "DISTRIBUTE". Fixed-width columns at least as wide as longest word, except ICON and NARROW (no minimum); fixed-width columns that do not fill the grid expand proportionally. Hidden config is not evaluated. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Editable Grid Header
- URL: https://docs.appian.com/suite/help/24.4/Grid_Header_Component.html
- Function: a!gridLayoutHeaderCell
- Definition: "Defines a column header for use in an Editable Grid."
- Parameters: label, helpTooltip, align, showWhen
- Used inside / with: Editable Grid; example "needs to be used with the a!gridLayout() function for it to display anything."
- Notes: Deprecation/version: not stated. align: LEFT, CENTER, RIGHT. showWhen false hides and does not evaluate (default true). Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Editable Grid Row
- URL: https://docs.appian.com/suite/help/24.4/Grid_Row_Component.html
- Function: a!gridRowLayout
- Definition: "Displays a row of components within an editable grid."
- Parameters: contents, id, selectionDisabled, showWhen
- Used inside / with: editable grid; example needs a!gridLayout() to display. Some component configurations do not take effect in a grid cell (refers to Editable Grid page).
- Notes: Deprecation/version: not stated. selectionDisabled: when selection enabled, disables this row's checkbox (default false). showWhen false hides row and it is not evaluated (default true). Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Event Data
- URL: https://docs.appian.com/suite/help/24.4/Event_Data_Component.html
- Function: a!eventData
- Definition: "This function determines the event data to display for a single record type in the Event History List component."
- Parameters: recordType, filters, timestamp, user, eventTypeName, details, recordTypeForTag, recordIdentifier, comment, allowUsersToComment, baseRecordIdForComment, allowUsersToReply, notificationUrl
- Used inside / with: can only configure the Event History List component (eventData parameter of a!eventHistoryListField). eventStyle "LIST_WITH_COMMENTS" required for users to add top-level comments.
- Notes: Deprecation/version: not stated. Events sorted descending by timestamp. Filters on record types sourced from a web service or other expression supported only if data sync is enabled. Max 500 items per thread.

### Read-Only Grid Column
- URL: https://docs.appian.com/suite/help/24.4/Grid_Column_Component.html
- Function: a!gridColumn; older version a!gridTextColumn ("Now supports multiple interface components")
- Definition: "Displays a column of data as read-only text, links, images, rich text, buttons, tags, ..." (continues with record actions and progress bars "within the Read-Only Grid Component"; full sentence not captured verbatim)
- Parameters: label, sortField, helpTooltip, value, showWhen, align, width, backgroundColor, accessibilityText, exportWhen
- Used inside / with: Read-Only Grid (columns of a!gridField). value accepts text, a!imageField(), a!linkField(), a!richTextDisplayField(), a!tagField(), a!buttonArrayLayout(), a!recordActionField(), a!progressBarField(). exportWhen applies to records-powered grids.
- Notes: sortField sets field used to sort when column header selected. Grids using record data must use recordType! domain for record/related record fields (e.g. recordType!Case.fields.caseName). If a!recordData() has a fields parameter, field references not in it are ignored. value evaluated once per row; avoid queries in value. Null/empty value renders column with only label. Relationship reference displays no data. Avoid mixing "AUTO" width with weighted widths like "1X". Background colors not included in Excel export. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.
