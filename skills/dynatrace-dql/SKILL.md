---
name: dynatrace-dql
description: >-
  Write, explain, review, debug, and optimize Dynatrace Query Language (DQL)
  queries on Grail. USE FOR: DQL or "Grail query" questions; fetch logs, spans,
  events, bizevents, security events, user sessions, or Smartscape data;
  timeseries and metrics queries; filter, summarize, makeTimeseries, join,
  lookup, parse, expand, dedup, sort and limit pipelines; DQL functions,
  operators, data types, null handling, type conversion, time alignment,
  arrays and records; query errors, empty or truncated results, slow or
  expensive queries (samplingRatio, scanLimitGBytes, bucket filters); DQL in
  Notebooks, Dashboards, Workflows or the Grail query API; translating SQL,
  Splunk SPL, or Kusto KQL to DQL. DO NOT USE FOR: writing complex Dynatrace
  Pattern Language matchers in depth (use dynatrace-dpl), tagging and segment
  design (use dt-tags-segments), or dashboard and notebook JSON structure.
---

# Dynatrace Query Language (DQL)

DQL is a read-only, pipeline-based query language for data stored in Grail. A query is one starting command followed by pipeline commands separated by `|`; each command receives a table (records x fields) and emits a new table. This skill is self-contained: every documented command, function, operator, and data type is described in `references/`.

## Workflow

### Write a query

1. **Pick the starting command** from the data the user asks about:
   | Data | Start with |
   |---|---|
   | Logs, spans, events, bizevents, security events, user sessions/events, other Grail data objects | `fetch <dataObject>` |
   | Metrics (aggregated time series) | `timeseries` — never `fetch metrics` |
   | Metric keys, dimensions, metadata | `metrics`, or `load "/dt/platform/metrics.metadata"` |
   | Topology (Smartscape) | `smartscapeNodes` / `smartscapeEdges`, then `traverse` |
   | Inline test data | `data record(...)` or `data json: "..."` |
   | Uploaded lookup tables | `load "/lookups/..."` |
   | Unknown fields | `describe <dataObject>` or `fieldsSnapshot <dataObject>` |
