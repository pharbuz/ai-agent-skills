# DQL ordering commands

Use this file when capping the number of result records (`limit`) or ordering records (`sort`), including how mixed data types and nulls sort.

## limit

Limits the number of returned records.

**Syntax**
```
limit numberOfQueryRecords
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| numberOfQueryRecords | number | yes | – | Maximum number of records to return. |

**Notes:**
- If a query has no `limit`, 1000 results are returned by default (a `limit` is appended as the last line of the query).
- Raising or lowering the limit affects query consumption and execution time.
- `limit` is one of the commands allowed between `fetch` and [`search`](../commands/filtering-commands.md#search).

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| limit 3
// -> 2, 3, 7
```
```dql
fetch logs
| limit 5
```

## sort

Sorts records by one or more fields. Default order is ascending; add `asc` or `desc` per field.

**Syntax**
```
sort fieldname [asc | desc][, ...]
```

**Notes:**
- String sorting is case-sensitive: uppercase initials sort before lowercase (`K` before `d`).
- Multiple keys: later keys break ties of earlier ones.
- In the documented ascending example, a record without the field (`null`) sorts last; null placement under `desc` is not documented.
- Heterogeneous fields: records are ordered first by data type, ascending: `boolean`, `long` and `double` (treated as equal), `binary`, `string`, `timestamp`, `duration`, `timeframe`, `uid`, `smartscape_id`, `ip`, `array`, `record`. Equal numeric values of type `long` and `double` keep their input order.
- Limit: combined size of all grouping/sorting keys is 128 kB (131,072 bytes) per record (keys only). Truncate or hash large keys, e.g. `substring(content, 0, 100)`.

```dql
data record(a = 2), record(a = 3), record(a = 7, b = 2), record(a = 7, b = 1), record(a = 1)
| sort a desc, b asc
```

| a | b |
|---|---|
| `7` | `1` |
| `7` | `2` |
| `3` | null |
| `2` | null |
| `1` | null |

```dql
fetch bizevents
| sort timestamp desc, event.type asc
```

Heterogeneous data (abridged result, ascending):

```dql
data record(a = "6"), record(a = 7.0), record(a = 7), record(a = 0), record(a = 0.0),
     record(a = ip("1.1.1.1")), record(a = record(b = 1)), record(a = array(0, 1, 2)),
     record(a = now()), record(a = array()), record(),
     record(a = toUid(1)), record(a = timeframe(now() - 5m, to: now())),
     record(a = duration(5, "d")), record(a = decodeBase64ToBinary(encodeBase64("A"))),
     record(a = true), record(a = smartscapeId("HOST", 123))
| sort a asc
| fieldsAdd type(a)
// -> true (boolean), 0 (long), 0 (double), 7 (double), 7 (long), QQ== (binary), "6" (string),
//    timestamp, duration, timeframe, uid, smartscape_id, ip, [ ] (array), [0,1,2] (array),
//    {b:1} (record), null
```

## Common mistakes

- Expecting all records without `limit` -> the default result is 1000 records; set `limit` explicitly when you need more or fewer.
- `limit 10` for "top 10" without sorting -> `sort x desc | limit 10`.
- Expecting case-insensitive alphabetical order -> sorting is case-sensitive; add a computed field (e.g. `fieldsAdd k = lower(name)`) and sort on it.
- Sorting a field with mixed types expecting numeric order of `"10"` vs `9` -> strings sort after all numbers; convert types first.
- Sorting by huge values (e.g. full `content`) -> 128 kB key limit; sort on a truncated or hashed value.
