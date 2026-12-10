# DQL best practices

Use this file when writing, reviewing, or optimizing a DQL query for speed and scanned-data volume (and therefore cost). Every practice below is documented by Dynatrace; the reasoning explains why it helps.

## Contents

- [Quick checklist](#quick-checklist)
- [Narrow the query time range](#narrow-the-query-time-range)
- [Use sampling](#use-sampling)
- [Limit the scanned data volume](#limit-the-scanned-data-volume)
- [Filter on buckets](#filter-on-buckets)
- [Recommended order of commands](#recommended-order-of-commands)
- [Place sort at the end](#place-sort-at-the-end)
- [Use string comparisons with care](#use-string-comparisons-with-care)
- [Field names to avoid or use in backticks](#field-names-to-avoid-or-use-in-backticks)
- [Common mistakes](#common-mistakes)

## Quick checklist

| # | Practice | Why |
|---|---|---|
| 1 | Shortest timeframe that answers the question (`from:`, `to:`, `timeframe:`) | Less data to read on the same data set |
| 2 | `bucket:` filter on `fetch` | Skips irrelevant buckets entirely |
| 3 | `samplingRatio:` for approximate answers on high-volume data | Reads only `1/samplingRatio` of records |
| 4 | `scanLimitGBytes:` to cap reads | Stops the scan after a set volume |
| 5 | Filter first (`filter`, `search`), directly on fields, inclusive, no transformations | Fewer records reach later stages |
| 6 | Select fields early (`fields`, `fieldsKeep`, `fieldsRemove`) | Less data per record |
| 7 | Then process (`fieldsAdd`, `parse`, `append`), then aggregate (`summarize`, `makeTimeseries`) | Expensive work runs on the reduced set |
| 8 | `sort` (and a final `limit`) at the end | Sorting early slows the rest of the pipeline |
| 9 | `==`/`!=` for known values, `~` only for partial/unknown values | Exact comparisons are the precise choice when the value is known |
| 10 | Backtick reserved words used as field names | Avoids silently wrong semantics |

## Narrow the query time range

On identical data sets, a shorter analysis window performs better. Set the timeframe with the UI selector or directly in `fetch`. Without any timeframe, the UI/API timeframe applies (default 2 hours, see [dql-reference.md](dql-reference.md#timeframes)).

```dql
fetch bizevents, from:-10m
```

Aligned windows are also possible, for example `from:-1d@d` (start of yesterday).

## Use sampling

Grail samples data on write, and `fetch` can select one of these sample partitions with `samplingRatio`. The query returns roughly `1/<samplingRatio>` of the raw records.

Allowed `samplingRatio` values:

| Data object | Allowed values | Default |
|---|---|---|
| `logs`, `spans` | `1`, `10`, `100`, `1000`, `10000`, `100000` | `1` (no sampling) |
| `user.sessions`, `user.events` | `1`, `10`, `100`, `1000`, `10000` | `1` (no sampling) |

**Note:** the best-practices page lists only `1`, `10`, `100`, `1000`, `10000` without distinguishing data objects; the `fetch` command reference adds `100000` for `logs` and `spans`. The command reference is the more specific source. Sampling is documented for `logs`, `spans`, `user.sessions`, and `user.events`; support for other data objects is not documented.

How sampling behaves:

- The ratio applied is reported per record in the hidden field `dt.system.sampling_ratio`; select it explicitly to see it.
- Because sampling happens at ingest, the same ratio returns the same records on repeated queries.
- All later commands run on the sample, so aggregates are approximations. Scale counts back up by the ratio.
- Higher ratios are more likely to miss rare records. A single `ERROR` among millions of `INFO` logs will very likely vanish from a sampled result, so do not sample when hunting for rare events.

Approximate span counts per function (manual scale factor):

```dql
fetch spans, samplingRatio:100
| summarize c=count(), by: { span.kind, code.namespace, code.function }
| fieldsAdd c = c*100
```

Scale with the reported ratio instead of a hard-coded factor:

```dql
fetch logs, from: -7d, samplingRatio: 100
| summarize c = countIf(loglevel == "ERROR") * takeAny(dt.system.sampling_ratio)
```

## Limit the scanned data volume

`scanLimitGBytes` caps the amount of uncompressed data the `fetch` stage reads. Processing stops once the limit is reached.

- Default: `500` GB unless specified otherwise.
- `-1`: no limit; all data in the query timeframe is analyzed.

```dql
fetch logs, scanLimitGBytes:100
```

**Warning:** a capped scan can return a partial result; treat counts from a capped query accordingly.

## Filter on buckets

Restricting `fetch` to the relevant Grail buckets avoids reading unrelated data. Dynatrace recommends always limiting the query to the relevant buckets. `bucket:` takes one or more string literals and supports `*` wildcards.

```dql
fetch logs, bucket:{"default_logs", "logs_365_*"}
```

Use `fieldsSnapshot logs, by:{dt.system.bucket}` or `summarize count(), by:{dt.system.bucket}` to find out which buckets hold the data you need.

## Recommended order of commands

1. **Reduce records first** with `filter` or `search`.
   - Filter directly on the field instead of transforming it first. Prefer `| filter k8s.namespace.name ~ "astro*"` over `| filter matchesValue(lower(k8s.namespace.name), "astro*")`.
   - For text search, match words or phrases: `| filter content ~ "refused"`.
   - Prefer inclusive filters; avoid negations such as `| filter not k8s.namespace.name ~ "astro*"`.
   - Do not use `join` or `lookup` just to filter; filter on fields that were enriched at ingest instead.
2. **Reduce fields early** with `fields`, `fieldsKeep`, or `fieldsRemove`.
3. **Process** the reduced data set, typically with non-transformative commands such as `fieldsAdd`, `parse`, `append`.
4. **Aggregate** with `summarize` for a table or `makeTimeseries` for a time chart. Do not put `limit` before the aggregation unless intended — it truncates the input and produces wrong aggregates.

Blueprint applying all of the above:

```dql
fetch logs, bucket:{"astroshop_log_*"}, from:-1d@d, samplingRatio:10
| filter loglevel=="ERROR" and k8s.namespace.name ~ "astroshop"
| filter content ~ "error"
| summarize c=count(), by:pod.name
| sort c desc
| limit 5
```

A command can appear more than once while keeping the order. Here a second `filter` runs on fields produced by `parse`, and `summarize` and `sort` stay at the end:

```dql
fetch logs, bucket:{"astroshop_log_*"}, from:-1d@d, samplingRatio:10
| filter loglevel == "ERROR" and k8s.namespace.name ~ "astroshop"
| parse content, "ipaddr:ip ld ' POST ' ld:action ' HTTP/1.1 ' long:status ld"
| filter action == "/cart" or action == "/cart/checkout"
| summarize count = count(), by:{ ip, log.source }
| sort count desc
```

## Place sort at the end

Sorting immediately after `fetch` and then continuing the pipeline reduces performance. Sort as the last step (followed only by `limit` if needed).

Avoid:

```dql
fetch logs
| sort timestamp desc
| filter content ~ "error"
```

Prefer:

```dql
fetch logs
| filter content ~ "error"
| sort timestamp desc
```

## Use string comparisons with care

- Use `==` or `!=` when the exact field value is known.
- Use `~` only when the value is partly known or unknown. `~` is a case-insensitive token search with optional `*` wildcards (details in [operators.md](operators.md)).

```dql
fetch logs
| filter k8s.container.name == "coredns"
```

```dql
fetch logs
| filter k8s.container.name ~ "core*"
```

**Note:** `==`/`!=` return `null` when either side is `null`, so `filter x != "value"` drops records where `x` is missing. Use `isTrueOrNull(x != "value")` if those records must be kept.

## Field names to avoid or use in backticks

Do not use these eight reserved keywords as field names or dimensions: `true`, `false`, `null`, `mod`, `and`, `or`, `xor`, `not`. If the data already has such a field, wrap the name in backticks.

```dql
...
| fields x = true // creates a boolean field that is always true
```

```dql
...
| fields x = `true` // accesses the custom dimension named 'true'
```

```dql
...
| sort not desc // sorts by the negated boolean value of a field named desc
```

```dql
...
| sort `not` desc // sorts descending by the field named not
```

General backtick rules (special characters, leading digits, escaping) are in [dql-reference.md](dql-reference.md#field-naming-rules).

## Common mistakes

- `samplingRatio:5` or `samplingRatio:50` → only `1`, `10`, `100`, `1000`, `10000` (plus `100000` for `logs`/`spans`) are valid.
- Sampling when searching for rare errors → sample only for approximate aggregates; rare records can disappear.
- Forgetting to scale a sampled count → multiply by the ratio, e.g. `count() * takeAny(dt.system.sampling_ratio)`.
- Assuming the scan is unlimited → default `scanLimitGBytes` is 500 GB; use `-1` to remove the limit deliberately.
- `fetch logs | sort timestamp desc | filter ...` → filter first, sort last.
- `... | limit 100 | summarize count()` → `limit` before aggregation gives wrong totals; aggregate first, limit after.
- `filter matchesValue(lower(field), "x*")` → `filter field ~ "x*"` (no transformation on the filtered field).
- `filter not field ~ "x*"` as the main filter → prefer an inclusive condition.
- `join`/`lookup` used only to restrict records → filter on an enriched field instead.
- `filter field ~ "exactvalue"` when the value is known → `filter field == "exactvalue"`.
- A field named `true`/`not`/... referenced without backticks → `` `true` ``, `` `not` ``.
- Querying without a `bucket:` filter when the data lives in known buckets → add `bucket:{...}`.
