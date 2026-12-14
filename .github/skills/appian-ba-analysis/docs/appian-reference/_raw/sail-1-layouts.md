# Raw notes: SAIL components batch 1 - layouts

### Billboard Layout Component
- URL: https://docs.appian.com/suite/help/24.4/Billboard_Layout.html
- Function: a!billboardLayout; old version listed: a!billboardLayout_19r1
- Definition: "Displays a background color, image, or video with optional overlay content."
- Parameters: backgroundMedia, backgroundColor, showWhen, height, marginBelow, overlay, accessibilityText, marginAbove, backgroundMediaPositionHorizontal, backgroundMediaPositionVertical
- Used inside / with: overlay parameter takes a!columnOverlay, a!barOverlay, or a!fullOverlay; only one overlay type (or none) per billboard. Parent container not stated.
- Notes: a!billboardLayout_19r1 listed under Old Versions (replaced to allow choosing bar, column or full overlay style). Offline Mobile compatible; in offline interfaces only document images supported for backgroundMedia (not user images, web images, web videos). accessibilityText "Used only for accessibility; produces no visible change." Incompatible with sync-time custom record fields, real-time custom record fields (unless configured with Custom Field functions), process reports, process events, process autoscaling. Overlay content that does not fit scrolls vertically. Height "AUTO" shows background media fully; with no background media renders as medium. Background video plays automatically without audio.

### Box Layout
- URL: https://docs.appian.com/suite/help/24.4/Box_Layout.html
- Function: a!boxLayout
- Definition: "Displays any arrangement of layouts and components within a box on an interface."
- Parameters: label, contents, style, showWhen, isCollapsible, isInitiallyCollapsed, marginBelow, accessibilityText, padding, shape, marginAbove, showBorder, showShadow, labelSize, labelHeadingTag
- Used inside / with: not stated
- Notes: Offline Mobile compatible; Portals compatible. accessibilityText and labelHeadingTag produce no visible change. Incompatible with sync-time custom record fields, real-time custom record fields (must use Custom Field functions), process reports, process events, process autoscaling. Deprecation: none stated.

### Card Group Layout Component
- URL: https://docs.appian.com/suite/help/24.4/card-group-layout.html
- Function: a!cardGroupLayout
- Definition: "Displays an arrangement of cards, with the same width and height."
- Parameters: label, labelPosition, helpTooltip, cards, spacing, cardWidth, fillContainer, cardHeight, showWhen, marginAbove, marginBelow
- Used inside / with: cards parameter takes cards created with a!cardLayout(). Parent container not stated.
- Notes: When fillContainer is false, cards have fixed width and cannot shrink below it; cards in a group always have matching widths. Card order follows locale reading order (LTR / RTL). Compatible with Portals and Offline Mobile. Incompatible with sync-time and real-time custom record fields (real-time must use Custom Field functions), process reports, process events, process autoscaling. Hidden layout (showWhen false) is not evaluated. Deprecation, accessibility: not stated.

### Card Layout Component
- URL: https://docs.appian.com/suite/help/24.4/card_layout.html
- Function: a!cardLayout
- Definition: "Displays any arrangement of layouts and components within a card on an interface. Can be styled or linked."
- Parameters: contents, link, height, style, showBorder, showShadow, tooltip, showWhen, marginBelow, accessibilityText, padding, shape, marginAbove, decorativeBarPosition, decorativeBarColor, borderColor
- Used inside / with: not stated
- Notes: decorativeBarColor is ignored unless decorativeBarPosition is set. accessibilityText "Used only for accessibility; produces no visible change." Offline Mobile compatible. Incompatible with sync-time custom record fields, real-time custom record fields (must use Custom Field functions), process reports, process events, process autoscaling. showWhen false = hidden and not evaluated. Deprecation: not stated.

### Columns Layout
- URL: https://docs.appian.com/suite/help/24.4/Columns_Layout.html
- Function: a!columnsLayout
- Definition: "Displays any number of columns alongside each other."
- Parameters: columns, alignVertical, showWhen, marginBelow, stackWhen, showDividers, spacing, marginAbove
- Used inside / with: columns parameter takes a!columnLayout(). Parent container not stated (example shows columns layout nested in another columns layout).
- Notes: Columns stack on narrow screens / mobile; stack by default on mobile phones. Offline Mobile and Portals compatible. Incompatible with sync-time custom record fields, real-time custom record fields (use Custom Field functions), process reports, process events, process autoscaling. Deprecation, accessibility: not stated.

