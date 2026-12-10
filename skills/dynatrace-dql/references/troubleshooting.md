# DQL troubleshooting, limits, and diagnostics

Use this file when a query fails, returns nothing, returns fewer or different records than expected, or hits a size or scan limit.

**Coverage note:** Dynatrace has not published a dedicated "query limits and errors" reference (the page exists only as a placeholder). The limits below are the ones documented on individual command, function, and feature pages. Exact error message wording is not documented; match on meaning, not text.

## Contents

- [Diagnostic procedure](#diagnostic-procedure)
- [Symptom table](#symptom-table)
- [Documented limits](#documented-limits)
- [Type and null problems](#type-and-null-problems)
- [Permission effects](#permission-effects)
- [Diagnostic snippets](#diagnostic-snippets)

## Diagnostic procedure

1. **Isolate the stage.** Run the starting command alone with `| limit 10`, then add stages back one at a time until the problem appears.
2. **Verify field names and types.** Use `describe <dataObject>`, `fieldsSnapshot <dataObject>`, or `| fieldsAdd t = type(<field>)` on a few records. Field names are case-sensitive.
3. **Verify the scope.** Check the effective timeframe (UI selector vs `from:`/`to:`/`timeframe:`), `bucket:` patterns, and `samplingRatio`.
4. **Check `null` semantics** for every filter and condition (see [Type and null problems](#type-and-null-problems)).
5. **Check limits** for joins, grouping keys, distinct counts, and time series (see [Documented limits](#documented-limits)).
6. Report what was verified by documentation versus what requires running the query in the user's environment.

## Symptom table

| Symptom | Likely cause | Fix |
|---|---|---|
| Syntax error at a parameter | Optional parameter passed positionally, or wrong separator | Name optional parameters (`interval: 5m`, `by: {...}`); separate parameters with commas; use `{}` for parameter groups and `[]` for subqueries |
| Syntax error near `=` in a filter | SQL-style equality | Use `==` for comparison; `=` only assigns field names (`fieldsAdd x = ...`, `summarize c = count()`) |
| Error at a field name with `-`, space, `:`, `/`, or leading digit | Name not valid unquoted | Wrap in backticks: `` `k8s.pod.label.app-name` ``, `` `1st` ``; escape backticks/backslashes inside |
| Unknown function | Function borrowed from SQL/SPL/KQL | Look it up in [functions.md](functions.md); map with [dql-comparison.md](dql-comparison.md) |
| `sort ..., direction: ...` rejected | Not DQL syntax | `sort field desc` |
| Query returns 1,000 records although more exist | Default `limit` of 1,000 is appended when no `limit` is set | Aggregate, or set `limit` explicitly |
| Empty result | Timeframe too narrow or not covering the data; wrong bucket; wrong data object; case-sensitive mismatch; type mismatch (`"404"` vs `404`); comparison with a `null` field; missing permissions | Widen the timeframe; drop `bucket:`; check field values with `summarize count(), by: {field}`; use `caseSensitive: false` where supported; convert types |
| `makeTimeseries` returns no record at all | No input records in the timeframe | Use `nonempty: true` together with a `default:` value in the aggregation to get a zero-filled series |
| Time series has `null` gaps | No data in some bins | Set `default: 0` in the aggregation (`count(default: 0)`) |
| `summarize` result has a `null` group | A `by:` field is missing on some records | Filter `isNotNull(field)` first, or keep the group intentionally |
| Joined fields missing or named unexpectedly | `join` prefixes right-side fields with `right.`; `lookup` prefixes with `lookup.` by default | Reference `right.<field>` / `lookup.<field>`, or set `prefix:` / `fields: {...}` |
| `lookup` returns one value although several rows match | `lookup` keeps only the first matching row | Use `join` (all matches) or `joinNested` (matches as an array) |
| Records with `null` keys not matched in `lookup` | `null` never matches `null` | Replace nulls with `coalesce()` on both sides if they must match |
| Join or lookup query fails on size | Right side (or the side executed first) exceeds 128 MB | Filter or aggregate the subquery; set `executionOrder: leftFirst` when the left side is smaller |
| `countDistinctExact` fails | More than 1,000,000 distinct values (warning from 100,000) | Use `countDistinctApprox` / `countDistinct` |
| Grouping or sorting fails on large keys | Combined grouping/sorting key size above 128 kB per record | Group/sort on shorter fields (e.g. a hash or a parsed ID) instead of large strings or records |
| Time series interval differs from the requested one | `interval`/`bins` adjusted to well-known intervals and the 1,500-element limit | Request a coarser interval or a shorter timeframe |
| Counts too low after sampling | `samplingRatio` returns about 1/ratio of records | Multiply by `dt.system.sampling_ratio`, or remove sampling for exact counts and rare events |
| Results incomplete for a long timeframe | `fetch` reads at most `scanLimitGBytes` (default 500 GB uncompressed) | Narrow the timeframe/buckets, or raise `scanLimitGBytes` (`-1` = no limit) deliberately |
| A newly ingested field is missing in `fieldsSnapshot` | Snapshot data is collected periodically | Query records directly (`fetch ... \| fields <field> \| limit 10`) |
| `parse` or `fieldsAdd` silently replaced a field | Added fields override existing fields with the same name | Use distinct names or `fieldsRename` first |
| `parse` produced `null` fields | Pattern did not match the record | Test with `data record(content = "...")`; adjust the DPL pattern; use `preserveFieldsOnFailure: true` to keep existing values |

## Documented limits

| Area | Limit / default |
|---|---|
| Default query timeframe | 2 hours unless set by the app, API, or query |
| Default result size | 1,000 records when no `limit` is specified |
| `fetch` `scanLimitGBytes` | Default 500 GB uncompressed; `-1` reads everything in the timeframe |
| `fetch` `samplingRatio` | `logs`, `spans`: 1 (default), 10, 100, 1000, 10000, 100000. `user.sessions`, `user.events`: 1 (default), 10, 100, 1000, 10000 |
| `join`, `lookup`, `joinNested` | 128 MB result size for the side executed first (right side by default); query fails when exceeded |
| Grouping / sorting keys (`summarize`, `makeTimeseries`, `timeseries`, `dedup`, `sort`) | 128 kB (131,072 bytes) combined key size per record |
| `makeTimeseries`, `timeseries` | Max 1,500 elements per series; `makeTimeseries` default `bins` = 120 |
| `metrics` command | Time range up to the last 10 days; at most 100,000 metric series per query |
| `countDistinctExact` | Fails above 1,000,000 distinct values; warns from 100,000 |
| `countDistinctApprox` `precision` | 3–16, default 14 |
| `collectArray`, `collectDistinct` `maxLength` | 1–131,072, default 131,072 |
| `arrayMovingAvg/Max/Min/Sum` window | Maximum 60 |
| `fieldsKeep` / `fieldsRemove` name patterns | Max 64 wildcard characters; consecutive wildcards (`**`) not supported |
| `fieldsSummary` `topValues` | Default 20 |
| Lookup files (`load`) | Max 10,000 files per environment, 100 MB per file, 128 fields; `/dt/` prefix is reserved and read-only |
| `previewExternalParse` `skipRecords` | Default 0, maximum 10 |

Details and context: [commands/data-source-commands.md](commands/data-source-commands.md), [commands/aggregation-commands.md](commands/aggregation-commands.md), [commands/correlation-and-join-commands.md](commands/correlation-and-join-commands.md), [commands/metric-commands.md](commands/metric-commands.md), [commands/external-data-commands.md](commands/external-data-commands.md).

## Type and null problems

- DQL is strongly typed. `"500" == 500` is not `true`. Convert explicitly with `toLong()`, `toDouble()`, `toString()`, `toTimestamp()`, `toDuration()`, `toIp()`.
- `as*()` functions (`asLong`, `asString`, …) do not convert; they return `null` when the value is not already of that type. Use them to pick values of one type out of a heterogeneous field.
- Comparisons and arithmetic with `null` yield `null`. Logical operators follow three-valued logic (for example `true and null` is `null`). See [operators.md](operators.md).
- `filter cond` drops records where `cond` is `null`; `filterOut cond` keeps them. `filter not x` and `filterOut x` therefore differ for `null`.
- Use `isNull()`, `isNotNull()`, `exists()`, `coalesce()`, `isTrueOrNull()`, `isFalseOrNull()` to make intent explicit. See [functions/boolean-functions.md](functions/boolean-functions.md) and [functions/conditional-functions.md](functions/conditional-functions.md).
- Aggregations over mixed types can return `null` (for example `min`/`max` over mixed types other than long + double). See [functions/aggregation-functions.md](functions/aggregation-functions.md).
- Sorting heterogeneous fields orders by type first (boolean, long/double, binary, string, timestamp, duration, timeframe, uid, smartscape_id, ip, array, record).

## Permission effects

- Querying a data object requires the table permission (for example `storage:logs:read`, `storage:spans:read`, `storage:metrics:read` for `timeseries`, `storage:smartscape:read` for Smartscape commands, `storage:system:read` for `dt.system.events`) plus `storage:buckets:read` for the buckets involved.
- Bucket-level and record-level permissions (conditions on fields such as `dt.security_context`, `host.name`, `k8s.namespace.name`, `k8s.cluster.name`, `event.kind`, `event.type`) restrict which records a user can read. Two users can get different results from the same query.
- Bucket read access can be restricted by query consumption type (`storage:query-consumption` `INCLUDED` vs `ON_DEMAND`).
- When results differ between users or are unexpectedly empty, ask whether the user has access to the relevant buckets and records before rewriting the query.

## Diagnostic snippets

```dql
// Which fields exist and how often
fieldsSnapshot logs
```

```dql
// Schema with data types
describe logs
```

```dql
// Inspect actual values and types of a suspect field
fetch logs, from: -15m
| fields timestamp, status = http.response.status_code
| fieldsAdd t = type(status)
| limit 20
```

```dql
// Value distribution before writing an exact filter
fetch logs, from: -1h
| summarize c = count(), by: {loglevel}
| sort c desc
```

```dql
// Test a parse pattern on a literal record before running it on real data
data record(content = "GET /api/cart 503 120ms")
| parse content, "LD:method ' ' LD:path ' ' INT:status ' ' INT:ms 'ms'"
```

```dql
// Verify the sampling ratio actually applied
fetch logs, samplingRatio: 100
| fields dt.system.sampling_ratio
| limit 1
```
