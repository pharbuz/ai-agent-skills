# DQL external data commands

Use this file when you list or read data that lives in an external datastore (currently AWS S3 buckets) directly from DQL, without ingesting it into Grail: `previewExternalList`, `previewExternalParse`, and the `cloud://` URI pattern syntax.

**Status: Preview.** Available only to environments enrolled in the "Query and import archived data with DQL" preview. Command names, syntax and parameters may change before general availability; don't rely on them in production pipelines or automation.

**Cost note:** at general availability consumption is metered per query on scanned data volume, including list and load operations. During the preview, queries can still consume existing rate-card items when they include Grail data.

## Contents

- [Prerequisites](#prerequisites)
- [previewExternalList](#previewexternallist)
- [previewExternalParse](#previewexternalparse)
- [URI patterns](#uri-patterns)
- [Common mistakes](#common-mistakes)

## Prerequisites

- An administrator must create an external datastore (type `AWS S3`, the only supported type) and a connection to AWS. Datastore names are 3–100 characters, start with a letter, and contain only lowercase alphanumerics, `_` or `-`; the name is used in `cloud://<storeName>/...` and can't be changed.
- No user has access by default. Required IAM permissions, scoped by `storage:store-name` (wildcards allowed):
  - `storage:external-data:list` for `previewExternalList`
  - `storage:external-data:load` for `previewExternalParse`
- List the datastores you can access:

```dql
fetch dt.system.external_datastores
```

If a datastore is missing from this list, check that `storage:external-data:list` or `storage:external-data:load` is granted.

## previewExternalList

Starting command that lists objects (files/blobs) or directories in an external datastore matching a URI pattern, with metadata (size, last-modified time, path time).

**Warning:** listing can be slow and expensive if the pattern makes the remote system scan many objects. Narrow the pattern (time tokens, captures), set `scanLimitGBytes`, and cap returned records with [`limit`](../commands/ordering-commands.md#limit).

**Syntax**
```
previewExternalList uri [, mode:] [, includeObjects:] [, includeDirectories:] [, timezone:] [, locale:] [, ignoreErrors:] [, scanLimitGBytes:]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| uri | string | yes | — | `cloud://storeName/pattern` — datastore name plus [URI pattern](#uri-patterns). |
| mode | string | no | `"flat"` | `"flat"`: all matching objects. `"browse"`: group by common prefix ("directories"). |
| includeObjects | boolean | no | `true` | Include matching objects. |
| includeDirectories | boolean | no | `false` | Include directory entries (common prefixes formed by `/`). |
| timezone | string | no | not documented | Timezone for evaluating time tokens in `uri`. |
| locale | string | no | not documented | Locale for evaluating time tokens in `uri`. |
| ignoreErrors | boolean | no | `false` | Continue on IO errors such as "file not found" or "access denied". |
| scanLimitGBytes | long | no | not documented | Maximum data processed by the listing; a partial result is returned when exceeded. |

**Notes:**
- `mode` is mutually exclusive with `includeObjects`/`includeDirectories`. `mode:"flat"` = `includeObjects:true, includeDirectories:false`; `mode:"browse"` = `includeObjects:true, includeDirectories:true`.
- With `mode:"browse"`, everything up to and including the last `/` must be literal (no wildcards); `*`, `**`, `?` are allowed only in the final segment.

**Returns:** one record per listed object or directory:

| Field | Meaning |
|---|---|
| `uri` | Path to the object. |
| `file_name` | Part of the path after the last `/`. |
| `offset` | Start offset in bytes for parsing; `0` = whole object. |
| `length` | Number of bytes to parse; object size = whole object. |
| `last_modified` | Last-modified timestamp. |
| `path_time` | Timestamp built from the time tokens in `uri`. |
| `etag` | Internal; don't modify. |
| `is_object` | `true` for objects, `false` otherwise. |
| `compression` | Compression algorithm (see [compression formats](#previewexternalparse)); can be set to override detection. |
| named captures | One field per named capture in the URI pattern, e.g. `{region:*}` -> `region`. |

```dql
// explore the top level
previewExternalList "cloud://my-datastore/*", mode:"browse"
```

```dql
// everything below a prefix, any depth
previewExternalList "cloud://my-datastore/events/**"
```

```dql
previewExternalList "cloud://my-datastore/logs/<yyyyMMdd>_<HHmmss>.<SSS>*"
| filter path_time > now()-24h
```

```dql
previewExternalList "cloud://my-datastore/logs/<yyyy>/<MM>/<dd>/<HH>/*"
| filter path_time >= timestamp(2026,5,18,0,0,0) and path_time < timestamp(2026,5,18,4,0,0)
```

## previewExternalParse

Downloads the objects listed by `previewExternalList` and parses their content as UTF-8 text with a DPL pattern, emitting one record per pattern match (like [`parseAll`](../functions/string-functions.md#parseall)).

**Syntax**
```
previewExternalParse pattern [, skipRecords:] [, autoExtract:] [, scanLimitGBytes:]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| pattern | string (DPL pattern) | yes | — | DPL pattern that extracts the records. |
| skipRecords | long | no | `0` | Initial records to discard (e.g. CSV header rows). Maximum `10`. |
| autoExtract | boolean | no | `false` | If the pattern yields a single record-type field, promote its nested fields to top level. Colliding names are discarded; existing fields are not overwritten (as with [`jsonExtract`](../commands/extraction-and-parsing-commands.md#jsonextract)). |
| scanLimitGBytes | long | no | not documented | Maximum uncompressed data processed; a partial result is returned when exceeded. |

**Returns:** a stream of parsed records. The listing fields are carried over with a `dt.` prefix: `dt.uri`, `dt.file_name`, `dt.offset`, `dt.length`, `dt.last_modified`, `dt.path_time`, `dt.etag`, `dt.is_object`, `dt.compression`, and named path captures (e.g. `dt.region`). Fields from the DPL pattern are top-level.

**Notes:**
- Text formats only (JSON, CSV, plain logs). Binary formats such as Parquet or Avro are not supported.
- Character set: input is always read as UTF-8; other charsets are not configurable.
- Compression: detected from the file extension; otherwise set the `compression` field in the input stream. Only streaming formats are supported; archives (`zip`, `7z`, `rar`, `tar`, `tgz`/`tar.gz`) are not.

| `compression` value | Algorithm | Extension |
|---|---|---|
| `gz` | Gzip | `.gz` |
| `bz2` | Bzip2 | `.bz2` |
| `lz4` | LZ4 | `.lz4` |
| `zz` | zlib | `.zz` |
| `xz` | XZ | `.xz` |
| `zstd` | Zstandard | `.zst` |
| `deflate` | DEFLATE | `.deflate` |
| `deflate64` | DEFLATE64 | `.deflate64` |
| `none` | no compression (overrides extension detection) | — |

```dql
// inspect raw content (first 256 KB into field raw)
previewExternalList "cloud://my-datastore/path/to/file.log"
| previewExternalParse "DATA{0,256000}:raw"
```

```dql
// one record per line, then search
previewExternalList "cloud://my-datastore/logs/2026/05/*"
| previewExternalParse "LD:line"
| filter matchesPhrase(line, "ERROR")
| limit 100
```

```dql
// compressed JSON files forwarded via OpenPipeline
previewExternalList "cloud://forwarded-data/logs/<yyyyMMdd>_<HHmmss>.<SSS>*.json.gz"
| previewExternalParse "JSON:json", autoExtract:true
```

```dql
// path captures become dt.<name> after parsing
previewExternalList "cloud://my-datastore/AWSLogs/{account_id:*}/logs/{region:*}/<yyyy>/<MM>/<dd>/*"
| previewExternalParse "LD:line"
| summarize records = count(), by: {dt.account_id, dt.region}
```

For DPL pattern syntax see the [DPL matcher primer](../commands/extraction-and-parsing-commands.md#dpl-matcher-primer) and the separate **dynatrace-dpl** skill.

## URI patterns

The path after `cloud://storeName/` may contain wildcards, named captures/alternations and time tokens:

```
cloud://my-datastore/logs/<yyyy>/<MM>/<dd>/{app:'payment-api'|'auth-service'}/*.log{'.gz'|''}
```

`<yyyy>/<MM>/<dd>` builds `path_time` (and narrows listing to the query time range), `{app:...}` captures one of two values into column `app`, `*` matches within one segment, `{'.gz'|''}` is an anonymous optional alternation (no column).

Every character matches itself except `*`, `?`, `{`, `}`, `<`, `>`. To match one literally, wrap it in a single-branch capture, e.g. `{'*'}`.

**Glob wildcards**

| Wildcard | Matches | Example |
|---|---|---|
| `*` | Any characters except `/`, within one segment | `logs/auth/2015/*.log` |
| `**` (whole segment `/**/`) | Zero or more complete segments | `logs/**/error.log` matches `logs/error.log`, `logs/a/b/error.log` |
| `**` (embedded) | Any characters including `/` | `service-**-prod/data.parquet` |
| `?` | One character except `/` | `logs/auth/2016/010?.srv01.v1.log` |

- `***` (three or more `*`) is a parse error; `**` inside `{...}` is a parse error.
- **Warning:** `**` disables prefix optimization from that point: everything under the preceding prefix is listed recursively. Use it only on subtrees with fewer than roughly 100,000 objects; prefer time tokens or captures.

**Named captures and alternation**

| Form | Meaning | Example |
|---|---|---|
| `{name:*}` | Capture one segment into field `name` | `{app:*}.log` captures `checkout` from `checkout.log` |
| `{name:a\|b\|c}` | Match one of the values and capture it | `{logtype:access\|error\|debug}` matches `error`, not `info` |
| `{name:000..255}` | Numeric range, zero-padded to the start value's width; unpadded if start has no leading zeros | `{shard:000..255}` matches `042` not `42`; `{shard:0..100}` matches `42` not `042` |
| `{a\|b}` (no name) | Match without creating a field | `{access\|error}` |

- Capture names must match `[_a-zA-Z][_a-zA-Z0-9.]*`; otherwise quote with backticks: ``{`log-group`:*}``.
- Unquoted alternation values may contain only letters, digits, `_`, `.`, `*`, `?`; anything else (e.g. `-`) must be in single quotes. Inside quotes `*`/`?` are literal. Quoted and unquoted parts can be mixed: `{region:'us-'????'-'?}` matches `us-east-1`, `us-west-2`, not `eu-west-1`.
- Optional value: add `''`, e.g. `{compress:'.gz'|'.zst'|''}`. A path segment can't consist only of optional alternatives; it must always match at least one character (pair it with a literal such as `.log`).

**Time tokens** (extract into `path_time`)

| Token | Meaning | Token | Meaning |
|---|---|---|---|
| `<y>` | Year, 1–4 digits | `<yyyy>` | 4-digit year |
| `<yy>` | 2-digit year, read as `20yy` | `<M>` / `<MM>` | Month 1–12 / 01–12 |
| `<d>` / `<dd>` | Day of month 1–31 / 01–31 | `<D>` / `<DDD>` | Day of year 1–366 / 001–366 |
| `<H>` / `<HH>` | Hour 0–23 / 00–23 | `<m>` / `<mm>` | Minute 0–59 / 00–59 |
| `<s>` / `<ss>` | Second 0–59 / 00–59 | `<S>` / `<SSS>` | Millisecond 0–999 / 000–999 |

- Single letter = variable width; repeated letters = fixed width, zero-padded.
- Several tokens can share one placeholder with separators `-`, `_`, `.`, `:` (`<yyyy-MM-dd>`); fixed-width tokens can be packed without separator (`<yyyyMMdd>`), variable-width ones can't.
- Each calendar field may appear only once per pattern (e.g. `<yyyy>` plus `<yy>` is a parse error). Missing fields default to their minimum (year 1970, month 1, day 1, time 0).
- The `timezone` parameter of `previewExternalList` is used to convert the parsed time.

**Performance**
- When time tokens or captures resolve to concrete values (e.g. via the query timeframe or filters), listing is narrowed to matching prefixes, up to about 1,000 prefixes; wider alternations or ranges (e.g. `{0..100000}`) fall back to listing the coarser prefix.
- Avoid several wildcards in one segment (e.g. `*-*-*-*`): matching is greedy with backtracking and cost grows per `*`.
- Storage layout guidance: time-based prefixes ordered coarse to fine (year/month/day/hour); files of roughly single-digit MB up to about 1 GB (8–16 MB works well); avoid many files below ~1 MB and very large files that span wide time ranges; compress files.

## Common mistakes

- `previewExternalList "s3://bucket/..."` -> use `cloud://<datastoreName>/...` with the datastore name, not the bucket name.
- `previewExternalParse` without a preceding `previewExternalList` -> it parses the objects listed upstream.
- Filtering parsed output on `file_name` or `region` -> after parsing these fields are `dt.file_name`, `dt.region`.
- Unbounded `**` over a large bucket -> use time tokens/captures, `scanLimitGBytes`, and `limit`.
- `mode:"browse"` with wildcards in a middle segment -> only the last segment may contain wildcards.
- `mode:"browse", includeDirectories:false` -> `mode` can't be combined with `includeObjects`/`includeDirectories`.
- Reading Parquet/Avro or `.zip`/`.tar.gz` files -> only text formats and streaming compression are supported.
- `skipRecords: 20` -> maximum is `10`.
- Capture values with `-` unquoted (`{app:payment-api}`) -> quote: `{app:'payment-api'}`.
- `<yyyy>` and `<yy>` in the same pattern -> each calendar field only once.
