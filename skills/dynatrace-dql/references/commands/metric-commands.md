# DQL metric commands

Use this file when querying Grail metrics: charting/aggregating metric data points with `timeseries`, exploring metric keys and dimensions with `metrics`, or reading metric metadata (kind, unit, dimensions) from the `/dt/platform/metrics.metadata` lookup file.

## Contents

- [Choosing a metric approach](#choosing-a-metric-approach)
- [timeseries](#timeseries)
  - [Aggregation functions](#aggregation-functions)
  - [Aggregating multiple timeseries](#aggregating-multiple-timeseries)
  - [Percentile aggregation](#percentile-aggregation)
  - [Default value and nonempty](#default-value-and-nonempty)
  - [Rate normalization](#rate-normalization)
  - [Join behavior (union)](#join-behavior-union)
  - [Time interval, interval and bins](#time-interval-interval-and-bins)
  - [Rollup](#rollup)
  - [Shift](#shift)
  - [Limits](#limits)
- [metrics](#metrics)
- [Retrieving metrics metadata](#retrieving-metrics-metadata)
- [Common mistakes](#common-mistakes)

## Choosing a metric approach

| Need | Use | Notes |
|---|---|---|
| Metric values over time (charts, math, alerting) | `timeseries` | Starting command; reads metric data points |
| Time series built from records (logs, spans, events, bizevents) | [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries) | Pipeline command after `fetch`; not for metric keys |
| Single value per group from records | [`summarize`](../commands/aggregation-commands.md#summarize) | Or `timeseries ..., scalar: true` for metrics |
| Which metric keys / dimension values exist (series list) | `metrics` | No timestamps or values; last 10 days; 100,000 series cap |
| Metric description, unit, kind, type, dimensions | `load "/dt/platform/metrics.metadata"` | Includes metrics no longer ingested; filter on `updated` |
| Which fields occur on metrics | [`fieldsSnapshot metrics`](../commands/data-source-commands.md#fieldssnapshot) | Supports `by:{metric.key}` |

## timeseries

Starting command that loads, filters, and aggregates metric data into time series. All series in one result are homogeneous: same start/end, interval, and number of elements.

**Syntax**
```
timeseries [column =] aggregation(metricKey [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])
    [, [column =] aggregation(metricKey, ...), ...]
    [, by:] [, filter:] [, union:] [, nonempty:] [, interval: | bins:]
    [, from:] [, to:] [,timeframe:] [,shift:] [,bucket: bucket, …]
```

Command-level parameters (the doc gives no parameter table for these; types/defaults below are only what the doc states or shows):

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| aggregation(s) | aggregation expression(s), optional `column =` alias | yes (at least one) | – | See [Aggregation functions](#aggregation-functions). Unaliased columns are named after the expression, e.g. `max(dt.host.cpu.usage)`. |
| by | dimension(s), single or `{...}` | optional | none | Split series by metric dimensions, e.g. `by:dt.entity.host`. |
| filter | boolean condition | optional | none | Global filter on source data before aggregation, applied to all aggregations, e.g. `filter:in(dt.entity.host, "HOST-1", "HOST-2")`. |
| union | boolean | optional | `false` | How series missing from some aggregation columns are combined (see [union](#join-behavior-union)). |
| nonempty | boolean | optional | `false` | When `true`, return a result even if no data matched (see [nonempty](#default-value-and-nonempty)). |
| interval | duration | optional | auto | Desired slot length; exclusive with `bins`. Adjusted to a well-known interval. |
| bins | number of time slots | optional | auto | Desired number of slots; exclusive with `interval`. |
| from / to | timeframe bounds (e.g. `-7d`) | optional | query timeframe | Start / end of the timeframe. |
| timeframe | timeframe | optional | query timeframe | Absolute timeframe. |
| shift | duration (e.g. `-7d`) | optional | none | Query a shifted timeframe but report timestamps of the original one. |
| bucket | bucket name(s) | optional | – | Restrict to metric buckets. |

**Returns:** one record per series with `timeframe` (record with `start`/`end`), `interval` (duration), the `by` dimensions, and one array column per aggregation (one element per time slot). Empty slots are `null` unless `default` is set.

```dql
timeseries usage=avg(dt.host.cpu.usage)
```
```dql
timeseries min_cpu=min(dt.host.cpu.usage), max(dt.host.cpu.usage, default:99.9),
  by:dt.entity.host, filter:in(dt.entity.host, "HOST-1", "HOST-2"), interval:1h, from:-7d
// -> columns: timeframe, interval ("1h"), dt.entity.host, min_cpu (may contain null),
//    max(dt.host.cpu.usage) (empty slots = 99.9)
```

**Permissions:** `storage:metrics:read` and `storage:buckets:read`.

### Aggregation functions

| Function | Syntax | Description |
|---|---|---|
| `sum` | `sum(metric.key [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Sum per time slot. |
| `avg` | `avg(metric.key [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Average per time slot. |
| `min` | `min(metric.key [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Minimum per time slot. |
| `max` | `max(metric.key [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Maximum per time slot. |
| `count` | `count(metric.key [, filter:] [, default:] [, scalar:])` | Number of distinct metric series per slot (cardinality). No `rollup`/`rate`. |
| `percentile` | `percentile(metric.key, percentile [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Estimated percentile per slot. For `histogram` metrics; `gauge`/`count` metrics require `rollup`. |
| `percentRank` | `percentRank(metric.key, value [, filter:] [, default:] [, rollup:] [, rate:] [, scalar:])` | Inverse of `percentile`: fraction (`0.0`–`1.0`) of values below `value`. For `histogram` metrics; `gauge`/`count` require `rollup`. |
| `countDistinct` (Preview) | `countDistinct(metric.key [, filter:] [, default:] [, scalar:])` | Approximate distinct count per slot; for metrics of type `cardinality`. |
| `start` | `start()` | Start timestamp of each slot. Only together with another aggregation. |
| `end` | `end()` | End timestamp of each slot. Only together with another aggregation. |

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| metric key | metric key identifier | yes | – | Metric to aggregate. |
| percentile | double, long | yes (`percentile`) | – | Between 0 and 100. |
| value | double, long | yes (`percentRank`) | – | Value whose rank is computed; must use the metric's unit (e.g. microseconds for `dt.service.request.response_time`). |
| rollup | enumeration: `min`, `max`, `sum`, `avg`, `total` | optional | same as the aggregation | Time aggregation, independent of the space aggregation. |
| default | number | optional | `null` | Fills empty time slots. |
| rate | duration | optional | none | Normalizes values: `(value / interval) * rate`. |
| scalar | boolean | optional | – | Compute one value spanning the whole timeframe. Not allowed on `start`/`end`. |
| filter | boolean | optional | none | Per-aggregation filter on source records before time/space aggregation. If all aggregations share a condition, use the global `filter:`. |

```dql
timeseries avg(dt.host.cpu.idle, rollup: avg, default: 0, rate: 10m)
```
```dql
timeseries count(dt.host.cpu.load), by: dt.entity.host
```
```dql
timeseries p99=percentile(dt.service.request.response_time, 99), by:{dt.entity.service}
| limit 5
```
```dql
timeseries rank=percentRank(dt.service.request.response_time, 70000), // 70 ms in µs
  by:{dt.entity.service}
| limit 5
```
```dql
timeseries countDistinct(dt.frontend.user.active.estimated_count)
```
```dql
timeseries min(dt.host.cpu.load), start(), end()
```

### Aggregating multiple timeseries

To combine series (e.g. across hosts), pipe into [`summarize`](../commands/aggregation-commands.md#summarize) with an iterative expression (`field[]`). Only `min`, `max`, `sum`, and `avg` support iterative expressions. Group by `timeframe` and `interval`.

```dql
timeseries usage=avg(dt.host.cpu.usage), by: dt.entity.host
| fieldsAdd entityName(dt.entity.host)
| filter dt.entity.host.name == "EasyTrade"
| summarize usage=avg(usage[]), by:{timeframe, interval}
```

### Percentile aggregation

- `timeseries` percentiles are estimates accurate to about 2.2% (an estimated p90 of 679 ms means the true value is within roughly 664–693 ms). Exceptionally skewed distributions may need a higher error guarantee.
- Only `dt.service.request.response_time` and `dt.service.request.service_mesh.response_time` support `percentile` without `rollup`; all other metrics must set `rollup`.
- For histogram buckets ingested via OTLP or Prometheus: results are not guaranteed to match PromQL, and estimates are bounded by `float.MIN_VALUE` / `float.MAX_VALUE`.

```dql
timeseries percentile(dt.host.cpu.usage, 90, rollup:avg)
```

### Default value and nonempty

- Missing slots are `null`; `default:` replaces them with a number.
- If no series match at all, `timeseries` returns no records (`nonempty` defaults to `false`), so a downstream ratio becomes empty instead of `0`. Combine `nonempty:true` with `default:0` to get a zero-filled series.

```dql
timeseries http_503=sum(http_requests, default:0), filter:{code==503}, nonempty:true
| join on:interval, [timeseries http_total=sum(http_requests)], fields:{http_total}
| fieldsAdd ratio=http_503[]/http_total[]*100
// -> http_503 [0,0,0,0], http_total [1,5,2,4], ratio [0,0,0,0]
// without nonempty/default: no records
```

### Rate normalization

`rate:` divides each slot by the interval and rescales to the given duration. If `sum(dt.requests.failed)` returns `[300,300,600,900]` at a `5m` interval, `sum(dt.requests.failed, rate:1s)` returns `[1,1,2,3]`.

### Join behavior (union)

With several aggregations and `by:`, `union:false` (default) keeps only series present in every column (like an inner join); `union:true` keeps all series and fills missing columns with nulls (like an outer join). Example: `failed` exists for HOST-1, HOST-2; `success` for HOST-2, HOST-3.

| `union` | host | failed | success |
|---|---|---|---|
| `false` | `HOST-2` | `[2,2,2,2]` | `[20,20,20,20]` |
| `true` | `HOST-1` | `[1,1,1,1]` | `[null,null,null,null]` |
| `true` | `HOST-2` | `[2,2,2,2]` | `[20,20,20,20]` |
| `true` | `HOST-3` | `[null,null,null,null]` | `[30,30,30,30]` |

```dql
timeseries failed=sum(dt.requests.failed), success=sum(dt.requests.success), by:host, union:true
```

### Time interval, interval and bins

- By default the interval is derived from the timeframe so the point count suits graphing (e.g. 1 day -> 10-minute slots, 144 points).
- `interval` and `bins` are optional and mutually exclusive.
- The effective interval is always adjusted to:
  - a well-known interval: 1, 2, 3, 5, 10, 15, or 30 minutes; 1, 2, 3, 4, 6, 8, 12, or 24 hours; or any multiple of 24 hours up to 30 days;
  - at most 1,500 elements per series.
- Slots are aligned to the next midnight in the specified timezone, so the returned timeframe is equal to or larger than requested (start may move earlier, end later).
- Example: timeframe July 14 10:00 – July 16 10:00 with `interval:5h` -> 6h is used; anchor July 17 00:00; new end July 16 12:00; new start July 14 06:00.

### Rollup

Every `timeseries` query rolls data up into slots (time aggregation), then aggregates across series (space aggregation). By default both use the aggregation function (e.g. `min` -> min of mins). Use `rollup:` (`min`, `max`, `sum`, `avg`, `total`) to choose the time aggregation independently.

```dql
timeseries failed = avg(dt.requests.failed, rollup:sum)   // average of per-slot sums
```

### Shift

`shift:` queries a timeframe moved by the given duration (negative = past, positive = future) and maps the data points back onto the original timestamps. E.g. timeframe 13:00–15:00 with `shift:-1d` reads the previous day 13:00–15:00; a point at 13:30 yesterday is returned at 13:30 today.

```dql
timeseries avail=avg(dt.host.disk.avail), by:{dt.entity.host}, from:-24h
| append [
    timeseries avail.7d=avg(dt.host.disk.avail), by:{dt.entity.host}, shift:-7d
  ]
```

### Limits

- Max 1,500 elements per series (interval is coarsened to fit).
- Combined size of all grouping/sorting keys: 128 kB (131,072 bytes) per record (key fields only, not the whole record). Truncate or hash large keys, e.g. `substring(content, 0, 100)`.

## metrics

Retrieves metric series (metric keys, dimension keys and values) for exploration. Returns no timestamps and no values, so it cannot be used for charting or calculations — use [`timeseries`](#timeseries).

**Syntax**
```
metrics [, bucket: bucket, …] [, from] [, to] [, timeframe]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| bucket | string (bucket name or pattern) | optional | – | Bucket(s) to read from. |
| from | timestamp, duration, string | optional | – | Start (when no explicit `timeframe`). A duration is an offset from `now()`. |
| to | timestamp, duration, string | optional | – | End (when no explicit `timeframe`). A duration is an offset from `now()`. |
| timeframe | timestamp, string | optional | global timeframe | Desired timeframe. |

**Returns:** one record per metric series with `metric.key` and its dimensions.

**Notes:**
- Limits: time range up to the last 10 days; at most `100,000` metric series per query. Filter results to stay within the series limit.
- Timeframe selection is coarse: a series is included if it has data anywhere in a storage window overlapping the requested timeframe, even if no individual data point falls inside the exact range. Use `timeseries` for exact time bounds.
- Permissions: `storage:metrics:read` and `storage:buckets:read`.

```dql
metrics
| filter dt.entity.host == "HOST-6DF6DE092963F2AB"
| dedup metric.key
```

## Retrieving metrics metadata

The read-only lookup file `/dt/platform/metrics.metadata` lists the metrics in the environment with descriptive attributes and dimensions (same data as the Metrics metadata settings page). Read it with [`load`](../commands/data-source-commands.md#load).

```
load "/dt/platform/metrics.metadata"
```

| Field | Type | Description |
|---|---|---|
| metric.key | string | Unique metric key, e.g. `dt.host.cpu.idle`. |
| kind | string | `gauge`, `count`, `histogram`, `cardinality`. |
| name | string | Metric name. |
| description | string | Metric description. |
| unit | string | Unit, e.g. `By` (bytes), `%`, `ms`. |
| dimensions | array of string | Available dimensions, e.g. `host.name`, `k8s.cluster.name`. |
| metric.type | string | `summary_stats` (stores both `gauge` and `count`), `histogram`, `cardinality`. |
| updated | timestamp | Most recent time the key was active (not real-time). |

**Notes:**
- One record per metric; metrics no longer ingested remain in the file — filter on `updated` for active ones.
- Use `kind`/`metric.type` to pick a valid aggregation: `percentile`/`percentRank` for `histogram` (otherwise add `rollup`), `countDistinct` for `cardinality`.

```dql
load "/dt/platform/metrics.metadata"
| search "host"   // key, name, description, or dimensions mention "host"
```

## Common mistakes

- `fetch metrics` or `fetch ... | makeTimeseries` for metric keys -> use `timeseries avg(metric.key)`.
- Using `metrics` to chart or compute -> it returns no values; use `timeseries`.
- `timeseries percentile(dt.host.cpu.usage, 90)` -> add `rollup:` (e.g. `rollup:avg`); only the two service response-time metrics work without it.
- `percentRank(dt.service.request.response_time, 70)` meaning 70 ms -> the value is in the metric's unit (microseconds): `70000`.
- `countDistinct` on a gauge -> it applies to `cardinality` metrics.
- `start()` / `end()` alone -> combine with at least one aggregation.
- Setting both `interval:` and `bins:` -> they are mutually exclusive.
- Expecting `interval:5h` or exactly the requested timeframe -> interval snaps to well-known values and the timeframe is widened to align slots.
- Ratio of two `timeseries` is empty when one side has no data -> use `default:0` and `nonempty:true`.
- Missing series when combining aggregations -> default `union:false` drops series absent from any column; set `union:true`.
- `summarize avg(usage)` over timeseries arrays -> use iterative `avg(usage[])` with `by:{timeframe, interval}`.
- Grouping by very large values -> key size limit 128 kB per record; truncate/hash keys.
