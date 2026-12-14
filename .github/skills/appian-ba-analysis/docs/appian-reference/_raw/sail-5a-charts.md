# Raw notes: SAIL 5a - Charts

### Area Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Area_Chart_Component.html
- Function: a!areaChartField (no versioned variants stated)
- Definition: "Displays a series of numerical data as points connected by lines with the area between the line and axis shaded."
- Parameters: label, instructions, categories, series, xAxisTitle, yAxisTitle, yAxisMin, yAxisMax, stacking, referenceLines, showLegend, showDataLabels, showTooltips, allowDecimalAxisLabels, labelPosition, helpTooltip, showWhen, connectNulls, accessibilityText, colorScheme, height, xAxisStyle, yAxisStyle, data, config, refreshAlways, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, refreshAfter, allowImageDownload, loadDataAsync (display names as listed: Label, Instructions, Categories, Series, X-Axis Title, Y-Axis Title, Min Y-Axis, Max Y-Axis, Stacking, Reference Lines, Show legend, Show data labels, Show tooltips, Allow decimal axis labels, Label Position, Help Tooltip, Visibility, Connect Null Data Points, Accessibility Text, Color scheme, Height, X-Axis Style, Y-Axis Style, Data, Chart Configuration, Refresh Always, Refresh After an Interval of Time, Refresh on Reference Variable Change, Refresh on Variable Change, Refresh After, Allow Image Download, Load Chart Data in Background; keywords for Connect Null Data Points not confirmed from page)
- Used inside / with: series via a!chartSeries(); reference lines via a!chartReferenceLine(); custom colors via a!colorSchemeCustom; data accepts a!recordData or a record type reference; config uses a!areaChartConfig(); a!refreshVariable() for refresh in charts not built on a record type.
- Notes: Deprecation not stated. Two configuration approaches: record type as data source (recommended for database-backed record types or data sync enabled) or manual categories + series (for web-service-backed record types without data sync). Records-powered components display up to 5,000 rows (showing all may hurt performance). Help tooltip up to 500 characters. refreshInterval valid values 0.5 to 60 minutes (listed values). loadDataAsync not compatible with offline mobile or portal interfaces.

### Bar Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Bar_Chart_Component.html
- Function: a!barChartField; old version a!barChartField_21r4
- Definition: "Displays numerical data as horizontal bars." Use a bar chart "to display several values at the same point in time."
- Parameters: Label, Instructions, Categories, Series, X-Axis Title, Y-Axis Title, Min Y-Axis, Max Y-Axis, Stacking, Reference Lines, Show legend, Show data labels, Show tooltips, Allow decimal axis labels, Label Position, Help Tooltip, Accessibility Text, Visibility, Color scheme, Height, X-Axis Style, Y-Axis Style, Data, Chart Configuration, Refresh Always, Refresh After, Refresh After an Interval of Time, Refresh on Reference Variable Change, Refresh on Variable Change, Allow Image Download, Load Chart Data in Background
- Used inside / with: a!chartSeries(), a!chartReferenceLine(), a!barChartConfig(), a!colorSchemeCustom, a!refreshVariable(). If data contains a!recordData or a record type reference, categories and series are ignored.
- Notes: Deprecation not stated; a!barChartField_21r4 is listed as an old version (current version fixed stacked bar value ordering to match legend). Record type data source recommended for database-backed or data-sync-enabled record types; web-service record types without data sync should use categories and series. Records-powered components display up to 5,000 rows. AUTO height uses medium for 20 or fewer categories and expands for more. Help tooltip up to 500 characters. With Percent to Total stacking, y-axis min/max refer to percentages. refreshInterval valid values 0.5, 1, 2, 3, 4, 5, 10, 30, 60 minutes. loadDataAsync not compatible with offline mobile or portal interfaces.

