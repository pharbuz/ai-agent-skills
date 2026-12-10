# Metric query patterns (timeseries)

Use this file when you query metrics with [`timeseries`](../commands/metric-commands.md#timeseries): top-N series, enrichment with Smartscape node data, arithmetic across metrics, period-over-period comparison, rates, percentiles, and gap handling.

**Environment-dependent:** every metric key (`dt.host.cpu.usage`, `dt.host.disk.avail`, `dt.kubernetes.*`, `dt.process.network.sessions.*`, `log.readiness_probe.*`, ...), every dimension (`dt.smartscape.host`, `aws.availability_zone`, `endpoint.name`, `availability.state`), and every Smartscape node field name (`"cores"`, `"k8s.annotations"`, `tags`) depends on what your environment ingests. Discover keys with `metrics | dedup metric.key` or `load "/dt/platform/metrics.metadata"` (see [metric-commands.md](../commands/metric-commands.md#metrics)). IDs and name prefixes below are placeholders.

## Contents

- [Average across all series](#average-across-all-series)
- [Top N hosts by a single value](#top-n-hosts-by-a-single-value)
- [Filter series by node attributes (subquery)](#filter-series-by-node-attributes-subquery)
- [Count series](#count-series)
- [Several metrics, one result](#several-metrics-one-result)
- [Arithmetic between series](#arithmetic-between-series)
- [Aggregate by a node attribute](#aggregate-by-a-node-attribute)
- [Combine queries with append](#combine-queries-with-append)
- [Ratio with missing data](#ratio-with-missing-data)
- [Keep series missing in one column (union)](#keep-series-missing-in-one-column-union)
- [Rate normalization](#rate-normalization)
- [Compare with last week (shift)](#compare-with-last-week-shift)
- [Percentiles](#percentiles)
- [Label series by threshold](#label-series-by-threshold)
- [Re-aggregate series by a derived dimension](#re-aggregate-series-by-a-derived-dimension)
- [Common mistakes](#common-mistakes)

## Average across all series

Goal: one series with average CPU usage across all hosts.

```dql
timeseries usage = avg(dt.host.cpu.usage)
```

- Without `by:`, all series are aggregated into one. The interval is chosen automatically from the timeframe unless `interval:` or `bins:` is set.

## Top N hosts by a single value

Goal: the three hosts with the highest average CPU over the timeframe, as a table.

```dql
timeseries usage = avg(dt.host.cpu.usage, scalar: true), by:{dt.smartscape.host}
| fieldsAdd host_name = getNodeName(dt.smartscape.host)
| sort usage desc
| limit 3
| fields dt.smartscape.host, host_name, usage
```

- `scalar: true` returns one value for the whole timeframe instead of an array, so it can be sorted directly.
- To keep the chart but rank by average, keep the array and add `| fieldsAdd avg_usage = arrayAvg(usage)` then `| sort avg_usage desc`.

## Filter series by node attributes (subquery)

Goal: CPU usage only for hosts whose tags contain a token.

```dql
timeseries usage = avg(dt.host.cpu.usage),
    filter: dt.smartscape.host in [smartscapeNodes HOST | filter tags ~ "BF" | fields id]
```

- `expr in [subquery]` requires the subquery to return a single field; here the node `id`.
- `~` is a case-insensitive token search; on arrays it matches if any element matches.

## Count series

Goal: how many hosts report CPU usage; and hosts per availability zone.

```dql
timeseries usage = avg(dt.host.cpu.usage), by:{dt.smartscape.host}
| summarize count()
```

```dql
timeseries num_hosts = count(dt.host.cpu.usage),
    by:{aws.availability_zone},
    filter: startsWith(aws.availability_zone, "us-east-1")
```

- `summarize` after `timeseries` counts result records (one per series).
- The `timeseries` `count` aggregation returns the number of distinct series per time slot (cardinality), not the number of data points.

## Several metrics, one result

Goal: top hosts by bytes read, with bytes written for context.

```dql
timeseries bytes_read = sum(dt.host.disk.bytes_read, scalar: true),
    bytes_written = sum(dt.host.disk.bytes_written, scalar: true),
    by:{dt.smartscape.host}
| sort bytes_read desc
| limit 3
| fields dt.smartscape.host, host_name = getNodeName(dt.smartscape.host), bytes_read, bytes_written
```

- Multiple aggregations in one `timeseries` share `by:` and the global `filter:`; by default only series present in all columns are returned (see `union`).

## Arithmetic between series

Goal: available CPU per Kubernetes node (allocatable minus requested) as a series.

```dql
timeseries cpu_allocatable = min(dt.kubernetes.node.cpu_allocatable),
    requests_cpu = max(dt.kubernetes.container.requests_cpu),
    by:{dt.smartscape.k8s_cluster, dt.smartscape.k8s_node}
| fieldsAdd k8s_cluster_name = getNodeName(dt.smartscape.k8s_cluster),
    k8s_node_name = getNodeName(dt.smartscape.k8s_node)
| fieldsAdd result = cpu_allocatable[] - requests_cpu[]
| fieldsRemove cpu_allocatable, requests_cpu
```

- `a[] - b[]` is an iterative expression: element-wise per time slot, returning a new array. Arrays of different length yield `null`.

## Aggregate by a node attribute

Goal: average host CPU grouped by number of cores.

```dql
timeseries usage = avg(dt.host.cpu.usage, scalar: true), by:{dt.smartscape.host}
| fieldsAdd cores = getNodeField(dt.smartscape.host, "cores")
| summarize avg(usage), count_hosts = count(), by:{cores}
```

- [`getNodeField`](../functions/join-functions.md#getnodefield) reads a Smartscape node field by name; the field name is a string.

## Combine queries with append

Goal: idle, system, and user CPU of one host in one result.

```dql
timeseries idle = avg(dt.host.cpu.idle), by:{dt.smartscape.host},
    filter: dt.smartscape.host == toSmartscapeId("HOST-<id>")
| append [
    timeseries system = avg(dt.host.cpu.system), by:{dt.smartscape.host},
        filter: dt.smartscape.host == toSmartscapeId("HOST-<id>")
  ]
| append [
    timeseries user = avg(dt.host.cpu.user), by:{dt.smartscape.host},
        filter: dt.smartscape.host == toSmartscapeId("HOST-<id>")
  ]
```

- `append` adds records from each subquery; unlike multiple aggregations in one `timeseries`, the parts may use different `by:`/`filter:` arguments. Use it when no arithmetic across metrics is needed.

## Ratio with missing data

Goal: connection failure rate per host, treating missing resets/timeouts as 0.

```dql
timeseries new = sum(dt.process.network.sessions.new),
    reset = sum(dt.process.network.sessions.reset, default: 0),
    timeout = sum(dt.process.network.sessions.timeout, default: 0),
    by:{dt.smartscape.host}
| fieldsAdd result = 100 * (reset[] + timeout[]) / new[]
| fieldsAdd avg_result = arrayAvg(result)
| filter avg_result > 0
| sort avg_result desc
```

- `default: 0` fills empty slots so the element-wise arithmetic does not produce `null`.
- `nonempty: true` additionally returns a (default-filled) series when no data matches at all:

```dql
timeseries availability = sum(dt.host.availability, default: 0),
    nonempty: true,
    filter: availability.state == "up"
```

## Keep series missing in one column (union)

Goal: readiness-probe successes and failures for all hosts, including hosts with only one of them.

```dql
timeseries failure_count = sum(log.readiness_probe.failure_count, default: 0),
    success_count = sum(log.readiness_probe.success_count, default: 0),
    by:{dt.smartscape.host},
    union: true
```

- Default `union:false` behaves like an inner join between aggregation columns; `union:true` behaves like an outer join.

## Rate normalization

Goal: per-second failure rate for an endpoint.

```dql
timeseries sum(dt.service.request.failure_count, rate: 1s),
    filter: startsWith(endpoint.name, "/api/accounts")
```

- `rate` rescales each slot as `(value / interval) * rate`, so the result is independent of the chosen interval.

## Compare with last week (shift)

Goal: disk availability now vs. the same 24 hours one week ago.

```dql
timeseries avail = avg(dt.host.disk.avail), by:{dt.smartscape.host}, from: -24h
| append [
    timeseries avail.7d = avg(dt.host.disk.avail), by:{dt.smartscape.host}, from: -24h, shift: -7d
  ]
| filter startsWith(getNodeName(dt.smartscape.host), "prod-")
```

- `shift` queries an earlier window but maps its timestamps onto the original timeframe, so both series chart on the same axis.

## Percentiles

Goal: 90th percentile response time of an endpoint.

```dql
timeseries p90 = percentile(dt.service.request.response_time, 90),
    filter: startsWith(endpoint.name, "/api/accounts")
```

- Only `dt.service.request.response_time` and `dt.service.request.service_mesh.response_time` support `percentile` without `rollup`; other metrics need e.g. `percentile(dt.host.cpu.usage, 90, rollup: avg)`.
- Results are estimates (about 2.2% accuracy).

## Label series by threshold

Goal: flag under-used disks on hosts of one application.

```dql
timeseries avail = avg(dt.host.disk.avail, scalar: true),
    by:{dt.smartscape.disk, dt.smartscape.host},
    filter: startsWith(getNodeName(dt.smartscape.host), "my-app-")
| fieldsAdd disk_usage = if(avail > 450000000000, "underused", else: "optimal")
```

## Re-aggregate series by a derived dimension

Goal: Kubernetes CPU usage per `app.kubernetes.io/component` annotation.

```dql
timeseries cpu_usage = sum(dt.kubernetes.container.cpu_usage, rollup: max),
    by:{dt.smartscape.k8s_deployment}
| fieldsAdd annotations = getNodeField(dt.smartscape.k8s_deployment, "k8s.annotations")
| fieldsAdd component = annotations[`app.kubernetes.io/component`]
| summarize cpu_usage = sum(cpu_usage[]), by:{timeframe, interval, component}
```

- `summarize` with `sum(x[])` (also `min`, `max`, `avg`) aggregates arrays element-wise; grouping by `timeframe, interval` keeps the result chartable.
- `rollup` sets the time aggregation independently of the space aggregation (here: max within each slot, then sum across deployments).

## Common mistakes

- `percentile(dt.host.cpu.usage, 90)` -> add `rollup:` (only the two service response-time metrics work without it).
- `sort arrayAvg(x) desc` -> compute `fieldsAdd avg_x = arrayAvg(x)` first and sort by the field (`sort` takes field names).
- `sort x, direction:"descending"` -> `sort x desc`.
- Ratios returning nothing when the numerator has no data -> `default: 0` plus `nonempty: true`.
- `interval:` and `bins:` together -> they are mutually exclusive; the interval is also rounded to a well-known value.
- Missing series when combining columns -> `union: true`.
