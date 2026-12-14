# Raw notes: SAIL 2b - Selection components

### Card Choices Component
- URL: https://docs.appian.com/suite/help/24.4/card-choices-component.html
- Function: a!cardChoiceField (no versioned variants stated)
- Definition: "Displays a set of cards from which the user may select one or many cards and saves a value based on the selected choice." "The card choices component allows you to create a set of choices using data from records, entities, data subsets, a dictionary, a list of data, or a list of mappings."
- Parameters: label, labelPosition, instructions, helpTooltip, data, sort, cardTemplate, value, saveInto, maxSelections, align, showShadow, required, requiredMessage, disabled, validations, validationGroup, showWhen, accessibilityText, spacing
- Used inside / with: cardTemplate takes a!cardTemplateTile(), a!cardTemplateBarTextJustified(), or a!cardTemplateBarTextStacked(). "To control the number of cards in each row, put the card choices component in a columns layout with a specified width." Related recipe: Cards as Choices Pattern; see also Cards Layout.
- Notes: value = "Value of choice card to display as selected."; saveInto = "One or more variables that are updated when a card is selected." Whether an index or id is saved: not stated. maxSelections = "Maximum number of allowed selections"; validation message shown once exceeded (when > 1). Sort parameter logic evaluates after query/data subset sorting. "The card choices component is supported on mobile versions starting with 22.1." Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation: not stated.

### Checkbox By Index Component
- URL: https://docs.appian.com/suite/help/24.4/Checkbox_By_Index_Component.html
- Function: a!checkboxFieldByIndex (no versioned variants stated)
- Definition: "Displays a limited set of choices from which the user may select none, one, or many items and saves the indices of the selected choices." "To save a value instead of an index, use checkboxes."
- Parameters: label, instructions, required, disabled, choiceLabels, value, validations, saveInto, validationGroup, requiredMessage, align, labelPosition, helpTooltip, choiceLayout, accessibilityText, showWhen, choiceStyle
- Used inside / with: align: "Appian recommends this setting only be used inside the Grid Layout component."
- Notes: Saves indices of selected choices; single selection saves a single-item array; no selection saves null. "This component is not available from the interface component picker in the design view." choiceLabels cannot be null; choices display in choiceLabels order. "COMPACT" choiceLayout for short labels only (labels over two lines truncated); use "STACKED" for long labels. validationGroup cannot contain spaces. helpTooltip max 500 characters. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Checkbox Component
- URL: https://docs.appian.com/suite/help/24.4/Checkbox_Component.html
- Function: a!checkboxField; old version a!checkboxField_23r3
- Definition: "Displays a limited set of choices from which the user may select none, one, or many items and saves the values of the selected choices." (second clause as reported by fetch summary; exact wording of the second clause not confirmed verbatim)
- Parameters: label, instructions, required, disabled, choiceLabels, choiceValues, value, validations, saveInto, validationGroup, requiredMessage, align, labelPosition, helpTooltip, choiceLayout, accessibilityText, showWhen, choiceStyle, spacing, data, sort
- Used inside / with: align recommended only "inside the Grid Layout component". With a record type as data, choices come from record fields (records-powered component). "If the choice is exclusive, then consider using radio buttons or a dropdown."; multiple dropdown suggested for many choices.
- Notes: Saves choice values, not indexes (use checkboxes by index for indexes). Single selection saves a single-item array; no selection saves null. Old version a!checkboxField_23r3: updated to add the ability to use record field values as checkbox choices. Choice labels cannot be null; choice values cannot contain nulls or duplicates; labels and values lists must be same length. "COMPACT" choiceLayout for short labels only (over two lines truncated). helpTooltip max 500 characters. validationGroup cannot contain spaces. Records-powered components max 5,000 rows. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation: not stated.

### Dropdown By Index Component
- URL: https://docs.appian.com/suite/help/24.4/Dropdown_By_Index_Component.html
- Function: a!dropdownFieldByIndex; old version a!dropdownFieldByIndex_20r2
- Definition: "Displays a list of choices for the user to select one item and saves the index of the selected choice." "To save a value instead of the index, use a dropdown component."
- Parameters: label, labelPosition, instructions, required, disabled, choiceLabels, placeholder, value, validations, saveInto, validationGroup, requiredMessage, helpTooltip, accessibilityText, showWhen, searchDisplay
- Used inside / with: not stated
- Notes: saveInto updated "with the choice index when the user changes the selection." Index numbers start at 1. Selected index cannot be empty, less than 1, or greater than length of choiceLabels; passing null makes the placeholder appear selected; placeholder and selected index cannot both be null. choiceLabels cannot be null; options display in choiceLabels order. searchDisplay default "AUTO" shows search box when more than 11 options. Old version _20r2: change was "an optional search box" added and placeholderLabel renamed to placeholder. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation of current version: not stated.

