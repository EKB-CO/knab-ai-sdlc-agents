# Raw notes: SAIL 3b - display types (gauge sub-components, images, rich text items) and action components

Source: Appian 24.4 docs, fetched raw HTML via curl; all 18 pages returned HTTP 200.
Common to all pages unless noted: the "Feature compatibility" table lists Sync-Time Custom Record Fields, Real-Time Custom Record Fields ("Custom record fields that evaluate in real time must be configured using one or more Custom Field functions."), Process Reports, Process Events and Process Autoscaling ("Cannot be used in autoscaled processes.") as Incompatible. Portals / Offline Mobile status is given per block.

### Gauge Fraction
- URL: https://docs.appian.com/suite/help/24.4/Gauge_Fraction_Component.html
- Function: a!gaugeFraction( denominator )
- Definition: "Displays text in a fractional format for use within the gauge field primaryText parameter."
- Parameters: denominator
- Used inside / with: gauge field primaryText parameter (a!gaugeField primarytext in example). "This component captures the percentage value from its parent gauge and automatically calculates the numerator based on the provided denominator, rounding to an integer."
- Notes: denominator "cannot be negative. Default: 100." Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Gauge Icon
- URL: https://docs.appian.com/suite/help/24.4/Gauge_Icon_Component.html
- Function: a!gaugeIcon( icon, altText, color )
- Definition: "Displays an icon for use within the gauge field primaryText parameter."
- Parameters: icon, altText, color
- Used inside / with: gauge field primaryText parameter. color "Defaults to the gauge field color"; percentage accessible via fv!percentage.
- Notes: altText is "Equivalent alternate text to display in the hover tooltip and for use by screen readers." color valid values: any valid hex color or "ACCENT", "POSITIVE", "NEGATIVE". Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Gauge Percentage
- URL: https://docs.appian.com/suite/help/24.4/Gauge_Percentage_Component.html
- Function: a!gaugePercentage( label, labelPosition, instructions, helpTooltip, percentage, primaryText, secondaryText, color, size, align, accessibilityText, showWhen, tooltip )
- Definition: "Displays the configured percentage of the gauge as an integer for use within the gauge field primaryText parameter."
- Parameters: label, labelPosition, instructions, helpTooltip, percentage, primaryText, secondaryText, color, size, align, accessibilityText, showWhen, tooltip
- Used inside / with: gauge field primaryText parameter. Page tip: "This component does not require any parameters. It captures the percentage value from its parent gauge and displays that value in the center, rounded to an integer. The below table is just for reference."
- Notes: Example uses a!gaugePercentage() with no arguments. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Document Image
- URL: https://docs.appian.com/suite/help/24.4/Document_Image_Component.html
- Function: a!documentImage( document, altText, caption, link, showWhen )
- Definition: "Displays an image from document management for use in an image, rich text display, tree browser, billboard layout component, or in a grid column component in a Read-Only Grid."
- Parameters: document, altText, caption, link, showWhen
- Used inside / with: image, rich text display, tree browser, billboard layout, grid column in a Read-Only Grid (per definition). link accepts a!authorizationLink(), a!documentDownloadLink(), a!dynamicLink(), a!newsEntryLink(), a!processTaskLink(), a!recordLink(), a!reportLink(), a!startProcessLink(), a!submitLink(), a!userRecordLink(), a!safeLink().
- Notes: Supported document types: JPG, JPEG, PNG, GIF, SVG, BMP. altText "read by screen readers; see accessibility considerations". Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### User Image
- URL: https://docs.appian.com/suite/help/24.4/User_Image_Component.html
- Function: a!userImage( user, altText, caption, link, showWhen )
- Definition: "Displays a user's profile photo for use in an image, rich text display, tree browser, billboard layout component, or in a grid column component in a Read-Only Grid."
- Parameters: user, altText, caption, link, showWhen
- Used inside / with: image, rich text display, tree browser, billboard layout, grid column in a Read-Only Grid (per definition). link accepts the same link list as Document Image.
- Notes: "When no user is provided, the default profile picture is shown." altText read by screen readers. Portals: Incompatible. Offline Mobile: Incompatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Web Image
- URL: https://docs.appian.com/suite/help/24.4/Web_Image_Component.html
- Function: a!webImage( source, altText, caption, link, showWhen )
- Definition: "Displays an image from the web for use in an image, rich text display, tree browser, or billboard layout component, or in a grid column component in a read-only grid."
- Parameters: source, altText, caption, link, showWhen
- Used inside / with: image, rich text display, tree browser, billboard layout, grid column in a read-only grid (per definition). source type SafeURI. link accepts the same link list as Document Image.
- Notes: altText read by screen readers. Portals: Compatible. Offline Mobile: Incompatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text Bulleted List
- URL: https://docs.appian.com/suite/help/24.4/Bulleted_List_Component.html
- Function: a!richTextBulletedList( items, showWhen )
- Definition: "Displays a bulleted list within a rich text display component."
- Parameters: items, showWhen
- Used inside / with: rich text display component. items can be formatted with a!richTextItem(); nested lists via a!richTextListItem().
- Notes: "Bulleted lists cannot be nested within a rich text item." Null/empty items: no list displayed; null values in items: no text for those items. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text Icon
- URL: https://docs.appian.com/suite/help/24.4/Styled_Icon_Component.html
- Function: a!richTextIcon( icon, altText, caption, size, color, link, linkStyle, showWhen )
- Definition: "Displays an icon for use in rich text display. Icons can be formatted by configuring a color, size, or link."
- Parameters: icon, altText, caption, size, color, link, linkStyle, showWhen
- Used inside / with: rich text display. Decorative-icon behavior applies when used in Button, Card choices, Gauge, Rich text display, Section layout, Stamp. link accepts the same link list as Document Image.
- Notes: Accessibility: for a decorative icon "you should not include the altText, caption, or link parameters"; Appian then marks it decorative and screen readers skip it (in the listed components). Nested rich text with conflicting styles: innermost style displayed. Page says to show documents as images within rich text, see Rich Text Image. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text Image
- URL: https://docs.appian.com/suite/help/24.4/Inline_Image_Component.html
- Function: a!richTextImage( image, showWhen )
- Definition: "Displays an icon-sized image within a rich text display component. To show icons within rich text, see Rich Text Icon."
- Parameters: image, showWhen
- Used inside / with: rich text display component. image is "Required image to display in the node, created with a!documentImage(),a!userImage(), and a!webImage()."
- Notes: Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text List Item
- URL: https://docs.appian.com/suite/help/24.4/List_Item_Component.html
- Function: a!richTextListItem( text, nestedList, showWhen )
- Definition: "Displays a nested list within a bulleted or numbered list in a rich text display component."
- Parameters: text, nestedList, showWhen
- Used inside / with: bulleted or numbered list in a rich text display. text formatted with a!richTextItem(); nestedList uses a!richTextBulletedList() or a!richTextNumberedList().
- Notes: "A nested list doesn't need to be the same type of list as its parent list." Null text: no text; null nestedList: no nested list. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text Numbered List
- URL: https://docs.appian.com/suite/help/24.4/Numbered_List_Component.html
- Function: a!richTextNumberedList( items, showWhen )
- Definition: "Displays a numbered list within a rich text display component."
- Parameters: items, showWhen
- Used inside / with: rich text display component (example inside a!richTextDisplayField value). items formatted with a!richTextItem(); nested lists via a!richTextListItem().
- Notes: "Numbered lists cannot be nested within a rich text item." Numbering: top level Arabic numerals, second level letters, third level lower-case Roman numerals, then repeats. Null/empty items: no list. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Rich Text Item
- URL: https://docs.appian.com/suite/help/24.4/Styled_Text_Component.html
- Function: a!richTextItem( text, style, size, color, link, linkStyle, showWhen ); old version listed: a!richTextItem_18r1
- Definition: "Displays a text item within a rich text display component. Text can be formatted by configuring a style, color, size, or link."
- Parameters: text, style, size, color, link, linkStyle, showWhen
- Used inside / with: rich text display component. link accepts the same link list as Document Image.
- Notes: Old version a!richTextItem_18r1; reason for update: "New version supports multiple values in the style parameter, as well as custom hex colors." style is a Text Array (multiple styles allowed). Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities.

