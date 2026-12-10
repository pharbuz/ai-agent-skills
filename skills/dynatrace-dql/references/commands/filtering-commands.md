# DQL filter and search commands

Use this file when reducing records: removing duplicates (`dedup`), keeping or dropping records by a boolean condition (`filter`, `filterOut`), or doing case-insensitive, token-based keyword search across fields (`search`).

## Contents

- [Choosing between filter, filterOut, search, and dedup](#choosing-between-filter-filterout-search-and-dedup)
- [dedup](#dedup)
- [filter](#filter)
- [filterOut](#filterout)
- [search](#search)
- [Common mistakes](#common-mistakes)

## Choosing between filter, filterOut, search, and dedup

| Need | Use | Behavior |
|---|---|---|
| Keep records where a condition is `true` | `filter cond` | Drops records where `cond` is `false` **or `null`** |
| Drop records where a condition is `true` | `filterOut cond` | Keeps records where `cond` is `false` **or `null`** (or non-boolean) |
| Drop matches but also drop null-evaluating records | `filter not cond` | Not equivalent to `filterOut cond` |
| Keyword lookup across all fields or one field, case-insensitive | `search "term"` / `search field ~ "term"` | Token-based (like [`matchesPhrase`](../functions/string-functions.md#matchesphrase)); `*` wildcards; searches nested records/arrays |
| Exact, case-sensitive, or complex conditions (functions, arithmetic, null checks) | `filter` | Full expression language |
| One record per unique key combination | `dedup keys [, sort:]` | Keeps whole records; pick which with `sort:` |
| One aggregated row per key | [`summarize`](../commands/aggregation-commands.md#summarize) | Same row count as `dedup` on the same keys |

For string matching functions inside `filter` (`contains`, `matchesPhrase`, `matchesValue`, `~`) see [string functions](../functions/string-functions.md) and [operators](../operators.md).

## dedup

Removes duplicate records, keeping one record per unique combination of the given fields or expressions.

**Syntax**
```
dedup expr, [expr...], [sort:expr [asc|desc], [....expr [asc|desc]]]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expr | field name or expression; several, or a `{...}` list | yes | – | Deduplication key(s). |
| sort | sort expression(s) with `asc`/`desc` | optional | none (random pick) | Decides which record is kept per key (the first after sorting). |

**Returns:** the full kept records; record count equals the number of unique key combinations (the same count `summarize ..., by:` would produce).

**Notes:**
- Input order is not preserved, so without `sort:` the surviving record per key is random.
- Limit: combined size of all grouping/sorting keys is 128 kB (131,072 bytes) per record (keys only). Truncate or hash large keys, e.g. `substring(content, 0, 100)`.

```dql
data record(timestamp = 1, location = "Vienna", bookings = 1254),
     record(timestamp = 1, location = "London", bookings = 4564),
     record(timestamp = 2, location = "Vienna", bookings = 1457),
     record(timestamp = 2, location = "London", bookings = 8741),
     record(timestamp = 3, location = "Vienna", bookings = 1654)
| dedup location, sort: { timestamp desc }
// -> London/2/8741, Vienna/3/1654 (latest record per location)
```
```dql
...
| dedup { timestamp, location }, sort: { bookings desc }   // largest bookings per (timestamp, location)
```

Latest snapshot per entity (e.g. open vulnerabilities, stored as snapshots):

```dql
fetch security.events
| filter event.provider == "Dynatrace"
| filter event.type == "VULNERABILITY_STATE_REPORT_EVENT"
| filter event.level == "VULNERABILITY"
| filter vulnerability.resolution.status == "OPEN"
| filter vulnerability.mute.status != "MUTED"
| dedup vulnerability.display_id, sort: { timestamp desc }
```

## filter

Keeps only records for which the condition evaluates to `true`.

**Syntax**
```
filter condition [, input]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| condition | boolean expression | yes | – | Combine conditions with logical operators (`and`, `or`, `not`). |
| input | not documented | optional | – | Listed in the syntax; no description in the docs. |

**Notes:**
- Records where the condition is `false` or `null` are removed.
- Place `filter` as early as possible (right after `fetch`) to reduce processed data.

```dql
data record(event = "search failed", prodId = 5, qty = 6, host = "A"),
     record(event = "product found", prodId = 3, qty = 3, host = "A"),
     record(event = "search failed", prodId = 4, qty = 7, host = "B"),
     record(event = "search failed", prodId = 2, qty = 7, host = "C")
| filter in(host, array("B", "C")) or prodId == 3
// -> prodId 3, 4, 2
```
```dql
fetch logs
| filter loglevel == "ERROR" and matchesPhrase(content, "failed")
```

## filterOut

Removes records for which the condition evaluates to `true`.

**Syntax**
```
filterOut condition [, input]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| condition | boolean expression | yes | – | Records matching it are removed. |
| input | not documented | optional | – | Listed in the syntax; no description in the docs. |

**Notes:**
- Only `true` removes a record. If the condition is `null` (or evaluates to any non-boolean type), the record is **kept**.
- Therefore `filterOut x` keeps records where `x` is `null`, while `filter not x` removes them.
- Operator precedence applies as usual: `filterOut host == "A" and qty > 3 or prodId == 4` removes `(host=="A" and qty>3) or prodId==4`.

```dql
fetch logs
| filterOut loglevel == "NONE" or loglevel == "INFO"
```

| x (condition) | `filter x` | `filterOut x` | `filter not x` |
|---|---|---|---|
| `true` | kept | removed | removed |
| `false` | removed | kept | kept |
| `null` | removed | kept | removed |

## search

Keeps records that match a search condition — like a search bar inside DQL. Matching is case-insensitive and token-based. Can search all fields of a record or specific fields.

**Syntax**
```
search condition
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| condition | search condition | yes | – | The condition every returned record must fulfill. |

**Search condition grammar**
- `"term"` — search the term in all fields of the record.
- `field ~ "term"` — search only in that field. Left side: a root-level field identifier. Right side: a string literal (case-insensitive).
- Wildcards: `*` matches zero or more characters within a token and can appear anywhere in the term (`"err*"`, `"*timeout"`). Max 64 wildcards per pattern; consecutive wildcards (`**`) are not supported.
- Combine terms with `and` / `or`.
- Comparison operators (`==`, `!=`, `<=`, `<`, `>`, `>=`) may be mixed in; for these, string comparison is case-sensitive.

**Matching semantics**
- Token-based, similar to [`matchesPhrase()`](../functions/string-functions.md#matchesphrase): `"error"` matches `/Transaction-Error/` and the `loglevel` value `ERROR`.
- Numeric (`long`, `double`), `ip`, `uid`, and `smartscape_id` values match only when the term equals their string representation; wildcard and substring terms never match these types.
- Nested records: both field names and values inside the nested record are matched. Arrays: element values are matched. Nesting can be multi-level.
- Root-level field names are not matched (only names inside nested records).

Example data for the cases below:

```dql
data record(id = 1, action = "login", error = 404),
     record(id = 2, action = " logout", elements = record(login = "OK")),
     record(id = 3, action = "timeout", elements = array(record(login = "OK", ip = ip("10.0.0.10")),
                                                         record(error = "IOException")))
```

| Search | Matches | Why |
|---|---|---|
| `search "login"` | 1, 2, 3 | value in 1; nested field name in 2 and 3 |
| `search "elements"` | none | root-level field names are not searched |
| `search elements ~ "IOException"` | 3 | value inside array of records |
| `search "404"` | 1 | numeric equals string form |
| `search "10.0.0.10"` | 3 | `ip` equals string form |

```dql
fetch logs
| filter in(aws.region, "us-east-1", "eu-west-1")
| search content ~ "error"
```
```dql
fetch logs
| search content ~ "*timeout"
| summarize timeouts = count(), by:loglevel
| sort timeouts desc
```
```dql
data record(id = 1, url = "/cart/view", status = 200),
     record(id = 2, url = "/cart/checkout", status = 429),
     record(id = 3, url = "/index", status = 200)
| search "cart" and status >= 400
// -> id 2
```
```dql
fetch spans
| search span.events ~ "exception"   // deep search in array of nested records
```

**Best practices and limitations**
- Name the field (`field ~ "keyword"`) when you know where the term occurs; search all fields otherwise.
- Apply `search` right after the starting command (e.g. `fetch`). Only these commands should sit between them: [`filter`](#filter), [`filterOut`](#filterout), [`fieldsKeep`](../commands/selection-and-modification-commands.md#fieldskeep), [`fieldsRemove`](../commands/selection-and-modification-commands.md#fieldsremove), [`fieldsRename`](../commands/selection-and-modification-commands.md#fieldsrename), [`limit`](../commands/ordering-commands.md#limit), and [`append`](../commands/correlation-and-join-commands.md#append).
- For conditions the search grammar does not support, use `filter`, or combine `search` and `filter`.
- `search` also works on loaded files, e.g. `load "/dt/platform/metrics.metadata" | search "host"`.

## Common mistakes

- `filterOut status == "OK"` expecting null-status records to disappear -> they are kept; use `filter not (status == "OK")` if null-evaluating records should be dropped too.
- `dedup host` expecting the newest record -> add `sort: { timestamp desc }`; otherwise the pick is random.
- `dedup` to count -> use `summarize count(), by:` (same groups, but with aggregates).
- `search content ~ error` -> the right side must be a string literal: `content ~ "error"`.
- `search log.attrs.x ~ "..."` on a nested path -> the left side must be a root-level field.
- `search "**fail"` -> consecutive wildcards are not supported; use `"*fail"`.
- `search "40*"` to match numeric `404` -> wildcards/substrings never match numbers, `ip`, `uid`, `smartscape_id`; use `search "404"` or `filter`.
- `search "Error"` expecting case-sensitive match -> search terms are case-insensitive; use `filter` with `==` or a case-sensitive function.
- Placing `search` after `summarize`/`fieldsAdd`/`parse` -> place it right after `fetch` (only `filter`, `filterOut`, `fieldsKeep`, `fieldsRemove`, `fieldsRename`, `limit`, `append` in between).
- Grouping/sorting keys over 128 kB per record in `dedup` -> truncate or hash keys.
