# DQL data source commands

Use this file when starting a query: generating inline test data (`data`), inspecting a data object's schema (`describe`, `fieldsSnapshot`), reading Grail records (`fetch`), or loading lookup/resource files (`load`). For metric data use [`timeseries`](../commands/metric-commands.md#timeseries) and [`metrics`](../commands/metric-commands.md#metrics).

## Contents

- [Choosing a data source command](#choosing-a-data-source-command)
- [data](#data)
- [describe](#describe)
- [fetch](#fetch)
- [fieldsSnapshot](#fieldssnapshot)
- [load](#load)
- [Common mistakes](#common-mistakes)

## Choosing a data source command

| Goal | Use | Why |
|---|---|---|
| Build a small test dataset, reproduce an edge case | `data` | No storage access, no pipeline input needed |
| See the guaranteed (on-read schema) fields of a data object | `describe` | Returns known fields and their types only |
| See which fields actually occur and how often | `fieldsSnapshot` | Reports `relative_count` per field; no consumption; only `logs`, `spans`, `metrics`, `smartscape.nodes` |
| Query records (logs, spans, events, bizevents, ...) | `fetch` | The only way to read record data from Grail tables |
| Read an uploaded lookup table or a Dynatrace-provided file | `load` | Reads tabular files (e.g. `/lookups/...`, `/dt/...`) |
| Query metric data points | [`timeseries`](../commands/metric-commands.md#timeseries) | `fetch` is not used for metrics |
| List metric keys / dimensions | [`metrics`](../commands/metric-commands.md#metrics) or [metric metadata](../commands/metric-commands.md#retrieving-metrics-metadata) | Exploratory only |

All commands in this file are starting commands: they begin a query and take no pipeline input.

## data

Generates records at query runtime from record expressions or a JSON string. Intended for testing and documenting query behavior on a small dataset.

**Syntax**
```
data [ records ] [, json: json_string ]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| records | record expressions | optional* | – | Comma-separated list of `record(...)` expressions. |
| json | string | optional* | – | A single JSON object or a JSON array of objects. |

\* Either `records` or `json` must be specified.

**Returns:** one record per input record/JSON object. Records may be heterogeneous; fields missing from a record are `null` in the tabular result.

**Notes:**
- Use triple double quotes (`"""..."""`) for multiline JSON: newlines are preserved and inner quotes need no escaping.
- An empty `record()` yields a row where every column is `null`.

```dql
data record(a = "DQL", b = 1, c = 0),
     record(a = "Dynatrace Query Language", b = 2.9, e = "1"),
     record()
```

| a | b | c | e |
|---|---|---|---|
| `DQL` | `1` | `0` | null |
| `Dynatrace Query Language` | `2.9` | null | `1` |
| null | null | null | null |

```dql
data json:"""[
    { "amount": 1152, "accountId": 12 },
    { "amount": 709,  "accountId": 96 }
  ]"""
// -> 2 records with fields amount, accountId
```

## describe

Returns the on-read schema extraction definition of a data object: the known fields and their data types. Every record returned by `fetch` for that data object contains at least these fields.

**Syntax**
```
describe dataObject
```

**Returns:** records with `field` (string) and `data_types` (array of type names, e.g. `[string]`, `[timestamp]`, `[long]`).

**Notes:**
- **Known fields** are those in the on-read schema (returned by `describe`). **Unknown/dynamic fields** are any other ingested fields; their name and type are resolved at runtime when referenced in a query. `describe` does not list dynamic fields; use [`fieldsSnapshot`](#fieldssnapshot) for those (supported objects only).

```dql
describe bizevents
// -> dt.system.table [string], dt.system.environment [string], dt.system.bucket [string],
//    dt.system.segment_id [string], timestamp [timestamp], dt.system.sampling_ratio [long]
```

## fetch

Loads records from the specified data object (for example `logs`, `spans`, `bizevents`, `security.events`, `user.sessions`, `user.events`).

**Syntax**
```
fetch dataObject [, bucket: bucket, …] [, from] [, to] [, timeframe] [, samplingRatio] [, scanLimitGBytes]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| dataObject | data object | yes | – | The table to read, e.g. `logs`. |
| bucket | string literal or list of string literals (`{...}`); `*` wildcards allowed | optional | – | Restricts the read to the named buckets. |
| from | duration literal (relative to now) | optional | query/UI timeframe | Start of the timeframe. |
| to | duration literal (relative to now) | optional | query/UI timeframe | End of the timeframe. |
| timeframe | string, e.g. `"start/end"` ISO-8601 | optional | query/UI timeframe | Absolute timeframe. |
| samplingRatio | number (fixed set, see below) | optional | `1` (no sampling) | Read `1/samplingRatio` of raw records. |
| scanLimitGBytes | number | optional | `500` (GB) | Max uncompressed data read by the `fetch` stage; `-1` = no limit. |

Types for `from`/`to`/`timeframe` are not tabulated on the `fetch` page; the doc shows duration literals for `from`/`to` and an interval string for `timeframe`. The same-named parameters of [`metrics`](../commands/metric-commands.md#metrics) are documented as accepting `timestamp`, `duration`, or `string`.

**Timeframe**
- Without `from`/`to`/`timeframe`, the timeframe comes from the caller (UI timeframe selector: Presets, Custom, Recent; or the API request).
- Any duration literal valid for the [duration data type](../data-types.md) works in `from:`/`to:` (e.g. `-24h`, `-2h`, `-7d`).

```dql
fetch logs, from: -24h, to: -2h
```
```dql
fetch logs, timeframe: "2021-10-20T00:00:00Z/2021-10-28T12:00:00Z"
```

**Bucket filter**
- Accepts one string literal or a list of string literals; patterns with `*` are supported.
- Always restrict to the relevant buckets to improve performance.

```dql
fetch logs, bucket:{"default_logs", "logs_365_*"}
```

**Sampling (`samplingRatio`)**

| Data object | Allowed values |
|---|---|
| `logs`, `spans` | `1` (default, no sampling), `10`, `100`, `1000`, `10000`, `100000` |
| `user.sessions`, `user.events` | `1` (default, no sampling), `10`, `100`, `1000`, `10000` |

- Sampling is only documented for the data objects above.
- Returns roughly `1/<samplingRatio>` of the raw records ("vertical" sampling: whole records are selected).
- The ratio used is reported per record in the hidden field `dt.system.sampling_ratio`; select it explicitly (e.g. with `fields`) to see it.
- Sampling is applied at ingest time, so the same `samplingRatio` returns the same records on repeated queries.
- All later commands operate on the sample, so aggregates are estimates: multiply counts by the ratio. Rare records (e.g. a single `ERROR` among millions of `INFO` logs) are likely to be missing entirely; results can differ widely between ratios.

```dql
fetch logs, from: -7d, samplingRatio: 100
| summarize c = countIf(loglevel == "ERROR") * takeAny(dt.system.sampling_ratio)
```
```dql
fetch spans, from: -24h, samplingRatio: 100
| summarize c = count() * takeAny(dt.system.sampling_ratio), by: { span.kind }
```

**Read data limit (`scanLimitGBytes`)**
- Caps the uncompressed data read by `fetch`. Default `500` GB unless specified otherwise; `-1` scans all data in the query timeframe.

**Notes:**
- Result record count: when no [`limit`](../commands/ordering-commands.md#limit) is given, 1000 records are returned by default (the limit is appended as the last line of the query).
- Permissions: you need bucket and table permissions for the data object.
- Archived data in your own object storage (Preview) is not read with `fetch`; it is queried via external datastores — see [external data commands](../commands/external-data-commands.md).

```dql
fetch logs
```

## fieldsSnapshot

Returns a snapshot of the fields present in a data object's records, with the percentage of records containing each field (`relative_count`). Built from periodically collected data, so newly ingested fields may appear with a delay.

**Syntax**
```
fieldsSnapshot dataObject [, bucket: {bucket, ...}] [, by: {field, ...}]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| dataObject | data object | yes | – | One of `logs`, `spans`, `metrics`, `smartscape.nodes`. |
| bucket | string (bucket name or pattern); single, list, `*` wildcards | optional | – | Limits the snapshot to the given buckets. |
| by | field identifier(s) | optional | none (aggregated over everything) | Split by `dt.system.bucket`, `data_type`, or both. For `smartscape.nodes`, `node.type` can be used instead of `dt.system.bucket`. For `metrics`, `metric.key` is additionally supported. Omitted dimensions are aggregated. |

**Returns:** records with `field` (field name) and `relative_count` (percentage `[0.0, 100.0]` of records in the scope containing the field), plus one column per `by` dimension: `dt.system.bucket`, `data_type`, `node.type`, `metric.key`.

**Notes:**
- With `by:{dt.system.bucket, data_type}`, `relative_count` is the share of records in that bucket where the field has that exact type (e.g. `content` / `default_logs` / `string` / `97.5`).
- Does not scan raw data, so it produces no query consumption.
- Requires `read` access to at least one bucket of the data object; output is filtered to permitted buckets.

```dql
fieldsSnapshot logs, by:{dt.system.bucket}
| filter relative_count < 10
| sort relative_count asc
```

## load

Loads data from a tabular resource file, typically lookup data stored in Grail.

**Syntax**
```
load tabularFile [, offset]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| tabularFile | string | yes | – | Path of the tabular file, e.g. `"/lookups/pricelist"`. |
| offset | long | optional | not documented | Number of records to skip. |

**Notes:**
- User-uploaded lookup files must live under `/lookups` (e.g. `/lookups/my_team/allow_list`). Paths: only `a-zA-Z0-9`, `-`, `_`, `.`, `/`; start with `/`; end with an alphanumeric; at least two `/`; at least one alphanumeric between consecutive `/`.
- The `/dt/` prefix is reserved for read-only files provisioned by Dynatrace (e.g. `/dt/platform/metrics.metadata`, see [metric metadata](../commands/metric-commands.md#retrieving-metrics-metadata)); you can `load` them but not modify them.
- Reading requires the `storage:files:read` permission (can be restricted by path prefix).
- Lookup storage limits: 10,000 files per environment, 100 MB per file, 128 fields per file.
- Combine with [`lookup`](../commands/correlation-and-join-commands.md#lookup) or [`join`](../commands/correlation-and-join-commands.md#join) to enrich records.

```dql
load "/lookups/pricelist"
```
```dql
fetch bizevents
| lookup [ load "/lookups/pricelist" ],
    sourceField: product.id,
    lookupField: product.id
```

## Common mistakes

- `fetch logs, samplingRatio: 50` -> only `1, 10, 100, 1000, 10000, 100000` (logs/spans) or up to `10000` (`user.sessions`/`user.events`) are allowed.
- `fetch bizevents, samplingRatio: 100` -> sampling is documented only for `logs`, `spans`, `user.sessions`, `user.events`.
- Counting on sampled data without scaling -> multiply by `takeAny(dt.system.sampling_ratio)`; do not use sampling to find rare events.
- Expecting `dt.system.sampling_ratio` in the default output -> it is hidden; select it with `fields`.
- Unbounded `fetch logs` over long ranges -> add `bucket:` and a tight `from:`/`timeframe:`; raise `scanLimitGBytes` (or `-1`) only deliberately.
- Assuming `fetch` returns all matching records -> the default result is 1000 records unless you add `limit`.
- `fetch metrics` / `fetch` for metric values -> use [`timeseries`](../commands/metric-commands.md#timeseries).
- `fieldsSnapshot bizevents` -> only `logs`, `spans`, `metrics`, `smartscape.nodes` are supported; use `describe` for others.
- Relying on `describe` to list every field -> it lists only the on-read schema; dynamic fields are not included.
- `load "lookups/pricelist"` or `load "/pricelist"` -> paths start with `/` and uploaded lookups live under `/lookups/`.
- `data` with neither records nor `json:` -> one of them is required.