### Column Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Column_Chart_Component.html
- Function: a!columnChartField (no versioned variants stated)
- Definition: "Displays numerical data as vertical bars."
- Parameters: label, instructions, categories, series, xAxisTitle, yAxisTitle, yAxisMin, yAxisMax, stacking, referenceLines, showLegend, showDataLabels, showTooltips, allowDecimalAxisLabels, labelPosition, helpTooltip, accessibilityText, showWhen, colorScheme, height, xAxisStyle, yAxisStyle, data, config, refreshAlways, refreshAfter, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, allowImageDownload, loadDataAsync
- Used inside / with: a!chartSeries() (series), a!columnChartConfig() (config), a!chartReferenceLine() (referenceLines), a!colorSchemeCustom (custom colors), a!refreshVariable() for non-record sources. If data is a!recordData or a record type reference, categories and series are ignored.
- Notes: Deprecation not stated. Record type data source recommended for database-backed or data-sync-enabled record types; web-service sources without data sync should use categories and series. Records-powered components display up to 5,000 rows. More than 10 data points per series can cause performance issues on the Appian Android app. Many categories show scroll bars (except MICRO charts on web). loadDataAsync not compatible with offline mobile or portal interfaces.

### Line Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Line_Chart_Component.html
- Function: a!lineChartField; old version a!lineChartField_19r1
- Definition: "Displays a series of numerical data as points connected by lines."
- Parameters: Label, Instructions, Categories, Series, X-Axis Title, Y-Axis Title, Min Y-Axis, Max Y-Axis, Reference Lines, Show legend, Show data labels, Show tooltips, Allow decimal axis labels, Label Position, Help Tooltip, Visibility, Connect Null Data Points, Accessibility Text, Color scheme, Height, X-Axis Style, Y-Axis Style, Data, Chart Configuration, Refresh Always, Refresh After, Refresh After an Interval of Time, Refresh on Reference Variable Change, Refresh on Variable Change, Allow Image Download, Load Chart Data in Background
- Used inside / with: a!chartSeries(), a!chartReferenceLine(), a!refreshVariable() for non-record charts. If data contains a!recordData or a record type reference, categories and series are ignored.
- Notes: Deprecation not stated; older version a!lineChartField_19r1 exists (current version added support for thousands of data points without scrolling and time-zone-aware date labels). Record type data source recommended for database-backed or data-sync-enabled record types; web-service record types without data sync should use categories and series. Records-powered components display up to 5,000 rows. Help tooltip up to 500 characters. Height values MICRO, SHORT, MEDIUM (default), TALL. loadDataAsync not compatible with offline mobile or portal interfaces.

### Pie Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Pie_Chart_Component.html
- Function: a!pieChartField (no versioned variants stated)
- Definition: "Displays numerical data as slices of a single circle."
- Parameters: label, instructions, series, showDataLabels, showTooltips, showAsPercentage, labelPosition, helpTooltip, accessibilityText, showWhen, colorScheme, style, seriesLabelStyle, height, data, config, refreshAlways, refreshAfter, refreshInterval, refreshOnReferencedVarChange, refreshOnVarChange, allowImageDownload, loadDataAsync
- Used inside / with: a!chartSeries() (series), a!pieChartConfig() (config), a!measure(), a!colorSchemeCustom(), a!refreshVariable() for non-record charts. If data is a!recordData or a record type reference, series is ignored.
- Notes: Deprecation not stated. Record type recommended when database-backed or data sync enabled; web-service record type without data sync should be built manually. Records-powered components display up to 5,000 rows. Negative values should only be used with bar, column, and line charts. Percentages round to one decimal place; slices under 0.1% not drawn. refreshInterval accepts listed values 0.5 to 60 minutes. loadDataAsync not compatible with offline mobile or portal interfaces.

### Scatter Chart Component
- URL: https://docs.appian.com/suite/help/24.4/Scatter_Chart_Component.html
- Function: a!scatterChartField (no versioned variants stated)
- Definition: "Displays the relationship between two numerical data points." "Use a scatter chart to compare multiple values, visualize trends over time, and spot outliers."
- Parameters: Data, Label, Instructions, X-Axis Title, Y-Axis Title, Min X-Axis, Max X-Axis, Min Y-Axis, Max Y-Axis, Reference Lines, Show data labels, Show legend, Show tooltips, Allow decimal axis labels, Label Position, Help Tooltip, Accessibility Text, Visibility, Color scheme, Height, X-Axis Style, Y-Axis Style, Refresh Always, Refresh After an Interval of Time, Refresh on Reference Variable Change, Refresh on Variable Change, Refresh After, Primary Grouping, Secondary Grouping, X-Axis Measure, Y-Axis Measure, Sort, Data Limit, Link, Allow Image Download, Load Chart Data in Background
- Used inside / with: a!grouping(), a!measure(), a!chartReferenceLine(), a!sortInfo(), a!dynamicLink(), a!colorSchemeCustom(); data via a!recordData or record type reference.
- Notes: Deprecation not stated. Data source is record type only (synced, or unsynced database-backed); non-record sources not stated. Primary grouping required. Groupings cannot use related record fields from a one-to-many relationship. Data limit default 5000, valid 1-5000 ("limited to 5000 data points"). Height values SHORT, MEDIUM (default), TALL. refreshInterval values 0.5, 1, 2, 3, 4, 5, 10, 30, 60. loadDataAsync not compatible with offline mobile or portal interfaces.