2. **Scope early** in the starting command: `from:`/`to:`/`timeframe:`, `bucket:`, and when acceptable `samplingRatio:`. Omit the timeframe when the UI or API supplies it.
3. **Filter immediately** after the starting command, on the most selective fields, with exact comparisons where possible.
4. **Extract** only what is needed (`parse`, `jsonExtract`, `fieldsAdd`), after filtering.
5. **Aggregate** with `summarize` (table) or `makeTimeseries` (chart over time).
6. **Shape the output** last: `fields`/`fieldsRename`, then `sort`, then `limit`.
7. **Look up exact syntax** in the reference file before using any parameter you have not verified (see [Reference map](#reference-map)). Never guess a function name from SQL/SPL/KQL; check [references/functions.md](references/functions.md).
8. Run the [validation checklist](#validation-checklist).

### Explain or review a query

Walk the pipeline stage by stage and state the table shape after each stage (which fields exist, how many records roughly, which types). Flag every item from [Common mistakes](#common-mistakes) and every unverified function or parameter.

### Debug a failing or wrong query

1. Read the error text; map it with [references/troubleshooting.md](references/troubleshooting.md).
2. Reduce the query to the starting command plus one stage at a time until the failure appears.
3. Confirm fields and types: `describe`, `fieldsSnapshot`, `| fieldsAdd t = type(field)`, `| limit 5`.
4. For empty results check, in order: timeframe, bucket and permissions, field name spelling and casing, case-sensitive string comparison, `null` handling in the filter, type mismatch (`"200"` vs `200`).

### Optimize a query

Apply [references/dql-best-practices.md](references/dql-best-practices.md) in this order: shorter timeframe, `bucket:` filter, filter directly after `fetch`, exact or prefix matching instead of substring/case-insensitive scans, `samplingRatio` for statistical answers, `scanLimitGBytes` cap, aggregate before `join`/`lookup` and keep the right side small, `sort` and `limit` at the end.

## Essential language rules

- **Syntax shape:** `command positional, named: value, group: {a, b}`. Optional parameters are named (`from: -2h`). Lists of values or expressions use parameter groups in braces: `by: {host.name, loglevel}`.
- **Sorting:** `sort field desc, other asc` (ascending by default). There is no `direction:` parameter.
- **Default result cap:** when no `limit` is given, 1,000 records are returned (a default `limit` is appended).
- **Default timeframe:** 2 hours unless the app or API request sets one. `from:`/`to:`/`timeframe:` in the query override the UI selection.
- **Durations and time:** literals like `5m`, `2h`, `7d`; relative `from: -24h`; alignment with `@` (`from: -1d@d`, `now()@h`).
- **Field names:** unquoted when they match `[a-zA-Z_][a-zA-Z0-9_.]*`; otherwise wrap in backticks: `` `my field` ``, `` `1st` ``. Escape backticks and backslashes inside backticks. Access nested data with `record[key]`, `record[`key.with.dots`]`, and `array[0]`.
- **Strings:** double quotes. `==` compares the exact value. String matching functions (`contains`, `startsWith`, `endsWith`, …) are case-sensitive by default; pass `caseSensitive: false` where offered. Exception: `matchesPhrase` and `matchesValue` default to `caseSensitive: false`.
- **Strong typing:** `"500" != 500`. Use `toLong()`, `toDouble()`, `toString()`, `toTimestamp()`, etc. to convert; `as*()` functions only re-type values that already have that type and return `null` otherwise.
- **Three-valued logic:** comparisons with `null` yield `null`. `filter` keeps only records where the condition is `true`; `filterOut` removes only records where it is `true` (so `filterOut x` keeps `null`, `filter not x` drops it). Use `isNull()`, `isNotNull()`, `isTrueOrNull()`, `isFalseOrNull()`, `coalesce()` explicitly.
- **Field overrides:** `fieldsAdd`, `parse`, `fieldsRename`, and `join` outputs replace existing fields with the same name.
- **Aggregation output:** after `summarize`, only the aggregation fields and `by:` fields remain. A missing `by:` field forms a `null` group.
- **Metrics:** `timeseries` returns one record per series with array-valued fields (`timeframe`, `interval`, plus one array per aggregation). Post-process with array functions or `fieldsAdd x = arrayAvg(...)`, not `summarize` on raw points.
- **Sampling:** `samplingRatio` returns about 1/ratio of raw records; multiply counts by `dt.system.sampling_ratio` (a hidden field) to extrapolate.

## Choosing between similar features

| Need | Use | Not |
|---|---|---|
| Table of totals per group | `summarize ..., by: {...}` | `makeTimeseries` |
| Chart of events/logs/spans over time | `makeTimeseries ..., interval: 5m` | `summarize by: bin(timestamp, 5m)` (valid, but no gap filling or chart shape) |
| Metric data | `timeseries avg(metric.key), by: {...}` | `fetch` + `makeTimeseries` |
| Enrich with one matching row | `lookup [subquery], sourceField:, lookupField:` | `join` |
| Combine all matches / outer join | `join [subquery], on: {...}, kind:` | `lookup` |
| Matches as a nested array | `joinNested` | `join` + `summarize collectArray` |
| Stack two result sets | `append [subquery]` | `join` |
| Keep records whose value is in another query | `filter x in [subquery]` | `join` used only to filter |
| Full-text style search across fields | `search "term"` or `~` operator | `contains(content, ...)` on many fields |
| Exact / prefix string match | `==`, `startsWith()`, `~ "prefix*"` | `contains()`, `matchesPattern()` |
| Structured extraction from text | `parse field, "DPL pattern"` | chains of `substring`/`indexOf` |
| JSON string to fields | `parse content, "JSON:j"` or `jsonExtract` | regex-like string slicing |
| Distinct count | `countDistinctExact` (exact, fails above 1M distinct values) or `countDistinctApprox`/`countDistinct` | `collectDistinct` + `arraySize` |

## Reference map

Read only the file(s) the task needs.

| Task involves | Read |
|---|---|
| Query structure, syntax, field naming, parameters, Grail data objects, field discovery, permissions | [references/dql-reference.md](references/dql-reference.md) |
| Which command exists / its syntax line | [references/commands.md](references/commands.md) |
| Which function exists / its signature | [references/functions.md](references/functions.md) |
| `fetch`, `data`, `load`, `describe`, `fieldsSnapshot` | [references/commands/data-source-commands.md](references/commands/data-source-commands.md) |
| `timeseries`, `metrics`, metric metadata | [references/commands/metric-commands.md](references/commands/metric-commands.md) |
| `filter`, `filterOut`, `search`, `dedup` | [references/commands/filtering-commands.md](references/commands/filtering-commands.md) |
| `fields*` commands | [references/commands/selection-and-modification-commands.md](references/commands/selection-and-modification-commands.md) |
| `parse`, `jsonExtract` | [references/commands/extraction-and-parsing-commands.md](references/commands/extraction-and-parsing-commands.md) |
| `sort`, `limit` | [references/commands/ordering-commands.md](references/commands/ordering-commands.md) |
| `expand`, `fieldsFlatten` | [references/commands/structuring-commands.md](references/commands/structuring-commands.md) |
| `summarize`, `makeTimeseries`, `fieldsSummary` | [references/commands/aggregation-commands.md](references/commands/aggregation-commands.md) |
| `join`, `lookup`, `joinNested`, `append` | [references/commands/correlation-and-join-commands.md](references/commands/correlation-and-join-commands.md) |
| Smartscape topology | [references/commands/smartscape-commands.md](references/commands/smartscape-commands.md) |
| External datastores (`previewExternalList`, `previewExternalParse`) | [references/commands/external-data-commands.md](references/commands/external-data-commands.md) |
| A function's parameters, return type, null behavior | `references/functions/<category>-functions.md` (linked from [references/functions.md](references/functions.md)) |
| Operators, precedence, null logic, `in`, `@`, `~`, iterative expressions | [references/operators.md](references/operators.md) |
| Literals, type ranges, type coercion | [references/data-types.md](references/data-types.md) |
| Performance and cost | [references/dql-best-practices.md](references/dql-best-practices.md) |
| Errors, empty/partial results, limits | [references/troubleshooting.md](references/troubleshooting.md) |
| SQL / SPL / KQL translation | [references/dql-comparison.md](references/dql-comparison.md) |
| Ready-made scenario queries | [references/examples/](references/examples/) — `use-cases.md`, `logs.md`, `metrics.md`, `business-events.md`, `security-events.md`, `problems-and-events.md` |

## Environment-dependent facts

Data object names, bucket names, metric keys, entity and event field names, and lookup file paths depend on the tenant, its ingest configuration, and the user's permissions. The language rules in this skill are documented behavior; field names in examples are illustrative. When a field or metric key is not given by the user, discover it (`fieldsSnapshot`, `describe`, `metrics`, `load "/dt/platform/metrics.metadata"`) or state the assumption explicitly. Do not claim a query was executed unless you actually ran it.

## Common mistakes

| Wrong | Right |
|---|---|
| `sort count, direction: "descending"` | `sort count desc` |
| `fetch metrics` / `fetch dt.host.cpu.usage` | `timeseries avg(dt.host.cpu.usage)` |
| `summarize count() by host.name` | `summarize count(), by: {host.name}` |
| `filter status = 500` | `filter status == 500` |
| `filter status == "500"` on a numeric field | `filter status == 500` (or `toLong(status) == 500`) |
| `filter field != "x"` expecting nulls kept | `filter isNull(field) or field != "x"` |
| `limit 100 \| summarize ...` (aggregates a partial set) | `summarize ... \| sort ... \| limit 100` |
| `fetch logs \| sort timestamp desc \| filter ...` | filter first, sort last |
| `contains(lower(content), "error")` | `contains(content, "error", caseSensitive: false)` |
| SQL functions `len()`, `substr()`, `date_trunc()`, `case when` | `stringLength()`, `substring()`, `bin()` or `@`, `if()` |
| Counting a sampled query as-is | `count() * takeAny(dt.system.sampling_ratio)` |
| Comparing `timestamp` to a string | `timestamp > toTimestamp("2026-01-01T00:00:00Z")` or `timestamp > now() - 1h` |

## Validation checklist

Before returning a query, confirm:

- [ ] It starts with a valid starting command, and every later command follows `|`.
- [ ] Every command, function, and named parameter exists in [references/commands.md](references/commands.md) / [references/functions.md](references/functions.md) with the used spelling and casing.
- [ ] Optional parameters are named (`by:`, `interval:`, `from:`), multi-value parameters use `{...}`, subqueries use `[...]`.
- [ ] Operators are DQL operators (`==`, `!=`, `and`, `or`, `not`), string literals use double quotes, special field names use backticks.
- [ ] Types match on both sides of comparisons and arithmetic; conversions are explicit.
- [ ] `null` cases are handled deliberately in filters, `if()`, and aggregations.
- [ ] Timeframe, buckets, and filters are as narrow as the question allows; `sort`/`limit` come after aggregation.
- [ ] Fields referenced after `summarize`, `fields`, or `fieldsKeep` still exist at that stage.
- [ ] Join/lookup right sides are filtered or aggregated, and output field prefixes (`right.`, `lookup.`) are used in later stages.
- [ ] Tenant-specific names (fields, metric keys, buckets, lookup paths) are verified or labeled as assumptions.
- [ ] The answer states that validation was documentation-based unless the query was actually executed.