### Button Array Layout
- URL: https://docs.appian.com/suite/help/24.4/Button_Array_Layout.html
- Function: a!buttonArrayLayout( buttons, showWhen, align, marginBelow, accessibilityText )
- Definition: "Displays a list of buttons in the order they are specified. Use this layout for buttons within interfaces rather than for submission buttons at the bottom of forms"
- Parameters: buttons, showWhen, align, marginBelow, accessibilityText
- Used inside / with: buttons is an "Array of buttons created with a!buttonWidget()."
- Notes: "This layout cannot be selected from the interface component picker in the design view." One button renders right-justified; more than one render left-justified. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Button Layout
- URL: https://docs.appian.com/suite/help/24.4/Button_Layout.html
- Function: a!buttonLayout( primaryButtons, secondaryButtons, accessibilityText, showWhen )
- Definition: "Displays a list of buttons grouped by prominence. Use this layout in cases where prominence needs to be explicitly specified."
- Parameters: primaryButtons, secondaryButtons, accessibilityText, showWhen
- Used inside / with: primaryButtons and secondaryButtons take arrays of buttons created with a!buttonWidget().
- Notes: Web and tablets: horizontal list, most prominent far right. Mobile phones: vertical, most prominent at top. primaryButtons: first item most prominent; secondaryButtons: first item least prominent. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Link Component
- URL: https://docs.appian.com/suite/help/24.4/Link_Component.html
- Function: a!linkField( label, instructions, links, labelPosition, align, helpTooltip, showWhen, accessibilityText )
- Definition: "Displays one or more links of any link type, including document links, task links, record view links, external web page links, and dynamic links that update variables. Link types serve two main purposes: to navigate to objects, such as tasks and records, or to perform actions, such as downloading documents or starting processes."
- Parameters: label, instructions, links, labelPosition, align, helpTooltip, showWhen, accessibilityText
- Used inside / with: links accepts a!authorizationLink(), a!documentDownloadLink(), a!dynamicLink(), a!newsEntryLink(), a!processTaskLink(), a!recordLink(), a!reportLink(), a!startProcessLink(), a!submitLink(), a!userRecordLink(), a!safeLink(). align: "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: "Avoid using this component for offline mobile forms because links do not execute when tapped offline." helpTooltip max 500 characters; help icon not shown when labelPosition "COLLAPSED"; COLLAPSED label still read by screen readers. Portals: Compatible. Offline Mobile: Compatible (table). Plus common incompatibilities. Deprecation/old versions: not stated.

