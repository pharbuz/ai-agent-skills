# DQL structuring commands

Use this file when reshaping nested data: turning array elements into separate records (`expand`) or pulling fields out of a nested record to the root level (`fieldsFlatten`). To do the reverse of `fieldsFlatten` (collect root fields into a record) see [`fieldsMove`](../commands/selection-and-modification-commands.md#fieldsmove).

## Choosing between expand, fieldsFlatten, and fieldsMove

| Input shape | Goal | Use | Record count |
|---|---|---|---|
| Field holds an array | One record per element | `expand` | Multiplies (0 for empty arrays) |
| Field holds a record | Its keys as root-level fields | `fieldsFlatten` | Unchanged |
| Many root-level fields | Group them into one record field | [`fieldsMove`](../commands/selection-and-modification-commands.md#fieldsmove) | Unchanged |
| String with JSON | Parse first, then flatten | [`parse`](../commands/extraction-and-parsing-commands.md#parse) + `fieldsFlatten` | Unchanged |

## expand

Expands an array into separate records: each input record yields one record per array element, taken from the start of the array up to its end or the `limit`.

**Syntax**
```
expand [alias =] expression [, limit]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array expression | yes | – | The array to expand. |
| alias | field name | optional | the expanded field's own name | Name of the field holding the element. Without an alias, the element overwrites the original array field. |
| limit | number | optional | array length | Maximum number of elements (records) produced per input record. |

**Returns:** one record per element; all other fields are copied. An empty array produces **no** records (the input record disappears).

```dql
data record(a = array(1, 2), b = "DQL"),
     record(a = array(3, 4, 5), b = "Dynatrace Query Language")
| expand a, limit: 2
// -> (1, DQL), (2, DQL), (3, ...), (4, ...)   a now holds single elements
```
```dql
data record(ts = toTimestamp("2019-08-01T13:30"), events = array("start", "shutdown", "crash")),
     record(ts = toTimestamp("2019-08-01T14:40"), events = array("start", "shutdown"))
| expand event = events
// -> 5 records; original events array kept, new field event = one element
```
```dql
fetch dt.entity.process_group
| expand dt.entity.service = runs[dt.entity.service]   // many-to-many relationship array
```

## fieldsFlatten

Extracts (flattens) fields of a nested record into root-level fields. The source record field is kept.

**Syntax**
```
fieldsFlatten expression [, prefix] [, fields: { [field, …] }] [, depth]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string (identifier) | yes | – | Identifier returning the record to flatten. |
| prefix | string | optional | field name + `.` (e.g. `r.`) | Prefix for all flattened fields. Cannot be combined with `fields`. |
| fields | map of field identifiers with optional alias | optional | all fields | Only these record fields are flattened. Cannot be combined with `prefix`. |
| depth | long | optional | `1` | Flatten nested records down to this depth; must be between `1` and `10`. |

**Returns:** input record plus the flattened fields. With `depth: 1`, a nested record inside the record stays a record field (e.g. `r.c`); with higher depth it is flattened further (e.g. `r.c.d`). Non-record values at a given path stay as they are.

```dql
data record(r = record(a = "DQL", b = 1, c = 0)),
     record(r = record(a = "Dynatrace Query Language", b = 2, c = "1"))
| fieldsFlatten r, prefix:"flat."
// -> r, flat.a, flat.b, flat.c
```
```dql
...
| fieldsFlatten r, fields: { a, b }
// -> r, a, b   (no prefix when fields is used)
```

Depth example (edge case: `c` is a record in one row, a string in the other):

```dql
data record(r = record(a = "DQL", b = 1, c = record(d = 0))),
     record(r = record(a = "Dynatrace Query Language", b = 2, c = "1"))
| fieldsFlatten r, depth: 2
```

| r.a | r.b | r.c.d | r.c |
|---|---|---|---|
| `DQL` | `1` | `0` | null |
| `Dynatrace Query Language` | `2` | null | `1` |

Flatten parsed JSON:

```dql
fetch bizevents
| filter event.type == "com.easytrade.offer"
| parse Response, "JSON:json"
| fields timestamp, json
| fieldsFlatten json, prefix:"offerdetails."
```

## Common mistakes

- Expecting `expand` to keep records with empty arrays -> they produce no output records.
- `expand tags` and then needing the original array -> use an alias (`expand tag = tags`); without it the array field is overwritten.
- `expand` on a record or string -> `expand` takes an array; for records use `fieldsFlatten`; parse strings first.
- `fieldsFlatten r, prefix:"x.", fields:{a}` -> `prefix` and `fields` are mutually exclusive.
- `fieldsFlatten r, depth: 0` or `depth: 20` -> depth must be `1`–`10`.
- Expecting deep nesting flattened by default -> default `depth` is `1`.
- Expecting un-prefixed names by default -> the default prefix is the source field name plus `.` (`r.a`); list the wanted keys with `fields:` (no prefix) or rename afterwards with [`fieldsRename`](../commands/selection-and-modification-commands.md#fieldsrename).