### Form Layout
- URL: https://docs.appian.com/suite/help/24.4/Form_Layout.html
- Function: a!formLayout; old version listed: a!formLayout_17r1
- Definition: "Displays any arrangement of layouts and components beneath a title and above buttons."
- Parameters: label, instructions, contents, buttons, validations, validationGroup, skipAutoFocus, showWhen
- Used inside / with: "Use this as the top-level layout for start and task forms." Buttons arranged with a!buttonLayout(); buttons must be in the buttons parameter (not contents) for auto scrolling in wizards to work; a button layout must be present for a back button to appear for activity-chained tasks.
- Notes: a!formLayout_17r1 is old version (replaced firstColumnContents/secondColumnContents with contents; supports more than two columns). "This component cannot be read-only or disabled." Validation group values cannot contain spaces. Form validations are for problems not specific to a single component. Offline Mobile compatible. Incompatible with sync-time and real-time custom record fields, process reports, process events, process autoscaling. Accessibility: not stated.

### Header Content Layout Component
- URL: https://docs.appian.com/suite/help/24.4/Header_Layout.html
- Function: a!headerContentLayout
- Definition: "Displays any arrangement of layouts and components beneath a billboard or card header that is flush with the edge of the page."
- Parameters: header, contents, showWhen, backgroundColor, contentsPadding, isHeaderFixed
- Used inside / with: "a top-level layout and cannot be nested within other layouts." header configured with a!billboardLayout() or a!cardLayout().
- Notes: Does not display the report title when viewed in Tempo and embedded interfaces. isHeaderFixed is ignored when contents use a pane layout. If fixed header used with a record header, neither is fixed unless both set to fixed. Billboard videos must be direct source URLs (not stored in the application, not pages with video players). Advises checking fixed headers on multiple screen sizes. Offline Mobile compatible. Incompatible with sync-time and real-time custom record fields, process reports, process events, process autoscaling. Deprecation, accessibility: not stated.

### Pane Layout
- URL: https://docs.appian.com/suite/help/24.4/Pane_Layout.html
- Function: a!paneLayout
- Definition: "Displays two or three vertical panes, each with independent scrolling."
- Parameters: panes, showWhen
- Used inside / with: Top-level layout; cannot place other components next to it, nest it inside other components, or have more than one per interface. Can be used in the contents parameter of a header content layout. panes contain a!pane.
- Notes: Two or three panes per layout. In Appian Mobile, panes become columns that cannot scroll independently (side by side on tablets, stacked on phones, can produce very long pages); mobile browsers do not convert the layout. Compatible with Portals and Offline Mobile. Incompatible with sync-time and real-time custom record fields, process reports, process events, process autoscaling. Deprecation, accessibility: not stated.

### Section Layout Component
- URL: https://docs.appian.com/suite/help/24.4/Section_Layout.html
- Function: a!sectionLayout; old version listed: a!sectionLayout_17r1
- Definition: "Displays any arrangement of layouts and components beneath a section title on an interface."
- Parameters: label, contents, validations, validationGroup, isCollapsible, isInitiallyCollapsed, showWhen, divider, marginBelow, accessibilityText, labelIcon, iconAltText, labelSize, labelHeadingTag, labelColor, dividerColor, dividerWeight, marginAbove
- Used inside / with: not stated (nested sections shown; inner-section validations also appear in the outer section)
- Notes: "This layout requires Appian for Mobile Devices version 17.2 or later." a!sectionLayout_17r1 old version (replaced firstColumnContents/secondColumnContents with contents; supports more than two columns). Sections with validation messages cannot be collapsed and are expanded even if isInitiallyCollapsed is true. validationGroup values cannot contain spaces. labelHeadingTag no visible change (screen readers), default depends on label size; iconAltText for screen readers. Compatible with Portals and Offline Mobile. Incompatible with sync-time custom record fields, real-time custom record fields (use Custom Field functions), process reports, process events, process autoscaling.

### Side By Side Layout
- URL: https://docs.appian.com/suite/help/24.4/Side_By_Side_Layout.html
- Function: a!sideBySideLayout
- Definition: "Displays components alongside each other."
- Parameters: items, alignVertical, showWhen, spacing, marginBelow, stackWhen, marginAbove
- Used inside / with: items parameter takes a!sideBySideItem. Parent container not stated.
- Notes: Offline Mobile and Portals compatible. Incompatible with sync-time custom record fields, real-time custom record fields (use Custom Field functions), process reports, process events, process autoscaling. Deprecation, accessibility, limits: not stated.