### Record Action Component
- URL: https://docs.appian.com/suite/help/24.4/Record_Action_Component.html
- Function: a!recordActionField( actions, style, display, openActionsIn, align, accessibilityText, showWhen, securityOnDemand ); old version listed: a!recordActionField_23r3
- Definition: "Displays a list of record actions with a consistent style. A record action is an end-user action configured within a record type object, such as a related action or record list action."
- Parameters: actions, style, display, openActionsIn, align, accessibilityText, showWhen, securityOnDemand
- Used inside / with: actions is a "List of record action items to display, configured using a!recordActionItem()." Multiple a!recordActionItem() from different record types may be used in one field.
- Notes: Old version a!recordActionField_23r3; reason: added securityOnDemand parameter. securityOnDemand applies to "MENU" and "MENU_ICON" styles; default true (evaluated on click), false evaluates on interface load. Dialog submission refreshes only the record action field where the action was launched; dialog size configured in the record type per action. Portals: Incompatible. Offline Mobile: Incompatible. Plus common incompatibilities.

### Record Action Item
- URL: https://docs.appian.com/suite/help/24.4/Record_Action_Item_Component.html
- Function: a!recordActionItem( action, identifier )
- Definition: "Displays a record action defined within a record action field or a read-only grid that uses a record type as the data source. A record action is an end-user action configured within a record type object, such as a related action or a record list action."
- Parameters: action, identifier
- Used inside / with: record action field (a!recordActionField actions) or read-only grid recordActions parameter (grid with record type source). action is a record action reference via the recordType! domain, e.g. recordType!Case.actions.editCase. In a read-only grid, use fv!identifier as identifier for related actions, with selectable, selectionValue, selectionSaveInto set up.
- Notes: identifier "Only required for related actions"; related-action items do not appear when identifier is null or invalid. Display depends on record type security, process model security, and the action visibility expression. Icon comes from record type config; label and description appear as tooltip. Portals: Incompatible. Offline Mobile: Incompatible. Plus common incompatibilities. Deprecation/old versions: not stated.

### Button Component
- URL: https://docs.appian.com/suite/help/24.4/Button_Component.html
- Function: a!buttonWidget( label, style, confirmMessage, value, saveInto, disabled, submit, validate, validationGroup, size, width, confirmHeader, confirmButtonLabel, cancelButtonLabel, showWhen, icon, accessibilityText, tooltip, recaptchaSaveInto, loadingIndicator, iconPosition, color ); old version listed: a!buttonWidget_23r3
- Definition: "Displays a button that can conditionally be used to submit a form."
- Parameters: label, style, confirmMessage, value, saveInto, disabled, submit, validate, validationGroup, size, width, confirmHeader, confirmButtonLabel, cancelButtonLabel, showWhen, icon, accessibilityText, tooltip, recaptchaSaveInto, loadingIndicator, iconPosition, color
- Used inside / with: not stated on this page as a parent parameter (the Button Layout / Button Array Layout pages state they take a!buttonWidget()). recaptchaSaveInto: "Only for use in Portals", used with a!verifyRecaptcha() (a!save() nested inside it).
- Notes: Old version a!buttonWidget_23r3; reason: "Added more flexible options for button styling with a new color parameter and updated style parameter." validationGroup value cannot contain spaces. width default: "FILL" on phone size screens, "MINIMIZE" on wider screens. tooltip shows on mouseover (web) or long press (mobile). Button shapes can only be configured on sites, not per component. reCAPTCHA does not work within Appian designer (always evaluates onError). submit true required to submit a start form or task. Portals: Compatible. Offline Mobile: Compatible. Plus common incompatibilities.
