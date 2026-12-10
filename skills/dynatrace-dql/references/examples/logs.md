# Log query patterns

Use this file when you write DQL against `logs`: narrowing the scan, extracting values from `content` with `parse`, aggregating parsed values, and charting log volume.

**Environment-dependent:** `log.source` paths, `dt.process.name` values, `dt.entity.*` IDs, `loglevel` values, and every string searched for inside `content` (`haproxy`, `HTTP_STATUS`, `AddItemAsync`, JSON keys such as `eventType`) depend on what your applications log. IDs below are placeholders (`PROCESS_GROUP-<id>`, `HOST-<id>`).

## Contents

- [Narrow the scan before parsing](#narrow-the-scan-before-parsing)
- [HTTP status code distribution from proxy logs](#http-status-code-distribution-from-proxy-logs)
- [Average quantity per product from application logs](#average-quantity-per-product-from-application-logs)
- [Audit log: who changed what](#audit-log-who-changed-what)
- [Error logs over time](#error-logs-over-time)
- [Estimate counts with sampling](#estimate-counts-with-sampling)
- [Common mistakes](#common-mistakes)

## Narrow the scan before parsing

Goal: find the logs of one component as cheaply as possible.

```dql
// Full-text scan over every record in the timeframe: works, but expensive
fetch logs
| filter contains(content, "haproxy")
```

```dql
// Cheaper: filter on a known entity first
fetch logs
| filter dt.entity.process_group == "PROCESS_GROUP-<id>"
```

- Filter on a specific attribute (entity, `log.source`, `dt.process.name`) rather than searching the whole `content` text; see [dql-best-practices.md](../dql-best-practices.md).
- Also restrict the timeframe (`from:`) and buckets (`bucket:`) on [`fetch`](../commands/data-source-commands.md#fetch) where possible.

## HTTP status code distribution from proxy logs

Goal: count client and server errors per HTTP status code from HAProxy lines such as `... HTTP_STATUS 404 138 ...`.

```dql
fetch logs
| filter dt.entity.process_group == "PROCESS_GROUP-<id>"
| parse content, "LD 'HTTP_STATUS ' INT:httpstatus"
| filter httpstatus >= 400
| summarize count(), by:{httpstatus}
```

- DPL pattern: `LD` skips any line data, `'HTTP_STATUS '` is a literal (note the trailing space), `INT:httpstatus` exports an integer field.
- Because `httpstatus` is parsed as an integer, the numeric comparison `>= 400` works without casting.

## Average quantity per product from application logs

Goal: from cart-service lines like `AddItemAsync called with userId=..., productId=1ZYFJ3GM2N, quantity=5`, find the five products with the highest average quantity added.

```dql
fetch logs, from:now()-3h
| filter dt.process.name == "cartservice cartservice-*"
| filter contains(content, "AddItemAsync")
| parse content, "LD 'userId=' LD:userId ', productId=' LD:productId ', quantity=' INT:productQuantity"
| summarize averageProductQuantity = avg(productQuantity), by:{productId}
| sort averageProductQuantity desc
| limit 5
```

- `==` is an exact comparison: the `*` in `"cartservice cartservice-*"` is part of the literal process group name, not a wildcard. For whole-value wildcard matching use `matchesValue(dt.process.name, "cartservice*")` or `startsWith`.
- Each `LD:name` stops at the following literal (`', productId='`), so literals act as delimiters.
- Swap `avg` for `sum` to get total quantity per product.

## Audit log: who changed what

Goal: from change-log lines of the form `2022-07-15 09:08:00 UTC {"eventType":"UPDATE","tenantId":"abc","userId":"..."}`, count create/update/delete actions per tenant and user.

```dql
fetch logs, from:now()-5m
| filter endsWith(log.source, "change.log")
| parse content, "TIMESTAMP('yyyy-MM-dd HH:mm:ss'):ts LD JSON:settings"
| fieldsAdd type = settings[eventType], tenant = settings[tenantId], user = settings[userId]
| fieldsRemove settings
| summarize {countIf(type == "CREATE"), countIf(type == "UPDATE"), countIf(type == "DELETE")},
    by:{tenant, user}
```

- The DPL pattern parses a leading timestamp, skips text with `LD`, then parses the JSON body into the record `settings`; keys are read with `settings[eventType]`.
- To list only updates and deletions instead, replace the `summarize` with `| filter in(type, array("UPDATE", "DELETE"))`.
- Add `| limit 1` right after `fetch` while developing the parse pattern to test it on a single record.

## Error logs over time

Goal: chart the number of error logs of one host.

```dql
fetch logs
| filter dt.entity.host == "HOST-<id>" and loglevel == "ERROR"
| makeTimeseries count = count(default: 0), interval: 30m, nonempty: true
```

- [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries) turns records into a time series; `default: 0` fills empty slots with `0` instead of `null`.
- `nonempty: true` returns a zero-filled series instead of no records when nothing matches.
- Add `by:{dt.entity.host}` or `by:{loglevel}` to split the series.

## Estimate counts with sampling

Goal: quickly estimate how many ERROR logs occurred over the last 7 days.

```dql
fetch logs, from: -7d, samplingRatio: 100
| summarize c = countIf(loglevel == "ERROR") * takeAny(dt.system.sampling_ratio)
```

- `samplingRatio` for `logs` accepts 1, 10, 100, 1000, 10000, 100000; results are approximate.
- Multiply by the hidden field `dt.system.sampling_ratio` to extrapolate. Rare records can disappear entirely at high ratios, so do not use sampling to prove absence.

## Common mistakes

- `filter dt.process.name == "svc-*"` expecting a wildcard -> `filter matchesValue(dt.process.name, "svc-*")` or `startsWith(dt.process.name, "svc-")` (`~` matches tokens, not the whole value).
- Filtering the parsed set to `UPDATE`/`DELETE` and then counting `CREATE` -> the `CREATE` count is always 0; filter only what the aggregation does not need.
- Full-text `contains(content, ...)` over all logs -> filter on entity, source, or bucket first and keep the timeframe short.
- `sort field, direction:"descending"` -> `sort field desc` (only `asc`/`desc` are documented).
- Comparing parsed strings numerically -> export numbers with a numeric DPL matcher such as `INT` or cast with `toLong`/`toDouble`.
