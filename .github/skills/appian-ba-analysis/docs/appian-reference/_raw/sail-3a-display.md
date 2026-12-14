# Raw notes: SAIL 3a - Display components

### Document Viewer Component
- URL: https://docs.appian.com/suite/help/24.4/Document_Viewer_Component.html
- Function: a!documentViewerField (no versioned variants shown)
- Definition: "Displays a document from document management on an interface."
- Parameters: label, labelPosition, instructions, helpTooltip, document, showWhen, height, altText, disabled, accessibilityText, marginAbove, marginBelow
- Used inside / with: Displays documents stored in Appian. For documents from another system the page points to the Web Content Field; for images, Document Image; for videos, Video Field.
- Notes: Deprecation not stated; version requirements not stated. On Appian Mobile it appears as a document download link, with altText as the link label. altText is "Equivalent alternate text provided to assistive technology"; accessibilityText is for screen readers only. helpTooltip shows max 500 characters; help icon not shown when labelPosition is COLLAPSED. Documents load via the static content URL; "Missing system configuration" shown if that domain is not configured; "Document not available" if the document is invalid, deleted or inaccessible. Some browsers/file types may download instead of render inline. Compatibility: Portals compatible; incompatible with Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Gauge Component
- URL: https://docs.appian.com/suite/help/24.4/Gauge_Component.html
- Function: a!gaugeField (no versioned variants shown); related: a!gaugeIcon(), a!gaugePercentage(), a!gaugeFraction()
- Definition: "Displays a completion percentage in a circular style similar to the Progress Bar."
- Parameters: label, labelPosition, instructions, helpTooltip, percentage, primaryText, secondaryText, color, size, align, accessibilityText, showWhen, tooltip, marginAbove, marginBelow
- Used inside / with: primaryText can be built with a!gaugeIcon(), a!gaugePercentage(), or a!gaugeFraction() (these "resize to fit within the circle"). fv!percentage can be used in the color parameter.
- Notes: Deprecation not stated; version requirements not stated. Negative or null percentage shows 0%; above 100 shows 100%. helpTooltip max 500 characters. Primary/secondary text that does not fit is truncated. COLLAPSED label still read by screen readers; accessibilityText for screen readers only. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Heading Component
- URL: https://docs.appian.com/suite/help/24.4/heading-component.html
- Function: a!headingField() (no versioned variants shown)
- Definition: "Displays a heading with configurations for the color, size, and font weight. Also supports heading accessibility tags, which are used by screen readers and produce no visible change."
- Parameters: text, size, headingTag, color, fontWeight, Link (capitalized as written on the page), showWhen, align, marginAbove, marginBelow
- Used inside / with: "Headings are flexible and can be used inside layouts, forms, columns, and overlays, excluding grids." Link accepts a!authorizationLink, a!documentDownloadLink, a!dynamicLink, a!newsEntryLink, a!processTaskLink, a!recordLink, a!reportLink, a!startProcessLink, a!submitLink, a!userRecordLink, a!safeLink. See also: Section layout.
- Notes: Deprecation not stated; version requirements not stated. If more than one link is provided, only the first is used. headingTag is used by screen readers, no visible change. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields (must be configured using Custom Field functions), Process Reports, Process Events, Process Autoscaling.