### Area Chart Configuration
- URL: https://docs.appian.com/suite/help/24.4/Area_Chart_Config_Component.html
- Function: a!areaChartConfig (no versioned variants stated)
- Definition: "Contains configuration for how to display data in an area chart."
- Parameters: primaryGrouping, secondaryGrouping, measures, sort, dataLimit, link, showIntervalsWithNoData
- Used inside / with: always used within an area chart component; "This configuration is used when a record type is defined as the data source for an area chart." Uses a!grouping(), a!measure(), a!sortInfo(), a!dynamicLink(), fv!selection.
- Notes: Deprecation not stated. Record type data source only (query not stated). dataLimit default 100, valid 1-5000. Primary grouping required to display data. showIntervalsWithNoData default false; only for Date, Time, or Date and Time primary groupings with interval other than "AUTO"; requires sort on primary grouping when true.

### Bar Chart Configuration
- URL: https://docs.appian.com/suite/help/24.4/Bar_Chart_Config_Component.html
- Function: a!barChartConfig (no versioned variants stated)
- Definition: "Contains configuration for how to display data in a bar chart."
- Parameters: primaryGrouping, secondaryGrouping, measures, sort, dataLimit, link, showIntervalsWithNoData
- Used inside / with: "a!barChartConfig() is always used within a bar chart component." Used when a record type is the data source for a bar chart. link works with a!dynamicLink() and fv!selection.
- Notes: Deprecation not stated. Record type data source only (query not stated). dataLimit default 100, valid 1-5000. showIntervalsWithNoData default false; requires Date, Time, or Date and Time primary grouping with interval other than "AUTO".

### Chart Custom Color Scheme Component
- URL: https://docs.appian.com/suite/help/24.4/Chart_Custom_Color_Scheme_Component.html
- Function: a!colorSchemeCustom (no versioned variants stated)
- Definition: "A custom list of colors to apply to any chart."
- Parameters: colors
- Used inside / with: a chart's colorScheme parameter (example uses a!pieChartField).
- Notes: Deprecation not stated. Maximum 12 colors; must be valid hex colors. If more series than colors, colors repeat from start. Individual series colors override scheme colors. Data sources not stated.

### Chart Reference Line Component
- URL: https://docs.appian.com/suite/help/24.4/Chart_Reference_Line_Component.html
- Function: a!chartReferenceLine (no versioned variants stated)
- Definition: "Contains the reference line value for each threshold that is defined on a column, bar, line, or area chart."
- Parameters: label, value, showWhen, color, style
- Used inside / with: referenceLines parameter of column, bar, line, or area charts (example uses a!lineChartField).
- Notes: Deprecation not stated. Reference lines do not display if chart yAxisStyle is "NONE". showWhen default true; style default "DASH". Limits and data sources not stated.

### Chart Series Component
- URL: https://docs.appian.com/suite/help/24.4/Chart_Series_Component.html
- Function: a!chartSeries (no versioned variants stated)
- Definition: "Defines a series of data for a bar, column, line, area, or pie chart. This component is always used within a chart component."
- Parameters: label, data, links, color, showWhen
- Used inside / with: always used within a chart component (bar, column, line, area, pie); links take link functions such as a!dynamicLink() and a!submitLink().
- Notes: Deprecation not stated. data is Decimal Array. Individual series color overrides scheme colors. When showWhen is false the series is hidden and not evaluated. Limits and data sources not stated.

