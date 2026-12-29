# Metric queries for Data Explorer tiles

- [Two query forms](#two-query-forms)
- [Selector syntax](#selector-syntax)
- [Filtering](#filtering)
- [Ratios](#ratios)
- [metricExpressions](#metricexpressions)
- [Common metrics](#common-metrics)
- [Unknown metrics and entities](#unknown-metrics-and-entities)
- [Limits and cost](#limits-and-cost)

## Two query forms

| | Builder | Advanced |
|---|---|---|
| Set | `metric`: bare key | `metricSelector`: full selector |
| Other field | `metricSelector: null` | `metric: null` |
| Uses `filterBy`, `splitBy`, `spaceAggregation`, `limit`, `sortBy` | yes | no; everything is in the selector |
| Use when | Users will edit in the UI | Ratios, transformations, compact JSON |

The API model marks `metric`, `filterBy`, and `splitBy` as required, yet the
server exports them as `null` in advanced queries **[Observed]**. Include the
keys anyway.

Builder query, partial snippet:

```json
{
  "id": "A",
  "metric": "builtin:service.response.time",
  "metricSelector": null,
  "spaceAggregation": "PERCENTILE_90",
  "timeAggregation": "DEFAULT",
  "splitBy": ["dt.entity.service"],
  "sortBy": "DESC",
  "sortByDimension": null,
  "filterBy": {
    "filter": null,
    "globalEntity": null,
    "filterType": null,
    "filterOperator": "AND",
    "entityAttribute": null,
    "relationship": null,
    "criteria": [],
    "nestedFilters": [
      {
        "filter": "dt.entity.service",
        "globalEntity": null,
        "filterType": "TAG",
        "filterOperator": "OR",
        "entityAttribute": null,
        "relationship": null,
        "nestedFilters": [],
        "criteria": [
          { "value": "REPLACE_TAG", "evaluator": "IN", "matchExactly": null }
        ]
      }
    ]
  },
  "limit": 10,
  "rate": "NONE",
  "enabled": true
}
```

`filterType` is `TAG`, `NAME`, `ID`, `ENTITY_ATTRIBUTE`, or `DIMENSION`. For
`NAME`, set `entityAttribute` to `entityName`; `matchExactly` chooses equals or
contains.

## Selector syntax

`metric key`, then transformations applied **left to right**. **[Doc]**

```text
builtin:service.response.time
  :filter(in("dt.entity.service",entitySelector("type(SERVICE),tag(~"checkout~")")))
  :splitBy("dt.entity.service")
  :percentile(90)
  :sort(value(percentile(90),descending))
  :limit(10)
```

| Transformation | Use |
|---|---|
| `:filter(…)` | `eq`, `ne`, `prefix`, `suffix`, `contains`, `in(…entitySelector…)`, `existsKey`, `series`; combine with `and`, `or`, `not` |
| `:splitBy("dim")` | Keep listed dimensions, merge the rest. `:splitBy()` merges all |
| `:avg :max :min :sum :count :value :median :percentile(N) :auto` | Aggregation; the metric must support it |
| `:sort(value(avg,descending))`, `:limit(10)` | Ranking; always sort before limiting |
| `:default(0)` | Fill gaps where at least one point exists. `default(0,always)` needs `splitBy()` first |
| `:rate(1m)` | Count to rate. Needs an aggregation before it; once per chain |
| `:timeshift(-1w)` | Compare with the past; negative = earlier. Put it last, in a second query next to the unshifted one |
| `:fold(avg)` | Reduce a series to one value |
| `:names` | Add entity names next to IDs |
| `:toUnit(MicroSecond,MilliSecond)` | Convert units; do not divide by hand |
| `:rollup`, `:smooth`, `:partition`, `:delta`, `:last`, `:parents`, `:merge` | See the official metric selector page |

Inside a quoted string, escape `"` and `~` with `~`. In JSON the outer quotes
also need a backslash: `entitySelector(\"type(SERVICE),tag(~\"checkout~\")\")`.
Quote key sections with special characters: `custom."5xx_errors"`.

## Filtering

Choose the widest mechanism that still fits **[Advice]**:

1. Dashboard management zone: no change per tile, viewers can reuse the design
2. Tile management zone: mixed-scope dashboards
3. Tag through `entitySelector`: follows entities as they come and go
4. Entity name: readable, breaks on rename
5. Entity ID: only for one specific entity; never portable

```text
Tag:         :filter(in("dt.entity.host",entitySelector("type(HOST),tag(~"env:prod~")")))
Zone:        :filter(in("dt.entity.host",entitySelector("type(HOST),mzName(~"Payments~")")))
Name:        :filter(in("dt.entity.service",entitySelector("type(SERVICE),entityName.equals(~"checkout~")")))
Relation:    :filter(in("dt.entity.process_group_instance",entitySelector("type(PROCESS_GROUP_INSTANCE),fromRelationships.isProcessOf(type(HOST),tag(~"env:prod~"))")))
Dimension:   :filter(eq("Apdex category","FRUSTRATED"))
Threshold:   :filter(series(max,gt(90)))
```

An entity selector needs `type` or `entityId`, covers one type, and is limited
to 2,000 characters **[Doc]**. Relationship names depend on the entity type;
read them from `GET /api/v2/entityTypes/{type}`.

## Ratios

A correct overall failure rate divides totals:

```text
((builtin:service.errors.server.count:splitBy():value:default(0))
 /(builtin:service.requestCount.server:splitBy():value))*(100)
```

- Both sides need the same dimensions. Split both, or neither.
- Pairs without a match are dropped, and `null` on one side gives `null`.
  Hence `:default(0)` on the error count only: no traffic should stay empty.
- Apply `sort` and `limit` to the result, not to each side.
- Pair matching scopes: `errors.server.count` with `requestCount.server`, not
  with `requestCount.total`.
- Do not multiply a metric that is already a percentage by 100.

`builtin:service.errors.server.rate` is fine **per service**. Averaged over all
services it ignores how much traffic each one has.

## metricExpressions

The API describes this as generated from the tile configuration, and exports
always contain it. Whether a server rebuilds it when it is missing or stale is
**not verified**. Keep it consistent with `queries`:

```bash
python3 scripts/validate_dashboard.py dashboard.json --print-expressions
```

To write the result into the file, set `metricExpressions` to `[]` and use
`--fill-expressions` instead.

Stored form **[Observed]**, where `S` is the query selector:

| Visualization | Expression |
|---|---|
| Graph, stacked area | `resolution=null&(S):limit(100):names`, more queries joined with commas |
| Top list, pie | `resolution=Inf&(S):limit(100):names` |
| Single value | As top list, plus a second entry `resolution=null&(S)` for the sparkline |
| Honeycomb, table | `resolution=Inf&(S):names` |

In builder mode, `S` is
`metric:filter(…):splitBy(…):agg:sort(value(agg,descending)):limit(n)`; the
script derives it. When it reports a tile as not derivable, build that tile in
Data Explorer and export it. For metrics without `value` or a clear total, the
UI may store `resolution=null` with `:fold(auto)` instead.

## Common metrics

All 2,250 documented keys are in
[builtin-metrics.tsv](../assets/builtin-metrics.tsv). Search it instead of
extrapolating a key.

| Key | Unit | Aggregations |
|---|---|---|
| `builtin:service.response.time`, `.response.server` | microsecond | avg, count, max, median, min, percentile, sum |
| `builtin:service.requestCount.total`, `.requestCount.server` | count | value |
| `builtin:service.errors.total.count`, `.errors.server.count` | count | value |
| `builtin:service.errors.total.rate`, `.errors.server.rate`, `.errors.fivexx.rate`, `.errors.fourxx.rate` | percent | avg |
| `builtin:service.successes.server.rate` | percent | avg; already 0–100 |
| `builtin:service.keyRequest.response.server` | microsecond | as response time; split by `dt.entity.service_method` |
| `builtin:host.cpu.usage`, `builtin:host.mem.usage` | percent | avg, max, min |
| `builtin:host.disk.usedPct` | percent | avg, max, min; add `dt.entity.disk` |
| `builtin:host.disk.free` | percent free | avg, max, min; low is bad, so use `min` and sort ascending |
| `builtin:host.disk.avail` | byte free | avg, max, min; as above |
| `builtin:host.cpu.load` | ratio | avg, max, min |
| `builtin:host.net.nic.trafficIn`, `.trafficOut` | bit/s | avg, max, min; one series per network interface |
| `builtin:host.availability` | percent | avg |
| `builtin:tech.generic.cpu.usage` | percent | per `dt.entity.process_group_instance` |
| `builtin:kubernetes.container.restarts`, `.oom_kills` | count | value |
| `builtin:kubernetes.workload.cpu_usage` | millicores | avg, max, min |
| `builtin:apps.web.actionCount.category` | count | value; split by `Apdex category` |

`requestCount.*` and `errors.*.count` are counts per interval: use `:value` for
totals and `:rate(1m)` for throughput. The catalogue names `value` as their only
aggregation; exports also use `sum` **[Observed]**.

- **`.server` or `.total`/`.time`?** `response.server` and `requestCount.server`
  are measured on the server side; `response.time` and `requestCount.total` are
  the general figures shown for a service. Pick one family per dashboard.
- **Network per host.** Splitting by host and using `avg` averages the
  interfaces. Use `max` and title it "busiest interface", or look up the interface
  dimension with `GET /metrics/{metricKey}` and split by it.
- **Requests per minute** is one number (`SINGLE_VALUE`) for "how much now" and a
  line for "how did it change", because a rate is continuous.

## Unknown metrics and entities

For any key that is not `builtin:` and any ID, do not guess. Use a placeholder
and give the user the lookup. With an API token these are read-only calls:

| Need | Request (Environment API v2) | Token scope |
|---|---|---|
| Find a metric | `GET /metrics?text=REPLACE_TERM` | `metrics.read` |
| Unit, dimensions, aggregations | `GET /metrics/{metricKey}` | `metrics.read` |
| Test a selector | `GET /metrics/query?metricSelector=…&from=now-2h` | `metrics.read` |
| Entity ID | `GET /entities?entitySelector=type(SERVICE),entityName("checkout")` | `entities.read` |
| SLO ID | `GET /slo` | `slo.read` |
| Management zone ID | `GET /api/config/v1/managementZones` (Configuration API) | `ReadConfig` |

URL-encode parameters. In the UI, Data Explorer lists metrics, and an entity ID
is in the address of its page. If the `dtmgd` CLI is configured, it can run the
metric and entity lookups.

Before writing a tile for a custom metric you need its **key, dimensions, unit,
and supported aggregations**. Until then, deliver the tile with
`REPLACE_METRIC_KEY:splitBy():auto` and name what is missing. `auto` uses the
metric's default aggregation. State that merging may hide a single bad queue,
host, or tenant.

## Limits and cost

**[Doc]**

- 10 metrics per visualization
- Single value, top list, pie, honeycomb, and heatmap show one metric
- 20 series by default; 100 at most, except for honeycomb and table
- Tile queries return at most 4,000 points, then use a coarser resolution

**[Advice]** Filter before splitting. Split only by dimensions a reader needs;
request or URL dimensions multiply series. Rank with `sort` and `limit(10)`.
