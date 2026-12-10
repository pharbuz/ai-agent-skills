# DQL command catalog

Use this file to find which command solves a task and where its full reference lives. Every documented DQL command is listed with its syntax line. Open the linked category file before writing non-trivial parameters.

Notation: `[...]` optional, `…` repeatable, `{...}` parameter group (list of values or expressions).

## Contents

- [Data source commands](#data-source-commands) — start a query: `fetch`, `data`, `load`, `describe`, `fieldsSnapshot`
- [Metric commands](#metric-commands) — start a metric query: `timeseries`, `metrics`
- [Filtering commands](#filtering-commands) — `filter`, `filterOut`, `search`, `dedup`
- [Selection and modification commands](#selection-and-modification-commands) — `fields`, `fieldsAdd`, `fieldsKeep`, `fieldsMove`, `fieldsRemove`, `fieldsRename`
- [Extraction and parsing commands](#extraction-and-parsing-commands) — `parse`, `jsonExtract`
- [Ordering commands](#ordering-commands) — `sort`, `limit`
- [Structuring commands](#structuring-commands) — `expand`, `fieldsFlatten`
- [Aggregation commands](#aggregation-commands) — `summarize`, `makeTimeseries`, `fieldsSummary`
- [Correlation and join commands](#correlation-and-join-commands) — `join`, `lookup`, `joinNested`, `append`
- [Smartscape commands](#smartscape-commands) — `smartscapeNodes`, `smartscapeEdges`, `traverse`
- [External data commands](#external-data-commands) — `previewExternalList`, `previewExternalParse`

## Starting vs. pipeline commands

A query must begin with a starting command; every later stage is a pipeline command after `|`.

| Starting commands | Pipeline-only commands |
|---|---|
| `fetch`, `data`, `load`, `describe`, `fieldsSnapshot`, `timeseries`, `metrics`, `smartscapeNodes`, `smartscapeEdges`, `previewExternalList` | All others. `append`, `join`, `joinNested`, `lookup`, and the `in` subquery operator embed a full sub-query in `[...]`, which itself begins with a starting command. |

`traverse` follows `smartscapeNodes` (or another node source); `previewExternalParse` follows `previewExternalList`. Check the category file for exact placement rules.

## Data source commands

File: [`commands/data-source-commands.md`](commands/data-source-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`data`](commands/data-source-commands.md#data) | `data [ records ] [, json: json_string ]` | The `data` command generates sample data during query runtime. |
| [`describe`](commands/data-source-commands.md#describe) | `describe dataObject` | Describes the on-read schema extraction definition for a given data object. |
| [`fetch`](commands/data-source-commands.md#fetch) | `fetch dataObject [, bucket: bucket, …] [, from] [, to] [, timeframe] [, samplingRatio] [, scanLimitGBytes]` | Loads data from the specified data object. |
| [`fieldsSnapshot`](commands/data-source-commands.md#fieldssnapshot) | `fieldsSnapshot dataObject [, bucket: {bucket, ...}] [, by: {field, ...}]` | The `fieldsSnapshot` command returns a snapshot of the fields present in records of the specified data object. |
| [`load`](commands/data-source-commands.md#load) | `load tabularFile [, offset]` | Loads data from the specified resource. |


## Metric commands

File: [`commands/metric-commands.md`](commands/metric-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`timeseries`](commands/metric-commands.md#timeseries) | `timeseries [column =] aggregation(metricKey [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:]) [, [column =] aggregation(metricKey, ...), ...] [, by:] [, filter:] [, union:] [, nonempty:] [, interval: \| bins:] [, from:] [, to:] [,timeframe:] [,shift:] [,bucket: bucket, …]` | The `timeseries` command is a starting command of DQL. |
| [`metrics`](commands/metric-commands.md#metrics) | `metrics [, bucket: bucket, …] [, from] [, to] [, timeframe]` | The `metrics` command retrieves metric series, which can be used for exploring metric keys, dimension keys, and values. |
| [Metrics metadata](commands/metric-commands.md#retrieving-metrics-metadata) | `load "/dt/platform/metrics.metadata"` | Lookup file listing available metric keys, kind, unit, dimensions, and last activity. |


## Filtering commands

File: [`commands/filtering-commands.md`](commands/filtering-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`dedup`](commands/filtering-commands.md#dedup) | `dedup expr, [expr...], [sort:expr [asc\|desc], [....expr [asc\|desc]]]` | Removes duplicates from a list of records. |
| [`filter`](commands/filtering-commands.md#filter) | `filter condition [, input]` | Reduces the number of records in a list by keeping only those records that match the specified condition. |
| [`filterOut`](commands/filtering-commands.md#filterout) | `filterOut condition [, input]` | Removes records that match a specific condition. |
| [`search`](commands/filtering-commands.md#search) | `search condition` | Searches for records that match the specified search condition. |


## Selection and modification commands

File: [`commands/selection-and-modification-commands.md`](commands/selection-and-modification-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`fields`](commands/selection-and-modification-commands.md#fields) | `fields fieldName [= Expression] [, ...]` | Keeps only the specified fields. |
| [`fieldsAdd`](commands/selection-and-modification-commands.md#fieldsadd) | `fieldsAdd fieldName [= Expression] [, ...]` | Evaluates an expression and appends or replaces a field. |
| [`fieldsKeep`](commands/selection-and-modification-commands.md#fieldskeep) | `fieldsKeep fieldNameOrPattern [,...]` | Keeps the selected fields. |
| [`fieldsMove`](commands/selection-and-modification-commands.md#fieldsmove) | `fieldsMove fieldName [, include: {pattern [, ...]}] [, exclude: {pattern [, ...]}]` | Moves root-level fields into a nested record field. |
| [`fieldsRemove`](commands/selection-and-modification-commands.md#fieldsremove) | `fieldsRemove fieldNameOrPattern [,...]` | Removes fields from the result. |
| [`fieldsRename`](commands/selection-and-modification-commands.md#fieldsrename) | `fieldsRename fieldName = originalName, [,...]` | Renames a field. |


## Extraction and parsing commands

File: [`commands/extraction-and-parsing-commands.md`](commands/extraction-and-parsing-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`jsonExtract`](commands/extraction-and-parsing-commands.md#jsonextract) | `jsonExtract input [, conflicts]` | Parses a JSON string and extracts the root-level keys of the JSON object to root-level record fields. |
| [`parse`](commands/extraction-and-parsing-commands.md#parse) | `parse expression, pattern [, preserveFieldsOnFailure] [, parsingPrerequisite]` | Parses a record field and puts the result(s) into one or more fields as specified in the pattern. |


## Ordering commands

File: [`commands/ordering-commands.md`](commands/ordering-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`limit`](commands/ordering-commands.md#limit) | `limit numberOfQueryRecords` | Limits the number of returned records. |
| [`sort`](commands/ordering-commands.md#sort) | `sort fieldname [asc \| desc][, ...]` | Sorts the records. |


## Structuring commands

File: [`commands/structuring-commands.md`](commands/structuring-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`expand`](commands/structuring-commands.md#expand) | `expand [alias =] expression [, limit]` | Expands an array into separate records. |
| [`fieldsFlatten`](commands/structuring-commands.md#fieldsflatten) | `fieldsFlatten expression [, prefix] [, fields: { [field, …] }] [, depth]` | The `fieldsFlatten` command can be used to extract/flatten fields from a nested record. |

## Aggregation commands

File: [`commands/aggregation-commands.md`](commands/aggregation-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`fieldsSummary`](commands/aggregation-commands.md#fieldssummary) | `fieldsSummary field, … [, topValues] [, extrapolateSamples]` | The `fieldsSummary` command calculates the cardinality of field values that the specified fields have. |
| [`makeTimeseries`](commands/aggregation-commands.md#maketimeseries) | `makeTimeseries [by: { [expression, …] }] [, interval] [, bins] [, from] [, to] [, timeframe] [, time ,] [, spread ,] [, nonempty ,] [, scalar:] aggregation, …` | Creates timeseries from the data in the stream. |
| [`summarize`](commands/aggregation-commands.md#summarize) | `summarize [field =] aggregation, ... [, by: {[field =] expression, ...}]` | Groups together records that have the same values for a given field and aggregates them. |


## Correlation and join commands

File: [`commands/correlation-and-join-commands.md`](commands/correlation-and-join-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`append`](commands/correlation-and-join-commands.md#append) | `append executionBlock` | Appends a given list of records by the records returned by a sub-query. |
| [`join`](commands/correlation-and-join-commands.md#join) | `join joinTable [, kind] , on: condition, … [, prefix] [, fields: { [field, …] }] [, executionOrder]` | The join command merges the records of two tables and forms a new table by matching records from each table. |
| [`joinNested`](commands/correlation-and-join-commands.md#joinnested) | `joinNested alias = joinTable [, on: condition, …] [, fields: { [field, …] }]  [, executionOrder:]` | Adds matching results from the sub-query as an array of nested records. |
| [`lookup`](commands/correlation-and-join-commands.md#lookup) | `lookup lookupTable [, sourceField] [, lookupField] [, prefix] [, fields: { [field, …] }] [, executionOrder]` | Adds (joins) fields from a subquery (the lookup table) to the source table by finding a match between a field in the source table (`sourceFi |


## Smartscape commands

File: [`commands/smartscape-commands.md`](commands/smartscape-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`smartscapeNodes`](commands/smartscape-commands.md#smartscapenodes) | `smartscapeNodes type [, from] [, to] [, timeframe], ...` | Loads Smartscape nodes using a type pattern (use `*` for all types). |
| [`smartscapeEdges`](commands/smartscape-commands.md#smartscapeedges) | `smartscapeEdges type [, from] [, to] [, timeframe ,] ...` | Loads Smartscape edges using an edge type pattern (use `*` for all types). |
| [`traverse`](commands/smartscape-commands.md#traverse) | `traverse edgeType, …, targetType, … [, direction] [, fieldsKeep: field, …] [, nodeId]` | Traverses source nodes to target nodes in the specified direction, following edge types defined by edgeTypes. |


## External data commands

File: [`commands/external-data-commands.md`](commands/external-data-commands.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`previewExternalList`](commands/external-data-commands.md#previewexternallist) | `previewExternalList uri [, mode:] [, includeObjects:] [, includeDirectories:] [, timezone:] [, locale:] [, ignoreErrors:] [, scanLimitGBytes:]` | Lists external resources (objects, blobs, or files) in an external datastore that match the given pattern. |
| [`previewExternalParse`](commands/external-data-commands.md#previewexternalparse) | `previewExternalParse pattern [, skipRecords:] [, autoExtract:] [, scanLimitGBytes:]` | Loads the external data from the objects identified by previewExternalList and converts it into a stream of structur |

