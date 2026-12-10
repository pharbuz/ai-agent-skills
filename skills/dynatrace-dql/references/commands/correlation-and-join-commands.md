# DQL correlation and join commands

Use this file when you combine the current pipeline with the result of a subquery: union (`append`), relational joins (`join`), nested joins (`joinNested`), or enrichment with the first match (`lookup`).

## Contents

- [Choosing between append, join, joinNested and lookup](#choosing-between-append-join-joinnested-and-lookup)
- [append](#append)
- [join](#join)
- [joinNested](#joinnested)
- [lookup](#lookup)
- [Common mistakes](#common-mistakes)

## Choosing between append, join, joinNested and lookup

| Need | Use | Output shape | Duplicates on right side |
|---|---|---|---|
| Stack two result sets (SQL `UNION ALL`), e.g. metrics + log counts | [`append`](#append) | Left records followed by subquery records; fields unchanged | Kept; no deduplication |
| Relational join, inner / left outer / full outer | [`join`](#join) | One row per matching pair; right fields prefixed `right.` | Left row is repeated per match |
| Keep one row per left record, attach all matches as an array | [`joinNested`](#joinnested) | New array-of-records field; `null` when no match | All matches nested in the array |
| Enrich records with attributes of the first match (e.g. entity name) | [`lookup`](#lookup) | Left rows unchanged in count; right fields prefixed `lookup.` | Only the first match is used |
| Same as `lookup`, but as an expression returning one record field | [`lookup()` function](../functions/join-functions.md#lookup) | `record` (or `null`) | First match |
| Correlate two record types from the same data source | [`summarize`](../commands/aggregation-commands.md#summarize) by key with `takeAny`/`collectArray` | One row per key | Handled via `collectArray` + `expand` |
| Resolve a Smartscape node name/field by ID | [`getNodeName`/`getNodeField`](../functions/join-functions.md#getnodefield) | Scalar | — |

All of `join`, `joinNested` and `lookup` share the right-side size limit (128 MB, see [join](#join)) and the `executionOrder` parameter. Best practice: don't use `join`/`lookup` just to filter, when filtering on already-enriched fields is possible.

## append

Appends the records produced by a subquery to the current records, like SQL `UNION ALL`. Existing records and their fields are not changed and duplicates are not removed.

**Syntax**
```
append executionBlock
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| executionBlock | subquery `[ ... ]` | yes | — | Subquery whose records are appended. |

**Returns:** all input records, then all subquery records (record order as shown in the docs' example).

```dql
data record(a = 2), record(a = 7)
| append [ data record(a = 3), record(a = 7) ]
// -> a: 2, 7, 3, 7
```

```dql
timeseries gctime = sum(dt.runtime.jvm.pgi.cpu_time_suspension),
  filter: dt.entity.host == "HOST-84D65AF93A3C185A"
| fields total_gc = arraySum(gctime)
| append [
      fetch logs
      | filter dt.entity.host == "HOST-84D65AF93A3C185A" and loglevel == "WARN"
      | summarize warnings = count()
    ]
```

## join

Merges the current records (left) with the records of a subquery (right) by matching on equality conditions.

Join kinds:
- `inner` (default): one output record for every left/right pair that matches.
- `leftOuter`: all left records; matching right records where available, otherwise right fields are `null`.
- `outer`: matched pairs plus unmatched records from both sides.

**Syntax**
```
join joinTable [, kind] , on: condition, … [, prefix] [, fields: { [field, …] }] [, executionOrder]
```

Join condition forms (all criteria are equality checks combined with AND):
```
.. | join [...] on:id
.. | join [...] on:left[dt.entity.host] == right[id]
.. | join [...] on:{left[service.id] == right[id], left[cloudType] == right[cloud]  , dt.entity.host}
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| joinTable | subquery `[ ... ]` | yes | — | Produces the right side. |
| kind | `inner`, `leftOuter`, `outer` | no | `inner` | Join kind. |
| on | join condition(s) | yes | — | Field name present on both sides, or `left[x] == right[y]`; multiple criteria in `{ }` are ANDed. |
| prefix | string | no | `right` | Prefix for right-side fields. |
| fields | field list | no | all right fields | Right-side fields to add (aliases allowed: `host.name = entity.name`). |
| executionOrder | `auto`, `leftFirst`, `rightFirst` | no | `auto` | Which side executes first. |

(The docs leave the Type column empty for these parameters; types above are descriptive.)

**Returns:** left fields plus right fields named `right.<field>` (including the join key, e.g. `right.key`). The docs' examples reference fields picked via `fields:` by their alias directly (e.g. `host.name`, `log.timestamp`).

**Null/edge behavior:** records whose key is `null` on both sides do not match.

| key | value | right.key | right.amount |
|---|---|---|---|
| `a` | `1` | *null* | *null* |
| `b` | `2` | `b` | `10` |
| `c` | `4` | `c` | `20` |
| `c` | `4` | `c` | `40` |
| *null* | *null* | `d` | `50` |

(Result of `kind: outer` for left keys a,b,c and right keys b,c,c,d; `leftOuter` drops the last row, `inner` also drops the `a` row.)

**Notes:**
- Limit: the right side's result is limited to 128 MB; exceeding it fails the query. Reduce it by filtering/aggregating inside the subquery.
- If the left side is smaller, set `executionOrder: leftFirst`; for `inner` and `outer` joins the size limit then applies to the left side. For `leftOuter`, a left side executed first can additionally be used to filter the right side.
- Best practices: smallest data set on the right, prefer `inner` where applicable, select only needed fields and filter inside the subquery.

```dql
fetch bizevents
| filter event.provider == "www.easytrade.com"
| summarize count = count(), by: { dt.entity.host }
| join [ fetch dt.entity.host ],
    on: { left[dt.entity.host] == right[id] },
    fields: { host.name = entity.name }
| fields host.name, count
```

```dql
// small left side, potentially huge right side
fetch bizevents
| filter event.provider == "www.easytrade.com"
| limit 100
| join [ fetch logs ],
    kind: leftOuter,
    on: { trace_id },
    executionOrder: leftFirst,
    fields: { log.timestamp = timestamp, content }
| fieldsAdd timestamp.diff = timestamp - log.timestamp
```

## joinNested

Variant of a `leftOuter` join that keeps one row per left record and stores all matching right records as an array of records in a new field.

**Syntax**
```
joinNested alias = joinTable [, on: condition, …] [, fields: { [field, …] }]  [, executionOrder:]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| alias | field name | yes | — | Name of the new array field. |
| joinTable | subquery `[ ... ]` | yes | — | Produces the right side. |
| on | join condition(s) | yes (per parameter table; syntax shows brackets) | — | Same condition forms as `join`. |
| fields | field list | no | all right fields | Right-side fields to include in each nested record. |
| executionOrder | `auto`, `leftFirst`, `rightFirst` | no | `auto` | Which side executes first. |

**Returns:** the left records plus the alias field: an array of matching right records, or `null` when there is no match. No `prefix` and no `kind` parameter.

| key | value | nestedRecords |
|---|---|---|
| `a` | `1` | *null* |
| `b` | `2` | `[{key: b, amount: 10}]` |
| `c` | `4` | `[{key: c, amount: 20}, {key: c, amount: 40}]` |

**Notes:** same limits as [join](#join) (128 MB, `executionOrder`).

```dql
fetch dt.entity.process_group
| joinNested services = [
      fetch dt.entity.service
      | fieldsAdd dt.entity.process_group = runs_on[dt.entity.process_group]
    ],
    on: { left[id] == right[dt.entity.process_group] },
    fields: { id, name = entity.name }
```

## lookup

Adds fields from a lookup table (subquery) to each source record by matching `sourceField` with `lookupField`. Only the first matching lookup record is used.

**Syntax**
```
lookup lookupTable [, sourceField] [, lookupField] [, prefix] [, fields: { [field, …] }] [, executionOrder]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| lookupTable | subquery `[ ... ]` | yes | — | Produces the lookup table. |
| sourceField | field | yes | — | Matching field on the source (left) side. May be a nested record field, e.g. `runs_on[dt.entity.host]`. |
| lookupField | field | yes | — | Matching field in the lookup table (right side). |
| prefix | string | no | `lookup.` | Prefix for added fields. |
| fields | field list | no | all lookup fields | Lookup fields to add (aliases allowed). |
| executionOrder | `auto`, `leftFirst`, `rightFirst` | no | `auto` | Which side executes first. |

**Returns:** every source record (count unchanged) plus `lookup.<field>` columns (or `<prefix><field>`); `null` when nothing matches.

**Null/edge behavior:**
- Several matches -> only the first matching record is taken (no row multiplication, unlike `join`).
- `null` keys on both sides do not match.
- Nested fields used as `sourceField`/`lookupField` must come from a record, not from an array.

```dql
data record(key = "a", value = 1), record(key = "b", value = 2), record(key = "c", value = 4)
| lookup [
      data record(key = "b", amount = 10), record(key = "c", amount = 20),
           record(key = "c", amount = 40), record(key = "d", amount = 50)
    ],
    sourceField: key,
    lookupField: key,
    prefix: "lookuptable."
// -> a: lookuptable.* null; b: amount 10; c: amount 20 (first match only)
```

```dql
fetch logs
| filter isNotNull(dt.entity.kubernetes_cluster)
| lookup [ fetch dt.entity.kubernetes_cluster ],
    sourceField: dt.entity.kubernetes_cluster,
    lookupField: id,
    fields: { cluster.name = entity.name }
```

```dql
fetch dt.entity.service_instance
| lookup [ fetch dt.entity.host ],
    sourceField: runs_on[dt.entity.host],
    lookupField: id,
    fields: { host.name = entity.name }
```

**Notes:**
- Same limits as [join](#join) (128 MB right side, `executionOrder`).
- The [`lookup()` function](../functions/join-functions.md#lookup) does the same matching but returns all included fields nested in one `record`.

## Common mistakes

- Using `join` to enrich with entity names and getting duplicated rows -> use `lookup` (first match only) or reduce the right side to unique keys.
- `on: left.id == right.id` -> use bracket syntax: `on: left[id] == right[id]`, or `on: id` when the name is identical.
- Non-equality join conditions (`<`, `>`) -> only equality criteria are supported; filter afterwards.
- Expecting `null == null` keys to match -> they never match in `join`/`lookup`.
- Looking for `amount` after a join -> right-side fields are `right.amount` (or `lookup.amount` after `lookup`) unless picked/aliased via `fields:` or a custom `prefix`.
- Query fails on a large right side (>128 MB) -> filter/aggregate/select fields in the subquery, or put the smaller side first with `executionOrder: leftFirst`.
- Expecting an empty array from `joinNested` when nothing matches -> the field is `null`.
- `lookup` on a field inside an array (`arr[0][id]`-style nesting) -> nested keys must come from records, not arrays; `expand` first.
- Self-join of one data source (`fetch logs | join [fetch logs]`) -> consider `summarize ... by: {key}` with `takeAny`/`collectArray` to read the data once.
- Expecting `append` to deduplicate -> it behaves like `UNION ALL`; use `dedup` afterwards if needed.
