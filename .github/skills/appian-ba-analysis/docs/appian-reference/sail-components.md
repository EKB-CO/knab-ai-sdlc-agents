# Appian SAIL interface components

**Source:** [Interface Components index, Appian 24.4](https://docs.appian.com/suite/help/24.4/SAIL_Components.html), plus each component's own page, linked in the **Source** column. All component pages are under `https://docs.appian.com/suite/help/24.4/`. The pages were fetched on 2026-11-19, and the raw notes are in [`_raw/`](_raw/).

**How to read the tables:**
- **Function** is the `a!` name as written on the component page.
- **Old versions** are the older names a page lists, such as `a!gridField_19r1`. Exports from older Appian versions (ICP is 21.4) can contain them, and each is the same component.
- **Definition** quotes the page.
- **Notes** keep only facts that matter for analysis and migration: what the component saves, its limits, and its side effects.
- **Status:** ✅ = confirmed from the component page. ⚠️ = not verified, because that batch was stopped before it saved (Pickers and Browsers). Check those against the source page before relying on them.

**Applies to nearly every component page:** the feature compatibility table marks the component *incompatible* with sync-time and real-time custom record fields, process reports, process events and process autoscaling. The tables below only note portal or offline-mobile restrictions where they are unusual.

## 1. Layouts

| Component | Function (old versions) | Definition | Notes | Source |
|---|---|---|---|---|
| Form Layout ✅ | `a!formLayout` (`a!formLayout_17r1`) | "Displays any arrangement of layouts and components beneath a title and above buttons." | "Use this as the top-level layout for start and task forms." Buttons go in `buttons` (via `a!buttonLayout`), which wizards and activity-chained back buttons need. Has form-level `validations`. | [Form_Layout](https://docs.appian.com/suite/help/24.4/Form_Layout.html) |
| Header Content Layout ✅ | `a!headerContentLayout` | "Displays any arrangement of layouts and components beneath a billboard or card header that is flush with the edge of the page." | Top-level only; cannot be nested. `header` takes `a!billboardLayout` or `a!cardLayout`. | [Header_Layout](https://docs.appian.com/suite/help/24.4/Header_Layout.html) |
| Section Layout ✅ | `a!sectionLayout` (`a!sectionLayout_17r1`) | "Displays any arrangement of layouts and components beneath a section title on an interface." | Can be collapsible. Has its own `validations`; a section with validation messages cannot be collapsed. | [Section_Layout](https://docs.appian.com/suite/help/24.4/Section_Layout.html) |
| Columns Layout ✅ | `a!columnsLayout` | "Displays any number of columns alongside each other." | `columns` takes `a!columnLayout`. Columns stack on narrow screens. | [Columns_Layout](https://docs.appian.com/suite/help/24.4/Columns_Layout.html) |
| Side By Side Layout ✅ | `a!sideBySideLayout` | "Displays components alongside each other." | `items` takes `a!sideBySideItem`. | [Side_By_Side_Layout](https://docs.appian.com/suite/help/24.4/Side_By_Side_Layout.html) |
| Box Layout ✅ | `a!boxLayout` | "Displays any arrangement of layouts and components within a box on an interface." | Can be collapsible. | [Box_Layout](https://docs.appian.com/suite/help/24.4/Box_Layout.html) |
| Card Layout ✅ | `a!cardLayout` | "Displays any arrangement of layouts and components within a card on an interface. Can be styled or linked." | Has a `link` parameter, so a card can act as navigation or an action. | [card_layout](https://docs.appian.com/suite/help/24.4/card_layout.html) |
| Card Group Layout ✅ | `a!cardGroupLayout` | "Displays an arrangement of cards, with the same width and height." | `cards` takes `a!cardLayout`. | [card-group-layout](https://docs.appian.com/suite/help/24.4/card-group-layout.html) |
| Billboard Layout ✅ | `a!billboardLayout` (`a!billboardLayout_19r1`) | "Displays a background color, image, or video with optional overlay content." | `overlay` takes one of `a!barOverlay`, `a!columnOverlay`, `a!fullOverlay`. | [Billboard_Layout](https://docs.appian.com/suite/help/24.4/Billboard_Layout.html) |
| Pane Layout ✅ | `a!paneLayout` | "Displays two or three vertical panes, each with independent scrolling." | Top-level only, one per interface. Panes become non-scrolling columns in Appian Mobile. | [Pane_Layout](https://docs.appian.com/suite/help/24.4/Pane_Layout.html) |
| *Column Layout* ✅ | `a!columnLayout` | "Displays a column that can be used within the columns layout." | Cannot contain form, header content or column layouts. | [Column_Layout](https://docs.appian.com/suite/help/24.4/Column_Layout.html) |
| *Side By Side Item* ✅ | `a!sideBySideItem` | "Displays one item within a side by side layout." | Item cannot be a grid, hierarchy browser, org chart or layout. | [Side_By_Side_Item](https://docs.appian.com/suite/help/24.4/Side_By_Side_Item.html) |
| *Pane* ✅ | `a!pane` | "Displays a pane within a pane layout." | | [Pane_Component](https://docs.appian.com/suite/help/24.4/Pane_Component.html) |
| *Bar Overlay* ✅ | `a!barOverlay` | "Displays a horizontal bar overlay for use in billboard layout." | | [bar-overlay](https://docs.appian.com/suite/help/24.4/bar-overlay.html) |
| *Column Overlay* ✅ | `a!columnOverlay` | "Displays a vertical column overlay for use in billboard layout." | | [column-overlay](https://docs.appian.com/suite/help/24.4/column-overlay.html) |
| *Full Overlay* ✅ | `a!fullOverlay` | "Displays an overlay that covers the entire billboard layout." | | [full-overlay](https://docs.appian.com/suite/help/24.4/full-overlay.html) |

## 2. Inputs

Every input has `value` and `saveInto` (except Records Chat). Most also have `required`, `validations`, `validationGroup`, `readOnly`/`disabled` and `showWhen`, which are where field-level rules live.

| Component | Function (old versions) | Definition | Saves / notes | Source |
|---|---|---|---|---|
| Text ✅ | `a!textField` | "Displays and allows entry of a single line of text." | Text. Has `characterLimit`, kept independent of CDT field length. | [Text_Component](https://docs.appian.com/suite/help/24.4/Text_Component.html) |
| Paragraph ✅ | `a!paragraphField` | "Displays and allows entry of multiple lines of text." | Text. Has `characterLimit`. | [Paragraph_Component](https://docs.appian.com/suite/help/24.4/Paragraph_Component.html) |
| Integer ✅ | `a!integerField` | "Displays and allows entry of a single integer number." | Number (Integer). | [Integer_Component](https://docs.appian.com/suite/help/24.4/Integer_Component.html) |
| Decimal (Floating Point) ✅ | `a!floatingPointField` | "Displays and allows entry of a single decimal number, stored with a floating point representation." | Number (Decimal), stored as floating point. Money values need a precision decision in the target language and database. | [Floating_Point_Component](https://docs.appian.com/suite/help/24.4/Floating_Point_Component.html) |
| Date ✅ | `a!dateField` | "Displays and allows entry of a single date (year, month, day)." | Date, shown in the user's time zone and calendar format. | [Date_Component](https://docs.appian.com/suite/help/24.4/Date_Component.html) |
| Date and Time ✅ | `a!dateTimeField` | "Displays and allows entry of a single date and time (year, month, day, hour, minute, second)." | Date and Time, shown in the user's time zone. | [Date_and_Time_Component](https://docs.appian.com/suite/help/24.4/Date_and_Time_Component.html) |
| Encrypted Text ✅ | `a!encryptedTextField` | "Allows entry of a single line of text that is encrypted when saved into a variable. The value remains encrypted while on the server and is only decrypted when displayed in the component." | Encrypted Text. No `validations` beyond required. Not available in portals or offline. Sensitive data, so flag for security review. | [Encrypted_Text_Component](https://docs.appian.com/suite/help/24.4/Encrypted_Text_Component.html) |
| Styled Text Editor ✅ | `a!styledTextEditorField` | "Allows users to enter and view styled text. Text is stored with HTML formatting." | Text containing HTML. Input stops at 100,000 bytes, and 4,000 is recommended. | [Styled_Text_Editor_Component](https://docs.appian.com/suite/help/24.4/Styled_Text_Editor_Component.html) |
| Barcode ✅ | `a!barcodeField` | "Displays and allows entry of a barcode value using a barcode scanner or manual input." | Text. Scanning works only on mobile; web users type the value. | [Barcode_Component](https://docs.appian.com/suite/help/24.4/Barcode_Component.html) |
| File Upload ✅ | `a!fileUploadField` (`a!fileUploadField_17r1`) | "Allows users to upload one or more files. To upload files outside of a start form or task, use a!submitUploadedFiles() in the saveInto parameter of a submit button or link." | List of Document. Files stay temporary until the form is submitted, and unsubmitted files are deleted after 30 days. Users need Editor rights on the `target` folder. Allowed extensions are set in the Admin Console. Size limit: 1 GB, or 10 MB in portals. | [File_Upload_Component](https://docs.appian.com/suite/help/24.4/File_Upload_Component.html) |
| Signature ✅ | `a!signatureField` | "Allows users to capture and save a .png signature file. To upload signatures outside of a start form or task, use a!submitUploadedFiles() in the saveInto parameter of a submit button or link." | Document (.png). Temporary until the form is submitted, same as File Upload. | [Signature_Component](https://docs.appian.com/suite/help/24.4/Signature_Component.html) |
| Records Chat ✅ | `a!recordsChatField` | "Creates a chatbot for chatting on a record summary view. This component uses Appian AI Copilot to answer questions about a record and related record data…" | Saves nothing. Appian Cloud only. Respects record-level security. | [Records_Chat_Component](https://docs.appian.com/suite/help/24.4/Records_Chat_Component.html) |

## 3. Selection

**Value vs. index:** the "By Index" variants save the *position* of the choice (starting at 1), not its value. The saved number only means something together with the order of `choiceLabels`, which makes these a common source of hidden status or type codes.

| Component | Function (old versions) | Definition | Saves / notes | Source |
|---|---|---|---|---|
| Dropdown ✅ | `a!dropdownField` (`a!dropdownField_20r2`) | "Displays a list of choices for the user to select one item and saves a value based on the selected choice." | Choice value. Can be record-powered through `data` (max 5,000 rows). | [Dropdown_Component](https://docs.appian.com/suite/help/24.4/Dropdown_Component.html) |
| Dropdown By Index ✅ | `a!dropdownFieldByIndex` (`a!dropdownFieldByIndex_20r2`) | "Displays a list of choices for the user to select one item and saves the index of the selected choice." | Index, 1-based. | [Dropdown_By_Index_Component](https://docs.appian.com/suite/help/24.4/Dropdown_By_Index_Component.html) |
| Multiple Dropdown ✅ | `a!multipleDropdownField` (`a!multipleDropdownField_20r2`, casing as reported) | "Displays a list of choices for the user to select multiple items and saves values based on the selected choices." | List of values. A single selection saves a one-item array; no selection saves null. | [Multiple_Dropdown_Component](https://docs.appian.com/suite/help/24.4/Multiple_Dropdown_Component.html) |
| Multiple Dropdown By Index ✅ | `a!multipleDropdownFieldByIndex` (`a!multipleDropdownFieldByIndex_20r2`) | "Displays a list of choices for the user to select multiple items and saves the indices of the selected choices." | List of indices. | [Multiple_Dropdown_By_Index_Component](https://docs.appian.com/suite/help/24.4/Multiple_Dropdown_By_Index_Component.html) |
| Radio Button ✅ | `a!radioButtonField` (`a!radioButtonField_23r3`) | "Displays a limited set of choices from which the user must select one item and saves a value based on the selected choice." | Choice value. Can be record-powered. | [Radio_Button_Component](https://docs.appian.com/suite/help/24.4/Radio_Button_Component.html) |
| Radio Button By Index ✅ | `a!radioButtonFieldByIndex` | "Displays a limited set of choices from which the user must select one item and saves the index of the selected choice." | Index. | [Radio_Button_By_Index_Component](https://docs.appian.com/suite/help/24.4/Radio_Button_By_Index_Component.html) |
| Checkbox ✅ | `a!checkboxField` (`a!checkboxField_23r3`) | "Displays a limited set of choices from which the user may select none, one, or many items and saves the values of the selected choices." | List of values; no selection saves null. Can be record-powered. | [Checkbox_Component](https://docs.appian.com/suite/help/24.4/Checkbox_Component.html) |
| Checkbox By Index ✅ | `a!checkboxFieldByIndex` | "Displays a limited set of choices from which the user may select none, one, or many items and saves the indices of the selected choices." | List of indices. Not offered in the design-view component picker, so it is expression-only. | [Checkbox_By_Index_Component](https://docs.appian.com/suite/help/24.4/Checkbox_By_Index_Component.html) |
| Card Choices ✅ | `a!cardChoiceField` | "Displays a set of cards from which the user may select one or many cards and saves a value based on the selected choice." | Data can come from records, entities, data subsets, dictionaries or lists. Supported on mobile from 22.1. | [card-choices-component](https://docs.appian.com/suite/help/24.4/card-choices-component.html) |
| *Bars (Text Stacked) Template* ✅ | `a!cardTemplateBarTextStacked` | "Displays a bar card template with an icon and stacked primary text and secondary text." | For the Card Choice `cardTemplate` parameter. | [card-choices-bars-text-stacked](https://docs.appian.com/suite/help/24.4/card-choices-bars-text-stacked.html) |
| *Bars Template* ✅ | `a!cardTemplateBarTextJustified` | "Displays a bar card template with an icon, primary text, and secondary text justified on either side of the card." | For `cardTemplate`. | [card-choices-bars](https://docs.appian.com/suite/help/24.4/card-choices-bars.html) |
| *Tiles Template* ✅ | `a!cardTemplateTile` | "Displays a tile card template with a stacked icon, primary text, and secondary text." | For `cardTemplate`. | [card-choices-tiles](https://docs.appian.com/suite/help/24.4/card-choices-tiles.html) |

Choice labels and values are often hard-coded status or type lists. Compare them with constants and DB values when building state machines (Pass 3b).

## 4. Display

| Component | Function (old versions) | Definition | Notes | Source |
|---|---|---|---|---|
| Rich Text Display ✅ | `a!richTextDisplayField` | "Displays text in variety of styles, including bold, italics, underline, links, and numbered and bulleted lists." | `value` takes the rich text items listed below. | [Rich_Text_Component](https://docs.appian.com/suite/help/24.4/Rich_Text_Component.html) |
| Heading ✅ | `a!headingField` | "Displays a heading with configurations for the color, size, and font weight." | The page writes the parameter as `Link`, with a capital L. Not usable in grids. | [heading-component](https://docs.appian.com/suite/help/24.4/heading-component.html) |
| Image ✅ | `a!imageField` (`a!imageField_17r3`) | "Displays an image from document management or the web." | `images` takes `a!documentImage`, `a!userImage`, `a!webImage`. | [Image_Component](https://docs.appian.com/suite/help/24.4/Image_Component.html) |
| Document Viewer ✅ | `a!documentViewerField` | "Displays a document from document management on an interface." | Shown as a download link on Appian Mobile. | [Document_Viewer_Component](https://docs.appian.com/suite/help/24.4/Document_Viewer_Component.html) |
| Web Content ✅ | `a!webContentField` | "Displays content inline from an external source." | External content only; Appian URLs are not supported. An external dependency. | [Web_Content_Component](https://docs.appian.com/suite/help/24.4/Web_Content_Component.html) |
| Video ✅ | `a!videoField` | "Creates a Video component." | `videos` takes `a!webVideo`. Cannot play Appian documents. | [Video_Component](https://docs.appian.com/suite/help/24.4/Video_Component.html) |
| Gauge ✅ | `a!gaugeField` | "Displays a completion percentage in a circular style similar to the Progress Bar." | Values below 0 show 0%; values above 100 show 100%. | [Gauge_Component](https://docs.appian.com/suite/help/24.4/Gauge_Component.html) |
| Progress Bar ✅ | `a!progressBarField` | "Displays a completion percentage, such as receiving all the necessary approval tasks…" | Decimal values are cast to integer. | [Progress_Bar_Component](https://docs.appian.com/suite/help/24.4/Progress_Bar_Component.html) |
| Milestone ✅ | `a!milestoneField` | "Displays the completed, current, and future steps of a process or sequence, such as a user's current step in a wizard" | 2 or more steps, ideally no more than 7. Usually shows a wizard or a lifecycle, so it points to a state machine. | [Milestone_Component](https://docs.appian.com/suite/help/24.4/Milestone_Component.html) |
| KPI ✅ | `a!kpiField` | "Displays a key performance indicator that can be configured using a record type as the source." | Uses `a!measure`. The page contradicts itself on portal compatibility when `loadDataAsync` is on. | [KPI_Component](https://docs.appian.com/suite/help/24.4/KPI_Component.html) |
| Stamp ✅ | `a!stampField` | "Displays an icon and/or text on a colored circular background." | Can carry a `link`, so it can be used as a button. | [Stamp_Component](https://docs.appian.com/suite/help/24.4/Stamp_Component.html) |
| Tag ✅ | `a!tagField` | "Displays a list of short text labels with colored background to highlight important attributes." | `tags` takes `a!tagItem`. Often used as a status chip. | [Tag_Component](https://docs.appian.com/suite/help/24.4/Tag_Component.html) |
| Time Display ✅ | `a!timeDisplayField` | "Displays a single time (hour, minute, second) but cannot take input." | Shown in the user's time zone. | [Time_Component](https://docs.appian.com/suite/help/24.4/Time_Component.html) |
| Horizontal Line ✅ | `a!horizontalLine` | "Displays a horizontal line." | | [Horizontal_Line_Component](https://docs.appian.com/suite/help/24.4/Horizontal_Line_Component.html) |
| *Tag Item* ✅ | `a!tagItem` (`a!tagItem_24r2`) | "Displays a short text label with colored background for use with a!tagField." | Max 40 characters are displayed. | [Tag_Item_Component](https://docs.appian.com/suite/help/24.4/Tag_Item_Component.html) |
| *Web Video* ✅ | `a!webVideo` | "Displays a video from the web for use in a video field." | Needs a direct video file URL. | [Web_Video_Component](https://docs.appian.com/suite/help/24.4/Web_Video_Component.html) |
| *Gauge Fraction* ✅ | `a!gaugeFraction` | "Displays text in a fractional format for use within the gauge field primaryText parameter." | | [Gauge_Fraction_Component](https://docs.appian.com/suite/help/24.4/Gauge_Fraction_Component.html) |
| *Gauge Icon* ✅ | `a!gaugeIcon` | "Displays an icon for use within the gauge field primaryText parameter." | | [Gauge_Icon_Component](https://docs.appian.com/suite/help/24.4/Gauge_Icon_Component.html) |
| *Gauge Percentage* ✅ | `a!gaugePercentage` | "Displays the configured percentage of the gauge as an integer for use within the gauge field primaryText parameter." | Takes no parameters. | [Gauge_Percentage_Component](https://docs.appian.com/suite/help/24.4/Gauge_Percentage_Component.html) |
| *Document Image* ✅ | `a!documentImage` | "Displays an image from document management for use in an image, rich text display, tree browser, billboard layout component, or in a grid column component in a Read-Only Grid." | JPG, JPEG, PNG, GIF, SVG, BMP. | [Document_Image_Component](https://docs.appian.com/suite/help/24.4/Document_Image_Component.html) |
| *User Image* ✅ | `a!userImage` | "Displays a user's profile photo for use in an image, rich text display, tree browser, billboard layout component, or in a grid column component in a Read-Only Grid." | | [User_Image_Component](https://docs.appian.com/suite/help/24.4/User_Image_Component.html) |
| *Web Image* ✅ | `a!webImage` | "Displays an image from the web for use in an image, rich text display, tree browser, or billboard layout component, or in a grid column component in a read-only grid." | Its `source` is an external URL. | [Web_Image_Component](https://docs.appian.com/suite/help/24.4/Web_Image_Component.html) |
| *Rich Text Item* ✅ | `a!richTextItem` (`a!richTextItem_18r1`) | "Displays a text item within a rich text display component." | Can carry a `link`. | [Styled_Text_Component](https://docs.appian.com/suite/help/24.4/Styled_Text_Component.html) |
| *Rich Text Icon* ✅ | `a!richTextIcon` | "Displays an icon for use in rich text display." | | [Styled_Icon_Component](https://docs.appian.com/suite/help/24.4/Styled_Icon_Component.html) |
| *Rich Text Image* ✅ | `a!richTextImage` | "Displays an icon-sized image within a rich text display component." | | [Inline_Image_Component](https://docs.appian.com/suite/help/24.4/Inline_Image_Component.html) |
| *Rich Text Bulleted List* ✅ | `a!richTextBulletedList` | "Displays a bulleted list within a rich text display component." | | [Bulleted_List_Component](https://docs.appian.com/suite/help/24.4/Bulleted_List_Component.html) |
| *Rich Text Numbered List* ✅ | `a!richTextNumberedList` | "Displays a numbered list within a rich text display component." | | [Numbered_List_Component](https://docs.appian.com/suite/help/24.4/Numbered_List_Component.html) |
| *Rich Text List Item* ✅ | `a!richTextListItem` | "Displays a nested list within a bulleted or numbered list in a rich text display component." | | [List_Item_Component](https://docs.appian.com/suite/help/24.4/List_Item_Component.html) |

## 5. Action

These are the components that **run logic**: their `saveInto`, `submit` and process-start parameters are where business logic and side effects sit.

| Component | Function (old versions) | Definition | Notes | Source |
|---|---|---|---|---|
| Button Layout ✅ | `a!buttonLayout` | "Displays a list of buttons grouped by prominence." | `primaryButtons` and `secondaryButtons` take `a!buttonWidget`. | [Button_Layout](https://docs.appian.com/suite/help/24.4/Button_Layout.html) |
| Button Array Layout ✅ | `a!buttonArrayLayout` | "Displays a list of buttons in the order they are specified. Use this layout for buttons within interfaces rather than for submission buttons at the bottom of forms" | Not offered in the design-view component picker. | [Button_Array_Layout](https://docs.appian.com/suite/help/24.4/Button_Array_Layout.html) |
| *Button* ✅ | `a!buttonWidget` (`a!buttonWidget_23r3`) | "Displays a button that can conditionally be used to submit a form." | Logic sits in `saveInto`, `submit`, `validate`, `validationGroup` and `confirmMessage`. A start form or task needs `submit: true`. `recaptchaSaveInto` is portals only. | [Button_Component](https://docs.appian.com/suite/help/24.4/Button_Component.html) |
| Link ✅ | `a!linkField` | "Displays one or more links of any link type, including document links, task links, record view links, external web page links, and dynamic links that update variables." | `links` takes the link types below. Links do not run when tapped offline. | [Link_Component](https://docs.appian.com/suite/help/24.4/Link_Component.html) |
| Record Actions ✅ | `a!recordActionField` (`a!recordActionField_23r3`) | "Displays a list of record actions with a consistent style. A record action is an end-user action configured within a record type object, such as a related action or record list action." | `actions` takes `a!recordActionItem`. Not available in portals or offline. | [Record_Action_Component](https://docs.appian.com/suite/help/24.4/Record_Action_Component.html) |
| *Record Action Item* ✅ | `a!recordActionItem` | "Displays a record action defined within a record action field or a read-only grid that uses a record type as the data source." | `action` is a reference such as `recordType!Case.actions.editCase`. `identifier` is needed only for related actions. Visibility depends on record type security, process model security and the action's visibility expression. | [Record_Action_Item_Component](https://docs.appian.com/suite/help/24.4/Record_Action_Item_Component.html) |

### Link types

The pages say: "Links can be used in charts, grids, hierarchy browsers, images, link fields, milestones, pickers, and rich text."

| Link | Function | Definition | Notes | Source |
|---|---|---|---|---|
| Dynamic Link ✅ | `a!dynamicLink` | "Defines a link that triggers updates to one or more variables." | `saveInto` with `a!save()`. Often hides business logic. | [Dynamic_Link_Component](https://docs.appian.com/suite/help/24.4/Dynamic_Link_Component.html) |
| Submit Link ✅ | `a!submitLink` | "Defines a link to trigger form submission." | Has `saveInto`, `skipValidation` and confirm dialog options. | [Submit_Link_Component](https://docs.appian.com/suite/help/24.4/Submit_Link_Component.html) |
| Start Process Link ✅ | `a!startProcessLink` | "Defines a link to start a process and navigates the user through any initial chained forms." | Has `processModel` and `processParameters`, so **it is an entry point**. A process started this way runs without autoscaling. | [Start_Process_Link_Component](https://docs.appian.com/suite/help/24.4/Start_Process_Link_Component.html) |
| Process Task Link ✅ | `a!processTaskLink` | "Defines a link to a process task." | Task IDs can come from the Execute Process Report smart service. | [Process_Task_Link_Component](https://docs.appian.com/suite/help/24.4/Process_Task_Link_Component.html) |
| Record Link ✅ | `a!recordLink` | "Defines a link to a record view." | Has `recordType`, `identifier` and `dashboard` (the record view). | [Record_Link_Component](https://docs.appian.com/suite/help/24.4/Record_Link_Component.html) |
| User Record Link ✅ | `a!userRecordLink` | "Defines a link to a user record." | | [User_Record_Link_Component](https://docs.appian.com/suite/help/24.4/User_Record_Link_Component.html) |
| Report Link ✅ | `a!reportLink` | "Defines a link to a report." | `report` accepts a Report or a Task Report. | [Report_Link_Component](https://docs.appian.com/suite/help/24.4/Report_Link_Component.html) |
| Document Download Link ✅ | `a!documentDownloadLink` | "Defines a link used to download a document." | The page file is `Document_Link`. | [Document_Link_Component](https://docs.appian.com/suite/help/24.4/Document_Link_Component.html) |
| Safe Link ✅ | `a!safeLink` | "Defines a link to an external web page." | The page file is `Web_Link`. Its `uri` is often a hard-coded external host. | [Web_Link_Component](https://docs.appian.com/suite/help/24.4/Web_Link_Component.html) |
| News Entry Link ✅ | `a!newsEntryLink` | "Defines a link to news entries." | Entry IDs come from the Post Event to Feed smart services. | [News_Entry_Link_Component](https://docs.appian.com/suite/help/24.4/News_Entry_Link_Component.html) |
| Authorization Link ✅ | `a!authorizationLink` | "Defines a link to authorize a user for a connected system that uses OAuth 2.0 Authorization Code grant." | Has a `connectedSystem` parameter. | [authorization_link_component](https://docs.appian.com/suite/help/24.4/authorization_link_component.html) |

## 6. Grids and lists

| Component | Function (old versions) | Definition | Notes | Source |
|---|---|---|---|---|
| Read-Only Grid ✅ | `a!gridField` (`a!gridField_19r1`, `_23r3`, `_24r3`) | "Displays a grid of data as rich text, links, images, buttons, tags, record actions, or progress bars." | `data` accepts a record type, `a!recordData`, `a!queryEntity`, `a!queryProcessAnalytics`, a DataSubset or a list of dictionaries. Paging defaults to 10 rows, and query data needs `fetchTotalCount: true`. Record-powered grids show at most 5,000 rows. Optional Excel export (`showExportButton`). The page file is `Paging_Grid`. | [Paging_Grid_Component](https://docs.appian.com/suite/help/24.4/Paging_Grid_Component.html) |
| *Read-Only Grid Column* ✅ | `a!gridColumn` (older: `a!gridTextColumn`) | "Displays a column of data as read-only text, links, images, rich text, buttons, tags, …" (full sentence not captured) | `value` is evaluated once per row, and the page advises against queries in it. `sortField` makes the column sortable. | [Grid_Column_Component](https://docs.appian.com/suite/help/24.4/Grid_Column_Component.html) |
| Editable Grid ✅ | `a!gridLayout` | "Displays a tabular layout of SAIL components to provide quick inline editing of fields." | **"Paging isn't supported in editable grids."** `addRowLink` takes `a!dynamicLink`. The page calls the column parameter `columnConfigs`, but the Column Configuration page says `columnConfigurations`. | [Editable_Grid_Component](https://docs.appian.com/suite/help/24.4/Editable_Grid_Component.html) |
| *Editable Grid Header* ✅ | `a!gridLayoutHeaderCell` | "Defines a column header for use in an Editable Grid." | | [Grid_Header_Component](https://docs.appian.com/suite/help/24.4/Grid_Header_Component.html) |
| *Editable Grid Column Configuration* ✅ | `a!gridLayoutColumnConfig` | "Defines a column configuration for use in an Editable Grid." | | [Grid_Column_Config_Component](https://docs.appian.com/suite/help/24.4/Grid_Column_Config_Component.html) |
| *Editable Grid Row* ✅ | `a!gridRowLayout` | "Displays a row of components within an editable grid." | Has `id` and `selectionDisabled`. | [Grid_Row_Component](https://docs.appian.com/suite/help/24.4/Grid_Row_Component.html) |
| Event History List ✅ | `a!eventHistoryListField` | "Displays the event history for one or more record types." | `eventData` takes `a!eventData`. Supports comments. An audit trail. | [Event_History_List_Component](https://docs.appian.com/suite/help/24.4/Event_History_List_Component.html) |
| *Event Data* ✅ | `a!eventData` | "This function determines the event data to display for a single record type in the Event History List component." | Sorted by timestamp, newest first. | [Event_Data_Component](https://docs.appian.com/suite/help/24.4/Event_Data_Component.html) |

## 7. Charts

Most chart pages list parameters by display name only (e.g. "X-Axis Title"), so parameter keywords are not repeated here.

**Two data modes** (stated on the chart pages):
- A **record type** in `data`, configured with `config`, `a!grouping` and `a!measure`. When `data` is a record type, `categories` and `series` are ignored.
- **Manual** `categories` and `series` (`a!chartSeries`), recommended for web-service record types without data sync.

| Component | Function (old versions) | Definition | Source |
|---|---|---|---|
| Column Chart ✅ | `a!columnChartField` | "Displays numerical data as vertical bars." | [Column_Chart_Component](https://docs.appian.com/suite/help/24.4/Column_Chart_Component.html) |
| Bar Chart ✅ | `a!barChartField` (`a!barChartField_21r4`) | "Displays numerical data as horizontal bars." | [Bar_Chart_Component](https://docs.appian.com/suite/help/24.4/Bar_Chart_Component.html) |
| Line Chart ✅ | `a!lineChartField` (`a!lineChartField_19r1`) | "Displays a series of numerical data as points connected by lines." | [Line_Chart_Component](https://docs.appian.com/suite/help/24.4/Line_Chart_Component.html) |
| Area Chart ✅ | `a!areaChartField` | "Displays a series of numerical data as points connected by lines with the area between the line and axis shaded." | [Area_Chart_Component](https://docs.appian.com/suite/help/24.4/Area_Chart_Component.html) |
| Pie Chart ✅ | `a!pieChartField` | "Displays numerical data as slices of a single circle." | [Pie_Chart_Component](https://docs.appian.com/suite/help/24.4/Pie_Chart_Component.html) |
| Scatter Chart ✅ | `a!scatterChartField` | "Displays the relationship between two numerical data points." Record type data only, max 5,000 points. | [Scatter_Chart_Component](https://docs.appian.com/suite/help/24.4/Scatter_Chart_Component.html) |
| *Chart Series* ✅ | `a!chartSeries` | "Defines a series of data for a bar, column, line, area, or pie chart. This component is always used within a chart component." | [Chart_Series_Component](https://docs.appian.com/suite/help/24.4/Chart_Series_Component.html) |
| *Chart Reference Line* ✅ | `a!chartReferenceLine` | "Contains the reference line value for each threshold that is defined on a column, bar, line, or area chart." Usually a business threshold, so capture it as a rule. | [Chart_Reference_Line_Component](https://docs.appian.com/suite/help/24.4/Chart_Reference_Line_Component.html) |
| *Column / Bar / Line / Area / Pie Chart Config* ✅ | `a!columnChartConfig`, `a!barChartConfig`, `a!lineChartConfig`, `a!areaChartConfig`, `a!pieChartConfig` | "Contains configuration for how to display data in a [column/bar/line/area/pie] chart." Used only with a record type data source. `dataLimit` defaults to 100 (range 1–5,000). | [Column](https://docs.appian.com/suite/help/24.4/Column_Chart_Config_Component.html) · [Bar](https://docs.appian.com/suite/help/24.4/Bar_Chart_Config_Component.html) · [Line](https://docs.appian.com/suite/help/24.4/Line_Chart_Config_Component.html) · [Area](https://docs.appian.com/suite/help/24.4/Area_Chart_Config_Component.html) · [Pie](https://docs.appian.com/suite/help/24.4/Pie_Chart_Config_Component.html) |
| *Grouping* ✅ | `a!grouping` | "Determines the fields to group by in a query or chart that uses a record type as the source." Also used in `a!queryRecordType` through `a!aggregationFields`. | [Grouping_Component](https://docs.appian.com/suite/help/24.4/Grouping_Component.html) |
| *Measure* ✅ | `a!measure` | "Determines the numerical values to display on a query, chart, or KPI." Functions: COUNT, SUM, MIN, MAX, AVG, DISTINCT_COUNT. | [Measure_Component](https://docs.appian.com/suite/help/24.4/Measure_Component.html) |
| *Chart Custom Color Scheme* ✅ | `a!colorSchemeCustom` | "A custom list of colors to apply to any chart." Up to 12 hex colors. | [Chart_Custom_Color_Scheme_Component](https://docs.appian.com/suite/help/24.4/Chart_Custom_Color_Scheme_Component.html) |

## 8. Pickers ⚠️ not verified

The definitions below are paraphrased from the 24.4 index page, so the page link is confirmed. The function names were not verified, because the batch for these pages was stopped before it saved.

| Component | Function ⚠️ | Definition (index page) | Source |
|---|---|---|---|
| User Picker | `a!pickerFieldUsers` | Autocompleting input for choosing one or more users. | [User_Picker_Component](https://docs.appian.com/suite/help/24.4/User_Picker_Component.html) |
| Group Picker | `a!pickerFieldGroups` | Autocompleting input for choosing one or more groups. | [Group_Picker_Component](https://docs.appian.com/suite/help/24.4/Group_Picker_Component.html) |
| User and Group Picker | `a!pickerFieldUsersAndGroups` | Autocompleting input for choosing users or groups. | [User_and_Group_Picker_Component](https://docs.appian.com/suite/help/24.4/User_and_Group_Picker_Component.html) |
| Record Picker | `a!pickerFieldRecords` | Autocompleting input for choosing records of one record type, shown by record title. | [Record_Picker_Component](https://docs.appian.com/suite/help/24.4/Record_Picker_Component.html) |
| Document Picker | `a!pickerFieldDocuments` | Autocompleting input for choosing documents. | [Document_Picker_Component](https://docs.appian.com/suite/help/24.4/Document_Picker_Component.html) |
| Folder Picker | `a!pickerFieldFolders` | Autocompleting input for choosing folders. | [Folder_Picker_Component](https://docs.appian.com/suite/help/24.4/Folder_Picker_Component.html) |
| Document and Folder Picker | `a!pickerFieldDocumentsAndFolders` | Autocompleting input for choosing documents or folders. | [Document_and_Folder_Picker_Component](https://docs.appian.com/suite/help/24.4/Document_and_Folder_Picker_Component.html) |
| Custom Picker | `a!pickerFieldCustom` | Autocompleting input for choosing items from any data set. | [Custom_Picker_Component](https://docs.appian.com/suite/help/24.4/Custom_Picker_Component.html) |

## 9. Browsers ⚠️ not verified

These are hierarchy browsers: the user moves through a structure and selects one item. Same caveat as the pickers.

| Component | Function ⚠️ | Definition (index page) | Source |
|---|---|---|---|
| Document Browser | `a!documentBrowserFieldColumns` | Browse folders and select a document. | [Document_Browser_Component](https://docs.appian.com/suite/help/24.4/Document_Browser_Component.html) |
| Folder Browser | `a!folderBrowserFieldColumns` | Browse folders and select a folder. | [Folder_Browser_Component](https://docs.appian.com/suite/help/24.4/Folder_Browser_Component.html) |
| Document and Folder Browser | `a!documentAndFolderBrowserFieldColumns` | Browse folders and select a document or folder. | [Document_and_Folder_Browser_Component](https://docs.appian.com/suite/help/24.4/Document_and_Folder_Browser_Component.html) |
| Group Browser | `a!groupBrowserFieldColumns` | Browse group membership and select one group. | [Group_Browser_Components](https://docs.appian.com/suite/help/24.4/Group_Browser_Components.html) |
| User Browser | `a!userBrowserFieldColumns` | Browse group membership and select one user. | [User_Browser_Components](https://docs.appian.com/suite/help/24.4/User_Browser_Components.html) |
| User and Group Browser | `a!userAndGroupBrowserFieldColumns` | Browse group membership and select one user or group. | [User_and_Group_Browser_Components](https://docs.appian.com/suite/help/24.4/User_and_Group_Browser_Components.html) |
| Hierarchy Browser (Columns) | `a!hierarchyBrowserFieldColumns` | Hierarchical data as drillable columns. | [Columns_Browser_Component](https://docs.appian.com/suite/help/24.4/Columns_Browser_Component.html) |
| Hierarchy Browser (Tree) | `a!hierarchyBrowserFieldTree` | Hierarchical data as a drillable tree. | [Tree_Browser_Component](https://docs.appian.com/suite/help/24.4/Tree_Browser_Component.html) |
| Org Chart | `a!orgChartField` | Organizational structure based on users' Supervisor field. | [Org_Chart_Component](https://docs.appian.com/suite/help/24.4/Org_Chart_Component.html) |
| *Hierarchy Browser Node (Columns / Tree)* | `a!hierarchyBrowserFieldColumnsNode`, `a!hierarchyBrowserFieldTreeNode` | Node display configuration for the hierarchy browsers. | [Columns node](https://docs.appian.com/suite/help/24.4/Columns_Browser_Node_Component.html) · [Tree node](https://docs.appian.com/suite/help/24.4/Tree_Browser_Node_Component.html) |

## 10. What to read in SAIL besides components (migration guidance, not Appian text)

These are where interface logic lives. Inventory them as rules or actions (see "Appian-specific traps" in `agents/appian-inventory/appian-inventory.agent.md`).

| Construct | Why it matters |
|---|---|
| `a!localVariables`, `a!refreshVariable`, `load()`, `with()` | Screen state. A step-index variable means a wizard, which is a UI state machine. |
| `saveInto` with `a!save` on buttons, links and inputs | Assignments made on user action: business logic and possible status changes. |
| `a!writeToDataStoreEntity`, `a!writeRecords`, `a!deleteFromDataStoreEntities`, `a!startProcess`, `a!submitUploadedFiles` in `saveInto` | Direct writes from the UI with no process model in between. Possible bypass paths. See [process-nodes-and-smart-services.md](process-nodes-and-smart-services.md). |
| `a!queryEntity`, `a!queryRecordType`, `a!queryProcessAnalytics`, `rule!` calls, integration calls | Data reads and dependencies. Check paging and queries inside grid column `value`. |
| `showWhen`, `disabled`, `readOnly`, `required`, `validations`, `validationGroup` | Conditional UI and validations. Capture them as business rules. |
| `a!isUserMemberOfGroup`, `loggedInUser()` | UI-level authorization. Add to the security matrix. |

## 11. Names in older exports

- **Old versions** (listed per component above) use a `_NNrN` suffix. They are the same component saved under an older Appian version.
- **Legacy grid column:** `a!gridTextColumn` is the older form of `a!gridColumn` (stated on the Grid Column page). Other legacy grid functions (`a!gridImageColumn`, `a!pagingInfo`) and `a!buttonWidgetSubmit` are not confirmed from these pages.
- **`SYSTEM_SYSRULES_*` names in raw XML** are system functions or components, and `fn!` is a built-in or plugin function; check `plugins.txt`. This comes from our export analysis, not from these pages.
- Components whose pages give a mobile or version start, such as Card Choices on mobile from 22.1, may be missing from a 21.4 export.