### Dropdown Component
- URL: https://docs.appian.com/suite/help/24.4/Dropdown_Component.html
- Function: a!dropdownField; old version a!dropdownField_20r2
- Definition: "Displays a list of choices for the user to select one item and saves a value based on the selected choice."
- Parameters: label, labelPosition, instructions, required, disabled, choiceLabels, choiceValues, placeholder, value, validations, saveInto, validationGroup, requiredMessage, helpTooltip, accessibilityText, showWhen, searchDisplay, data, sort
- Used inside / with: With a record type as data source, choiceLabels and choiceValues take record fields (records-powered component). Page recommends picker for many options, radio buttons for a small set users should see at once, checkbox or multiple dropdown for none/one/many.
- Notes: saveInto: "One or more variables that are updated with the choice value when the user changes the selection." Placeholder must have text for web users to clear the value (mobile users can always clear). Placeholder and selected value cannot both be null. choiceLabels cannot be null; choiceValues cannot contain nulls or duplicates; same length required. Order follows choiceLabels; with a record type follows sort, else ascending choiceValues. validationGroup cannot contain spaces. searchDisplay "AUTO" default shows search box when more than 11 options (page wording inconsistent elsewhere: "less than 12"). helpTooltip max 500 characters, hidden when labelPosition "COLLAPSED". Records-powered components max 5,000 rows. Old version _20r2: "Added an optional search box and renamed the placeholderLabel parameter to placeholder." Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Minimum version requirement: not stated.

### Multiple Dropdown By Index Component
- URL: https://docs.appian.com/suite/help/24.4/Multiple_Dropdown_By_Index_Component.html
- Function: a!multipleDropdownFieldByIndex; old version a!multipleDropdownFieldByIndex_20r2
- Definition: "Displays a list of choices for the user to select multiple items and saves the indices of the selected choices." "To save a value instead of the index, use a multiple dropdown component."
- Parameters: label, labelPosition, instructions, required, disabled, placeholder, choiceLabels, value, validations, saveInto, validationGroup, requiredMessage, helpTooltip, accessibilityText, showWhen, searchDisplay
- Used inside / with: not stated
- Notes: Saves indices. "If a single item is selected, the system saves a single-item array." "If no selection is made or the selection is cleared, the system saves a null value into the component's Save Selection To field." "Choice index numbers start at 1." Indices cannot be less than 1 or greater than length of choiceLabels; a list passed to selectedIndices cannot contain null. "The choiceLabels argument cannot be null." validationGroup cannot contain spaces. helpTooltip max 500 characters. searchDisplay values "AUTO" (default), "ON", "OFF"; AUTO shows search box when more than 11 options. Old version _20r2 reason: "Added an optional search box." Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Multiple Dropdown Component
- URL: https://docs.appian.com/suite/help/24.4/Multiple_Dropdown_Component.html
- Function: a!multipleDropdownField; old version shown as a!multipledropdownField_20r2 (casing as reported)
- Definition: "Displays a list of choices for the user to select multiple items and saves values based on the selected choices."
- Parameters: label, instructions, required, disabled, placeholder, choiceLabels, choiceValues, value, validations, saveInto, validationGroup, requiredMessage, labelPosition, helpTooltip, accessibilityText, showWhen, searchDisplay, data, sort
- Used inside / with: "If users should only select one choice, use radio buttons or a dropdown component instead." "If there are a large set of options, consider using a picker component." Related recipe: Task Report Pattern.
- Notes: Saves choice values. Single selection saves a single-item array; no selection/cleared saves null into Save Selection To. "Choice Values cannot contain nulls or duplicate values." "The Choice Labels list and Choice Values list must be the same length." "Users can always clear the value using the x icon on web or the Clear link on the mobile application." searchDisplay "AUTO" shows search box when more than 11 options. "Records-powered components can display a maximum of 5,000 rows." Old version _20r2 reason: "Added an optional search box." Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Radio Button By Index Component
- URL: https://docs.appian.com/suite/help/24.4/Radio_Button_By_Index_Component.html
- Function: a!radioButtonFieldByIndex (no versioned variants stated)
- Definition: "Displays a limited set of choices from which the user must select one item and saves the index of the selected choice." "To save a value instead of the index, use radio buttons."
- Parameters: label, instructions, required, disabled, choiceLabels, value, validations, saveInto, validationGroup, requiredMessage, labelPosition, choiceLayout, helpTooltip, accessibilityText, showWhen, choiceStyle
- Used inside / with: not stated
- Notes: saveInto updated "with the choice index when the user changes the selection." Choices display in choiceLabels order; "The choiceLabels argument cannot be null." "COMPACT" choiceLayout for short labels only (over two lines truncated). validationGroup cannot contain spaces. helpTooltip max 500 characters. labelPosition: "ABOVE" (default), "ADJACENT", "COLLAPSED", "JUSTIFIED"; choiceLayout: "STACKED" (default), "COMPACT"; choiceStyle: "STANDARD" (default), "CARDS". Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Radio Button Component
- URL: https://docs.appian.com/suite/help/24.4/Radio_Button_Component.html
- Function: a!radioButtonField; old version a!radioButtonField_23r3
- Definition: "Displays a limited set of choices from which the user must select one item and saves a value based on the selected choice." "To save the index instead of a value, use radio buttons by index."
- Parameters: label, instructions, required, disabled, choiceLabels, choiceValues, value, validations, saveInto, validationGroup, requiredMessage, labelPosition, choiceLayout, helpTooltip, accessibilityText, showWhen, choiceStyle, spacing, data, sort
- Used inside / with: Page recommends checkboxes or multiple dropdown when choices are not exclusive; dropdown for many choices / compact presentation. Record type as data source makes it a records-powered component. Related recipe: Inline Survey.
- Notes: saveInto: "One or more variables that are updated with the choice value when the user changes the selection." Old version _23r3: "Added the ability to use record field values as radio button choices." "COMPACT" choiceLayout "should only be used for radio buttons with short choice labels." choiceLabels cannot be null; choiceValues cannot contain nulls or duplicates; same length required. "Records-powered components can display a maximum of 5,000 rows." Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / minimum version: not stated.

