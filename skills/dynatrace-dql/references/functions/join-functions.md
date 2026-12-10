# Join functions

Use this file when you need to enrich records inside an expression: the `lookup` function (subquery match returned as a nested record) and the Smartscape node functions `getNodeName` / `getNodeField`. For pipeline-level joins see [correlation and join commands](../commands/correlation-and-join-commands.md).

## Choosing between lookup function, lookup command, and node functions

| Need | Use | Result shape |
|---|---|---|
| Add selected lookup-table fields as top-level fields (prefixed, default `lookup.`) | [`lookup` command](../commands/correlation-and-join-commands.md#lookup) | Flat fields; supports `prefix` and `fields: {...}` |
| Get the whole matching lookup row as one value, usable inside `fieldsAdd`/expressions | `lookup` function | One `record` field (or `null`) |
| All matches, inner/outer semantics | [`join`](../commands/correlation-and-join-commands.md#join) | One row per match |
| Name of a Smartscape node from its ID | `getNodeName` | string |
| Any field of a Smartscape node (e.g. `tags`) | `getNodeField` | type of that field |
| Same for classic `dt.entity.*` IDs | [`entityName`](general-functions.md#entityname) / [`entityAttr`](general-functions.md#entityattr) | Docs recommend the node functions instead |

## lookup
Matches a source-table field against a field of a subquery result (the lookup table) and returns the first matching lookup row as a record.

**Syntax**
```
lookup(lookupTable, lookupField [, sourceField] [, executionOrder])
```
Documented examples pass the fields by name: `lookup([subquery], sourceField: f, lookupField: g)`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| lookupTable | execution block | yes | - | Subquery in `[ ... ]` producing the lookup table. |
| lookupField | expression | yes | - | Matching field in the lookup table (right side). |
| sourceField | expression | no | not documented | Matching field in the source table (left side). |
| executionOrder | - | no | `auto` | Which side runs first: `auto`, `leftFirst`, `rightFirst`. |

**Returns:** record containing all fields of the first matching lookup row; `null` when nothing matches.

**Notes:**
- Unlike the `lookup` command, the function nests every lookup-table field into a single record (no `prefix`/`fields` parameters). Access parts with record syntax, e.g. `result[country]`.
- Multiple matches: only the first matching lookup record is returned.
- Keys that are `null` on both sides do not match.
- The same limits as the [`join`](../commands/correlation-and-join-commands.md#join) command apply (right-side result size limit; use `executionOrder: leftFirst` when the left side is smaller).
- Behavior when `sourceField` is omitted is not documented; always pass it.

```dql
data record(location = "Vienna", bookings = 1337),
     record(location = "London", bookings = 2431)
| fieldsAdd result = lookup([
    data record(city = "Vienna", country = "Austria"),
         record(city = "Barcelona", country = "Spain")
    ],
    sourceField:location,
    lookupField:city)
// Vienna -> result = {city: "Vienna", country: "Austria"}; London -> result = null
```

```dql
// multiple matches: only the first lookup row is returned
data record(location = "London")
| fieldsAdd result = lookup([
    data record(team = "Chelsea", city = "London"),
         record(team = "FC Arsenal", city = "London")
    ],
    sourceField:location,
    lookupField:city)
// -> {team: "Chelsea", city: "London"}
```

## getNodeName
Returns the name of a Smartscape node.

**Syntax**
```
getNodeName(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, smartscapeId | yes | - | Expression yielding the Smartscape node ID (e.g. `dt.smartscape.host`). |

**Returns:** string.

**Notes:**
- Works on Smartscape node IDs (`dt.smartscape.*` fields, or ID fields such as `source_id`/`target_id` from [`smartscapeEdges`](../commands/smartscape-commands.md#smartscapeedges)); usable in any pipeline, not only after Smartscape commands.
- Recommended replacement for [`entityName`](general-functions.md#entityname).

```dql
fetch bizevents
| fieldsAdd getNodeName(dt.smartscape.host)
```

## getNodeField
Returns the value of a named field of a Smartscape node.

**Syntax**
```
getNodeField(expression, name)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, smartscapeId | yes | - | Expression yielding the Smartscape node ID. |
| name | string | yes | - | Smartscape field name to read (e.g. `"tags"`). |

**Returns:** `boolean`, `long`, `double`, `timestamp`, `timeframe`, `duration`, `string`, `ip`, `uid`, `binary`, `smartscapeId`, `array`, or `record`, depending on the field.

**Notes:**
- Recommended replacement for [`entityAttr`](general-functions.md#entityattr).

```dql
timeseries avg(dt.host.cpu.idle), by:{ dt.smartscape.host }
| fieldsAdd getNodeField(dt.smartscape.host, "tags")
```

```dql
smartscapeEdges belongs_to
| filter source_type == "K8S_DEPLOYMENT" and target_type == "K8S_NAMESPACE"
| fieldsAdd namespace_tags = getNodeField(target_id, "tags")
| filter namespace_tags[owner] == "john.doe@example.com"
| fields source_id
```

## Common mistakes
- Expecting flat `lookup.*` fields from the `lookup` function -> the function returns one record; use the `lookup` command for flat, prefixed fields.
- Expecting all matches from `lookup` (function or command) -> only the first match is returned; use `join` for all matches.
- Matching on `null` keys -> `null` never matches `null`; fill keys with `coalesce` first if needed.
- Large lookup subquery causing a failure -> filter/aggregate the subquery, or set `executionOrder: leftFirst` when the source side is smaller.
- Feeding classic `dt.entity.*` IDs to `getNodeName`/`getNodeField` -> the docs only show Smartscape node IDs (`dt.smartscape.*`, `source_id`/`target_id`); for classic IDs use `entityName`/`entityAttr`.