### Horizontal Line Component
- URL: https://docs.appian.com/suite/help/24.4/Horizontal_Line_Component.html
- Function: a!horizontalLine (no versioned variants shown)
- Definition: "Displays a horizontal line." "This component is best used when you need to visually distinguish and separate content within a page."
- Parameters: color, weight, marginAbove, marginBelow, showWhen, style
- Used inside / with: not stated (recipe listed: Duration Display pattern)
- Notes: Deprecation, version requirements, accessibility, limits not stated. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Image Component
- URL: https://docs.appian.com/suite/help/24.4/Image_Component.html
- Function: a!imageField; older version a!imageField_17r3
- Definition: "Displays an image from document management or the web."
- Parameters: label, labelPosition, instructions, helpTooltip, images, showWhen, size, isThumbnail, style, align, accessibilityText, marginAbove, marginBelow
- Used inside / with: images takes an array of a!webImage(), a!userImage(), or a!documentImage(). In grids, image fields are center-aligned by default; outside grids, start-aligned.
- Notes: a!imageField_17r3 is the old version; the update added style, a separate thumbnail setting and more sizes (explicit deprecation not stated). Version requirements not stated. helpTooltip max 500 characters; help icon not shown when COLLAPSED; COLLAPSED label still read by screen readers; accessibilityText for screen readers only. Sizes have max dimensions from 40x40 (ICON_PLUS) to 800x1000 (EXTRA_LARGE); FIT uses natural dimensions; 40x40 originals recommended for icons on high-definition screens. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### KPI Component
- URL: https://docs.appian.com/suite/help/24.4/KPI_Component.html
- Function: a!kpiField (no versioned variants shown)
- Definition: "Displays a key performance indicator that can be configured using a record type as the source."
- Parameters: data, primaryMeasure, primaryText, icon, helpTooltip, align, accessibilityText, tooltip, showWhen, secondaryMeasure, trend, trendFormat, trendIcon, trendColor, secondaryText, iconColor, primaryTextColor, primaryMeasureColor, secondaryTextColor, iconStyle, template, refreshAlways, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, refreshAfter, size, primaryTextStyle, loadDataAsync
- Used inside / with: data uses a record type as source; trend icon/color can be customized with a!match() (include a default for no change); primary measure formatted with the measure's formatValue parameter.
- Notes: Deprecation not stated; version requirements not stated. Offline Mobile "Partially compatible" if loaded at the top of the form. Async loading stated as "not compatible with offline mobile or portal interfaces", while the compatibility table lists Portals as Compatible (page does not reconcile). now() in the query of an async-loaded KPI not supported. refreshInterval accepts only 0.5, 1, 2, 3, 4, 5, 10, 30, 60 minutes. helpTooltip max 500 characters. Incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Milestone Component
- URL: https://docs.appian.com/suite/help/24.4/Milestone_Component.html
- Function: a!milestoneField (no versioned variants shown)
- Definition: "Displays the completed, current, and future steps of a process or sequence, such as a user's current step in a wizard"
- Parameters: label, instructions, steps, links, active, labelPosition, helpTooltip, showWhen, orientation, accessibilityText, color, marginAbove, marginBelow
- Used inside / with: links created with a! link functions (a!documentDownloadLink, a!dynamicLink, a!newsEntryLink, a!processTaskLink, a!recordLink, a!reportLink, a!safeLink, a!startProcessLink, a!submitLink, a!userRecordLink, a!authorizationLink). Recipe: "Build a Wizard with Milestone Navigation".
- Notes: Deprecation not stated; version requirements not stated. On mobile, the component scrolls instead of shrinking step width. steps must have at least two items; no more than seven recommended. active can't be 0 or exceed the number of steps. helpTooltip max 500 characters. COLLAPSED label still read by screen readers. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Progress Bar Component
- URL: https://docs.appian.com/suite/help/24.4/Progress_Bar_Component.html
- Function: a!progressBarField (no versioned variants shown)
- Definition: "Displays a completion percentage, such as receiving all the necessary approval tasks," (sentence continues with examples)
- Parameters: label, instructions, percentage, labelPosition, helpTooltip, accessibilityText, color, showWhen, style, showPercentage, marginAbove, marginBelow
- Used inside / with: similar to Gauge but bar style; thin bars recommended for small spaces such as within grids.
- Notes: Deprecation not stated; version requirements not stated. Decimal percentage cast to integer; negative/null renders 0%; above 100 renders 100%. helpTooltip max 500 characters. COLLAPSED label still read by screen readers. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Rich Text Display Component
- URL: https://docs.appian.com/suite/help/24.4/Rich_Text_Component.html
- Function: a!richTextDisplayField (no versioned variants shown)
- Definition: "Displays text in variety of styles, including bold, italics, underline, links, and numbered and bulleted lists."
- Parameters: label, labelPosition, instructions, align, value, helpTooltip, accessibilityText, showWhen, preventWrapping, tooltip, marginAbove, marginBelow
- Used inside / with: value accepts text and a!richTextItem(), a!richTextImage(), a!richTextIcon(), a!richTextBulletedList(), a!richTextNumberedList(); items can be nested to combine formats. For user-entered styled text, use the styled text editor component instead. Avoid preventWrapping in side-by-side layouts with "MINIMIZE" width or when containing nested list items.
- Notes: Deprecation not stated; version requirements not stated. Tooltip appears on long press on mobile. helpTooltip max 500 characters. Advises limiting the number of rich text components (including lists) on one interface for render time. Null/empty value renders no rich text. Rich text with non-web images, non-safe links, functions or variables can only be edited in Configure items mode or as an expression. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Stamp Component
- URL: https://docs.appian.com/suite/help/24.4/Stamp_Component.html
- Function: a!stampField (no versioned variants shown)
- Definition: "Displays an icon and/or text on a colored circular background."
- Parameters: label, labelPosition, instructions, helpTooltip, icon, text, backgroundColor, contentColor, size, align, tooltip, showWhen, accessibilityText, link, marginAbove, marginBelow
- Used inside / with: "Stamps can include a link and are an alternative style in places where you might otherwise use a button or a link." link accepts a!documentDownloadLink, a!dynamicLink, a!newsEntryLink, a!processTaskLink, a!recordLink, a!reportLink, a!safeLink, a!startProcessLink, a!submitLink, a!userRecordLink, a!authorizationLink.
- Notes: Deprecation not stated; version requirements not stated. Tooltip displays on tap (mobile). helpTooltip max 500 characters. COLLAPSED label still read by screen readers. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Tag Component
- URL: https://docs.appian.com/suite/help/24.4/Tag_Component.html
- Function: a!tagField (no versioned variants shown)
- Definition: "Displays a list of short text labels with colored background to highlight important attributes."
- Parameters: label, labelPosition, instructions, helpTooltip, tags, align, accessibilityText, size, showWhen, marginAbove, marginBelow
- Used inside / with: tags configured using a!tagItem(); "You can use the link parameter in the a!tagItem() function to add any link type to a tag." Tags wrap onto multiple lines in narrow containers; an individual tag is never split.
- Notes: Deprecation not stated; version requirements not stated. helpTooltip max 500 characters; help icon not shown when COLLAPSED; COLLAPSED label still read by screen readers. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Tag Item
- URL: https://docs.appian.com/suite/help/24.4/Tag_Item_Component.html
- Function: a!tagItem; old version a!tagItem_24r2
- Definition: "Displays a short text label with colored background for use with a!tagField."
- Parameters: text, backgroundColor, textColor, tooltip, showWhen, link
- Used inside / with: a!tagField. link accepts a!documentDownloadLink, a!dynamicLink, a!newsEntryLink, a!processTaskLink, a!recordLink, a!reportLink, a!safeLink, a!startProcessLink, a!submitLink, a!userRecordLink, a!authorizationLink. "Tag items can contain a record link or user record link."
- Notes: a!tagItem_24r2 listed under Old versions; the newer version added the ability to use any link type in a tag (explicit deprecation not stated). Text displays max 40 characters; longer text truncated with full text on hover. Tag not rendered if no text specified. Accessibility not stated. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Time Display Component
- URL: https://docs.appian.com/suite/help/24.4/Time_Component.html
- Function: a!timeDisplayField (no versioned variants shown)
- Definition: "Displays a single time (hour, minute, second) but cannot take input."
- Parameters: label, instructions, value, labelPosition, helpTooltip, accessibilityText, showWhen (per function signature)
- Used inside / with: not stated. For date-only use the Date component; for date and time use the Date & Time component; for custom time formats use the Text component.
- Notes: Deprecation not stated; version requirements not stated. Time displays in the current user's time zone. helpTooltip max 500 characters; help icon not shown when COLLAPSED; COLLAPSED label still read by screen readers. Compatibility: Portals and Offline Mobile compatible; incompatible with Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Video Component
- URL: https://docs.appian.com/suite/help/24.4/Video_Component.html
- Function: a!videoField (no versioned variants shown)
- Definition: "Creates a Video component."
- Parameters: label, labelPosition, instructions, videos, helpTooltip, accessibilityText, showWhen, marginAbove, marginBelow
- Used inside / with: videos takes an array of a!webVideo(). Cannot display videos stored as Appian documents. See also: Web Video.
- Notes: Deprecation not stated; version requirements not stated. Mobile formats: MP4, 3gp, mov, mpv on iOS; MP4, 3gp, webm, mkv on Android. Videos over HTTP/HTTPS supported; authenticated videos best handled with single sign-on. helpTooltip max 500 characters. COLLAPSED label still read by screen readers. Compatibility: incompatible with Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Web Content Component
- URL: https://docs.appian.com/suite/help/24.4/Web_Content_Component.html
- Function: a!webContentField (no versioned variants shown)
- Definition: "Displays content inline from an external source."
- Parameters: label, labelPosition, instructions, helpTooltip, showWhen, source, showBorder, height, altText, disabled, accessibilityText, marginAbove, marginBelow
- Used inside / with: not stated
- Notes: Deprecation not stated; version requirements not stated. "This component supports displaying external content only. Internal Appian interfaces and Appian URLs are not supported." Not all external content can be embedded; empty if embedding is blocked. Displays as an inline link in Safari. Screen readers announce the embedded page's title; altText used if none. helpTooltip max 500 characters. Compatibility: Portals compatible; incompatible with Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.

### Web Video
- URL: https://docs.appian.com/suite/help/24.4/Web_Video_Component.html
- Function: a!webVideo (no versioned variants shown)
- Definition: "Displays a video from the web for use in a video field."
- Parameters: source, tooltip, showWhen
- Used inside / with: Video component (a!videoField) videos parameter.
- Notes: Source must be a direct link to the video file, not a webpage containing a video; Appian documents cannot be the source. Deprecation, version requirements, accessibility not stated. Compatibility: incompatible with Portals, Offline Mobile, Sync-Time and Real-Time Custom Record Fields, Process Reports, Process Events, Process Autoscaling.