### Bar Overlay
- URL: https://docs.appian.com/suite/help/24.4/bar-overlay.html
- Function: a!barOverlay
- Definition: "Displays a horizontal bar overlay for use in billboard layout."
- Parameters: position, contents, showWhen, style, padding
- Used inside / with: for use in billboard layout (example: overlay parameter of a!billboardLayout()). contents accepts Box, Button, Card, Columns, Image, Link, Milestone, Progress Bar, Rich Text Display, Section, Side By Side.
- Notes: Offline Mobile compatible. Incompatible with sync-time and real-time custom record fields (real-time must use Custom Field functions), process reports, process events, process autoscaling. showWhen false = hidden and not evaluated. Deprecation, accessibility: not stated.

### Column Layout
- URL: https://docs.appian.com/suite/help/24.4/Column_Layout.html
- Function: a!columnLayout
- Definition: "Displays a column that can be used within the columns layout."
- Parameters: contents, width, showWhen
- Used inside / with: within the columns layout (a!columnsLayout). contents does not support form layout, header content layout, or column layout; all other layouts (including columns layout) allowed.
- Notes: width values: "AUTO" (default), relative "1X" through "10X", fixed widths such as "NARROW" ... "WIDE_PLUS". Offline Mobile and Portals compatible. Incompatible with sync-time custom record fields, real-time custom record fields (require Custom Field functions), process reports, process events, process autoscaling. Deprecation, accessibility: not stated.

### Column Overlay
- URL: https://docs.appian.com/suite/help/24.4/column-overlay.html
- Function: a!columnOverlay
- Definition: "Displays a vertical column overlay for use in billboard layout."
- Parameters: alignVertical, position, width, contents, showWhen, style, padding
- Used inside / with: for use in billboard layout (example: overlay parameter of a!billboardLayout). contents accepts only Box, Button, Card, Columns, Image, Link, Milestone, Progress Bar, Rich Text Display, Section, Side By Side.
- Notes: showWhen false = hidden and not evaluated. Mobile, deprecation, accessibility, feature compatibility: not stated (as extracted).

### Full Overlay
- URL: https://docs.appian.com/suite/help/24.4/full-overlay.html
- Function: a!fullOverlay
- Definition: "Displays an overlay that covers the entire billboard layout."
- Parameters: alignVertical, contents, showWhen, style, padding
- Used inside / with: billboard layout (example: overlay parameter of a!billboardLayout). contents accepts only Box, Button, Card, Columns, Image, Link, Milestone, Progress Bar, Rich Text Display, Section, Side By Side.
- Notes: Offline Mobile compatible. Incompatible with sync-time custom record fields, real-time custom record fields (use Custom Field functions), process reports, process events, process autoscaling. Deprecation, accessibility: not stated.

### Pane Component
- URL: https://docs.appian.com/suite/help/24.4/Pane_Component.html
- Function: a!pane
- Definition: "Displays a pane within a pane layout."
- Parameters: contents, width, backgroundColor, showWhen, padding, accessibilityText
- Used inside / with: within a pane layout (a!paneLayout)
- Notes: Each pane needs a unique accessibilityText describing its content; avoid terms "main," "navigation," "section," "form," "search," "header," "footer," "article," "region." In Appian Mobile app panes convert to columns that cannot scroll independently (side by side on tablets, stacked on phones); mobile browsers do not convert. Compatible with Portals and Offline Mobile. Incompatible with sync-time and real-time custom record fields (use Custom Field functions), process reports, process events, process autoscaling. Deprecation: not stated.

### Side By Side Item
- URL: https://docs.appian.com/suite/help/24.4/Side_By_Side_Item.html
- Function: a!sideBySideItem
- Definition: "Displays one item within a side by side layout."
- Parameters: item, width, showWhen
- Used inside / with: within a side by side layout (a!sideBySideLayout). item cannot be a grid, hierarchy browser, org chart, or layout.
- Notes: Use "MINIMIZE" width for fixed-width items (images, buttons); relative widths for items whose size depends on layout/user interaction. Offline Mobile compatible. Incompatible with sync-time and real-time custom record fields, process reports, process events, process autoscaling. Deprecation, accessibility: not stated.