### Column Chart Configuration
- URL: https://docs.appian.com/suite/help/24.4/Column_Chart_Config_Component.html
- Function: a!columnChartConfig (no versioned variants stated)
- Definition: "Contains configuration for how to display data in a column chart."
- Parameters: primaryGrouping, secondaryGrouping, measures, sort, dataLimit, link, showIntervalsWithNoData
- Used inside / with: always used within a column chart component; used when a record type is the data source. Uses a!grouping(), a!measure(), a!sortInfo(), a!dynamicLink(), fv!selection (requires aliases on each grouping and measure).
- Notes: Deprecation not stated. Record type data source only (query not addressed). Primary grouping required; if no measure, chart shows count of records. dataLimit default 100, valid 1-5000; empty date intervals count toward limit when showIntervalsWithNoData used. showIntervalsWithNoData default false; requires Date/Time/Date and Time primary grouping with interval other than "AUTO"; sort must be on primary grouping when true. Sort can use aliases or non-chart fields of type Integer, Decimal, Date, Date and Time, Time, or Boolean.

### Grouping Component
- URL: https://docs.appian.com/suite/help/24.4/Grouping_Component.html
- Function: a!grouping (no versioned variants stated)
- Definition: "Determines the fields to group by in a query or chart that uses a record type as the source."
- Parameters: field, interval, alias, formatValue
- Used inside / with: primary/secondary grouping in bar, column, line, or pie charts (record type data source); in queries with a!queryRecordType() via a!aggregationFields().
- Notes: Deprecation not stated. Record type sources only. In queries, alias is required and must be used as the sort field in the parent config. For charts other than pie and scatter, primary and secondary groupings allowed only when one measure is provided. interval applies only to Date, Date and Time, or Time fields; non-AUTO intervals can shift values by user time zone offset. formatValue applies only when used in a chart. No numeric limits stated.

### Line Chart Configuration
- URL: https://docs.appian.com/suite/help/24.4/Line_Chart_Config_Component.html
- Function: a!lineChartConfig (no versioned variants stated)
- Definition: "Contains configuration for how to display data in a line chart."
- Parameters: primaryGrouping, secondaryGrouping, measures, sort, dataLimit, link, showIntervalsWithNoData
- Used inside / with: always used within a line chart component; when a record type is the data source. Uses a!grouping(), a!measure(), a!sortInfo(), a!dynamicLink(), fv!selection.
- Notes: Deprecation not stated. Record type data source only (query not stated). dataLimit default 100, valid 1-5000. showIntervalsWithNoData default false; only for date/time/date-and-time primary grouping with interval other than "AUTO".

### Measure Component
- URL: https://docs.appian.com/suite/help/24.4/Measure_Component.html
- Function: a!measure (no versioned variants stated)
- Definition: "Determines the numerical values to display on a query, chart, or KPI."
- Parameters: field, function, alias, label, filters, formatValue
- Used inside / with: charts (bar, column, line, pie) with record type data source; KPIs (primaryMeasure, secondaryMeasure); a!queryRecordType() queries.
- Notes: Deprecation not stated. Record type data sources; filters available only on record types with data sync enabled; a!customFieldMatch() field cannot be used as a filter. field and function required. Functions: COUNT, SUM, MIN, MAX, AVG, DISTINCT_COUNT; SUM/MIN/MAX/AVG only for integer or decimal fields; DISTINCT_COUNT only for entity-backed or synced record types. Multiple measures allowed on bar, column, line charts when no secondary grouping. No measure = count of primary key. Alias required in queries, optional in charts. label ignored in a!queryRecordType() and KPIs, not applicable to pie charts or with secondary grouping. formatValue only for records-powered charts, display only.

### Pie Chart Configuration
- URL: https://docs.appian.com/suite/help/24.4/Pie_Chart_Config_Component.html
- Function: a!pieChartConfig (no versioned variants stated)
- Definition: "Contains configuration for how to display data in a pie chart."
- Parameters: primaryGrouping, measures, sort, dataLimit, link
- Used inside / with: always used within a pie chart component; when a record type is the data source set in data of a!pieChartField(). link uses fv!selection (aliases required on each grouping and measure).
- Notes: Deprecation not stated. Record type data source only (query not stated). Primary grouping required. dataLimit default 100, valid 1-5000 (sets number of slices). No measure = count of records ("Count of" + primary key field name). Sort can use aliases or non-chart fields of type Integer, Decimal, Date, Date and Time, Time, or Boolean.
