# DQL aggregation commands

Use this file when you need to aggregate records into a table (`summarize`), turn non-metric records into time series (`makeTimeseries`), or profile the value distribution of fields (`fieldsSummary`).

## Contents

- [Choosing between summarize, makeTimeseries and timeseries](#choosing-between-summarize-maketimeseries-and-timeseries)
- [fieldsSummary](#fieldssummary)
- [makeTimeseries](#maketimeseries)
- [summarize](#summarize)
- [Common mistakes](#common-mistakes)

## Choosing between summarize, makeTimeseries and timeseries

| Need | Use | Why |
|---|---|---|
| Table of aggregates (totals, counts, top-N per group) from records | [`summarize`](#summarize) | One output record per group (or one record without `by:`). Accepts any [aggregation function](../functions/aggregation-functions.md). |
| Chart records (logs, spans, events, bizevents) over time | [`makeTimeseries`](#maketimeseries) | Buckets records by a timestamp field into arrays; restricted set of aggregation functions. |
| Chart metric data stored as metrics | [`timeseries`](../commands/metric-commands.md#timeseries) | Starting command that loads, filters and aggregates metric data directly; do not `fetch` metrics and then `makeTimeseries`. |
| A single value over the whole timeframe, but in time-series-shaped output | `makeTimeseries` with `scalar: true` | Not allowed with `start`/`end`. |
| Value distribution / cardinality of a few fields (data exploration) | [`fieldsSummary`](#fieldssummary) | Returns per-field counts and the top N values. |
| Self-join on the same data set | `summarize ... by: {key}` with `takeAny`/`collectArray` | Avoids reading the same table twice (see [summarize example](#summarize)); otherwise use [`join`](../commands/correlation-and-join-commands.md#join). |

## fieldsSummary

Computes the cardinality of the values of one or more fields and returns the most frequent values.

**Syntax**
```
fieldsSummary field, … [, topValues] [, extrapolateSamples]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| field | field identifier | yes | — | Field(s) to summarize. |
| topValues | positive long | no | `20` | Number of top values returned per field. |
| extrapolateSamples | boolean | no | not documented | Multiply the counts by the sampling rate (e.g. from `fetch ..., samplingRatio:`). |

**Returns:** one record per field with columns `field`, `rawCount`, `count`, `values` (array of records `{value, count}`).

```dql
data record(host = "host-a"), record(host = "host-a"), record(host = "host-b")
| fieldsSummary host
// -> field: host, rawCount: 3, count: 3, values: [{value: host-a, count: 2}, {value: host-b, count: 1}]
```

```dql
fetch logs, samplingRatio: 10000
| fieldsSummary dt.entity.host, topValues: 10, extrapolateSamples: true
```

## makeTimeseries

Builds time series from records in the pipeline, for charting raw non-metric data (logs, events, spans, bizevents) over time.

**Syntax**
```
makeTimeseries [by: { [expression, …] }] [, interval] [, bins] [, from] [, to] [, timeframe] [, time ,] [, spread ,] [, nonempty ,] [, scalar:] aggregation, …
```
Several aggregations can be grouped in braces: `makeTimeseries { count(), high = countIf(...), max(price) }, by: {...}`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| aggregation | aggregation function | yes | — | One or more of the functions listed below. Input values must be numeric. Optional alias: `name = agg(...)`. |
| time | expression | no | `timestamp`; if that field does not exist, `start_time` | Timestamp used to assign a record to a bucket. Must be set explicitly if neither field exists. |
| from | timestamp, duration | no | — | Series start; adjusted by alignment. |
| to | timestamp, duration | no | — | Series end; adjusted by alignment. |
| timeframe | timeframe | no | query timeframe | Series timeframe; adjusted by alignment. |
| bins | positive integer | no | `120` | Number of buckets. Mutually exclusive with `interval`. |
| interval | positive duration | no | derived from `bins` | Bucket length. Mutually exclusive with `bins`. |
| by | list of expressions | no | — | Split series by these expressions. |
| spread | timeframe | no | — | Timeframe expression used to distribute a record over buckets. Only instead of `time`, and only with `count` or `countIf`. |
| nonempty | boolean | no | not documented | Produce (empty) series even when no records arrive. |
| scalar | boolean | no | not documented | Compute one scalar value over the whole timeframe. Not for `start`/`end`. |

**Aggregation functions inside makeTimeseries**

| Function | Syntax |
|---|---|
| sum | `sum(expression [, default] [, rate])` |
| avg | `avg(expression [, default] [, rate])` |
| min | `min(expression [, default] [, rate])` |
| max | `max(expression [, default] [, rate])` |
| median | `median(expression [, weight] [, default] [, rate])` |
| percentile | `percentile(expression, percentile [, weight] [, default] [, rate])` |
| percentileFromSamples | `percentileFromSamples(expression, percentile [, originalCount] [, default] [, rate])` |
| percentRank | `percentRank(expression, value [, default] [, rate])` |
| count | `count([default] [, rate])` |
| countIf | `countIf(expression [, default] [, rate])` |
| countDistinctExact | `countDistinctExact(expression [, default] [, rate])` |
| countDistinctApprox | `countDistinctApprox(expression [, precision] [, default] [, rate])` |
| start | `start()` — only together with another aggregation |
| end | `end()` — only together with another aggregation |

| Function parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | expression | yes | — | Value the series is built from. |
| default | number | no | null | Value for empty buckets. |
| rate | duration | no | — | Normalizes each bucket: `(binValue / interval) * rate`. |
| percentile | double, long | yes (percentile functions) | — | Between `0` and `100`. |
| precision | long | no | `14` | `countDistinctApprox` precision, `3`–`16`. |
| weight | double, long | no | `1` | Weight of the expression; minimum `0`. |
| originalCount | double, long | no | — | Original element count of the array expression; minimum `0`. |
| value | double, long | yes (`percentRank`) | — | Value whose percentile rank is returned. |

**Returns:** one record per `by` group with `timeframe` (start/end), `interval` (duration), the `by` fields, and one array column per aggregation. Unnamed aggregations are named after the expression, e.g. `count()`. All series share the same timeframe, interval and length.

**Notes:**
- Interval adjustment: whether set via `bins` or `interval`, the interval is rounded to a well-known value — 1, 2, 3, 5, 10, 15, 30 minutes; 1, 2, 3, 4, 6, 8, 12, 24 hours; or any multiple of 24 hours up to 30 days — and the number of buckets may not exceed 1,500 elements per series.
- Alignment: buckets are aligned relative to the next midnight in the user's timezone, so the returned timeframe can start earlier and end later than requested. Example: timeframe July 14 10:00 – July 16 10:00 with `interval: 5h` becomes a 6h interval covering July 14 06:00 – July 16 12:00.
- Empty buckets are `null` unless the aggregation sets `default:`.
- If no record reaches the command, the result is empty (no rows). For a zero-filled chart combine `nonempty: true` with `default: 0`.
- Group-by key limit: the combined size of all grouping/sorting keys is limited to 128 kB (131,072 bytes) per record. Truncate or hash large keys, e.g. `substring(content, 0, 100)`.
- `scalar` placement is inconsistent in the docs: it is listed as a command parameter, but the only example passes it inside the aggregation and uses `countDistinct`, which is not in the function list above: `makeTimeseries countDistinct(dt.entity.host, scalar: true), by:{k8s.cluster.name}`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400")),
     record(timestamp = toTimestamp("2019-08-01T09:31:00.000-0400")),
     record(timestamp = toTimestamp("2019-08-01T09:31:30.000-0400")),
     record(timestamp = toTimestamp("2019-08-01T09:32:00.000-0400"))
| makeTimeseries count(),
    from: toTimestamp("2019-08-01T09:30:00.000-0400"),
    to: toTimestamp("2019-08-01T09:33:00.000-0400")
// -> interval: 1 min, count(): [1, 2, 1]
```

```dql
fetch bizevents, from: now() - 7d
| filter in(event.type, array("com.easytrade.long-sell", "com.easytrade.quick-sell"))
| makeTimeseries {
      count(),
      high_volume = countIf(amount >= 100 and amount <= 10000),
      max(price)
    },
    by: { accountId },
    interval: 1d
```

```dql
// spans have no timestamp field -> start_time is used automatically
fetch spans
| filter request.is_root_span == true
| makeTimeseries { avg = avg(duration), p50 = median(duration), p90 = percentile(duration, 90) }
```

```dql
// always return a zero-filled series, even with no matching records
fetch logs
| filter status >= 500
| makeTimeseries count = count(default: 0), interval: 30m, nonempty: true
```

## summarize

Groups records that share the same values of the `by` expressions and aggregates each group.

**Syntax**
```
summarize [field =] aggregation, ... [, by: {[field =] expression, ...}]
```
Multiple aggregations may be wrapped in braces: `summarize { a = count(), b = sum(x) }, by: { ... }`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| aggregation | array, boolean, counter, double, duration, ip, long, record, string, timeframe, timestamp | yes | — | Any [aggregation function](../functions/aggregation-functions.md); optional alias `name =`. |
| by (expression) | array, boolean, counter, double, duration, ip, long, record, string, timeframe, timestamp | no | — | Grouping expression(s); optional alias `name =`. |

**Returns:** one record per group with the `by` fields followed by the aggregation fields. Unnamed fields are named after the expression, e.g. `sum(value)`, `count()`.

**Null/edge behavior:**
- Without `by:` and with no input records, `summarize` still returns exactly one record: `count()` is `0`, other aggregations (e.g. `sum`, `collectArray`, `takeAny`) are `null`.
- Records where a `by` field is missing form a separate `null` group.
- Iterative expressions aggregate arrays element-wise: `summarize sum(a[])` over `[2, 2]` and `[7, 1]` -> `[9, 3]`.

| category | sum(value) |
|---|---|
| `a` | `7` |
| `b` | `10` |
| *null* | `3` |

**Notes:**
- Group-by key limit: combined size of all grouping/sorting keys is limited to 128 kB (131,072 bytes) per record (keys only, not the whole record). Truncate or hash large keys.
- Can replace a self-`join` on the same data: group by the key, use `takeAny` for single-valued fields and `collectArray` for fields with duplicate keys, then `expand`.

```dql
data record(value = 2, cat = "a"), record(value = 3, cat = "b"),
     record(value = 7, cat = "a"), record(value = 7, cat = "b"), record(value = 1, cat = "b")
| summarize sum = sum(value), by: { category = cat }
// -> a: 9, b: 11
```

```dql
// summarize instead of join on the same table
data record(key = "a", value = 1), record(key = "b", value = 2), record(key = "c", value = 4),
     record(key = "b", amount = 10), record(key = "c", amount = 20),
     record(key = "c", amount = 40), record(key = "d", amount = 50)
| summarize {
      value = takeAny(value),
      amount = arrayRemoveNulls(collectArray(amount))
    },
    by: { key }
| expand amount
// -> (b,2,10), (c,4,20), (c,4,40), (d,null,50)
```

```dql
fetch logs
| summarize {
      errors = countIf(loglevel == "ERROR"),
      warnings = countIf(loglevel == "WARN")
    },
    by: { dt.entity.host, dt.entity.process_group }
```

## Common mistakes

- `makeTimeseries ..., bins: 60, interval: 1m` -> use only one of `bins` or `interval`.
- Expecting `interval: 5h` exactly -> the interval is rounded to a well-known value (here `6h`); bucket count is capped at 1,500.
- Expecting zeros in empty buckets -> add `default: 0` to the aggregation; add `nonempty: true` if there may be no records at all.
- `makeTimeseries` on data without `timestamp`/`start_time` -> set `time: <timestampField>`.
- `spread:` with `avg`/`sum` -> `spread` works only with `count` or `countIf`, and replaces `time`.
- Non-numeric input to `makeTimeseries` aggregations -> convert first; inputs must be numeric.
- `fetch` of metric data + `makeTimeseries` -> use [`timeseries`](../commands/metric-commands.md#timeseries) for metrics.
- Expecting zero rows from `summarize count()` on empty input -> without `by:` one record (`count() = 0`) is returned.
- Grouping by a huge field like `content` -> group by `substring(content, 0, 100)` or a hash (128 kB key limit).
- `limit` before `summarize` -> produces aggregates over a truncated data set; aggregate first unless intended.