### Bars (Text Stacked) Template
- URL: https://docs.appian.com/suite/help/24.4/card-choices-bars-text-stacked.html
- Function: a!cardTemplateBarTextStacked (no versioned variants stated)
- Definition: "Displays a bar card template with an icon and stacked primary text and secondary text."
- Parameters: id, primaryText, secondaryText, icon, iconColor, iconAltText, tooltip, showWhen
- Used inside / with: "For use in the Card Choice Field cardTemplate parameter."
- Notes: id = "Value that identifies the card" (what is saved: not stated). iconColor: any hex color or "ACCENT" (default), "STANDARD", "SECONDARY", "POSITIVE", "NEGATIVE". showWhen "Determines whether the card is displayed in the set of card choices," default true. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Bars Template
- URL: https://docs.appian.com/suite/help/24.4/card-choices-bars.html
- Function: a!cardTemplateBarTextJustified (no versioned variants stated)
- Definition: "Displays a bar card template with an icon, primary text, and secondary text justified on either side of the card."
- Parameters: id, primaryText, secondaryText, icon, iconColor, iconAltText, tooltip, showWhen
- Used inside / with: "For use in the Card Choice Field cardTemplate parameter."
- Notes: id = "Value that identifies the card" (what is saved: not stated). "Spacing and truncation look different in the bars template"; page advises keeping secondary text short. iconColor: any hex color or "ACCENT" (default), "STANDARD", "SECONDARY", "POSITIVE", "NEGATIVE". showWhen default true; false hides the card. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.

### Tiles Template
- URL: https://docs.appian.com/suite/help/24.4/card-choices-tiles.html
- Function: a!cardTemplateTile (no versioned variants stated)
- Definition: "Displays a tile card template with a stacked icon, primary text, and secondary text."
- Parameters: id, primaryText, secondaryText, icon, iconColor, iconAltText, tooltip, showWhen
- Used inside / with: "For use in the Card Choice Field cardTemplate parameter." Related recipe: Cards as Choices Pattern.
- Notes: Saved value/index: not stated. iconColor: any hex color or "ACCENT" (default), "STANDARD", "SECONDARY", "POSITIVE", "NEGATIVE". showWhen: "When set to false, the card is hidden." Default true. Compatible: Portals, Offline Mobile. Incompatible: Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling. Deprecation / version requirements: not stated.
