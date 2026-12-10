# General functions

Use this file for membership tests (`in`), field-existence tests (`exists`), and the classic-entity helpers `classicEntitySelector`, `entityAttr`, and `entityName`. For Smartscape node lookups prefer [`getNodeName`](join-functions.md#getnodename) / [`getNodeField`](join-functions.md#getnodefield).

## Contents
- [Choosing between related functions](#choosing-between-related-functions)
- [classicEntitySelector](#classicentityselector) · [entityAttr](#entityattr) · [entityName](#entityname) · [exists](#exists) · [in](#in)
- [Common mistakes](#common-mistakes)

## Choosing between related functions

| Need | Use | Notes |
|---|---|---|
| Value is one of a fixed list | `in(x, "a", "b")` or `in(x, array("a", "b"))` | Function; haystack is values/arrays. |
| Value is in the result of a subquery | `x in [fetch ... \| fields id]` | The `in` **operator**, not this function; subquery must return a single field (see [operators](../operators.md)). |
| Entity IDs matching a classic entity selector | `in(field, classicEntitySelector("..."))` | Only supported inside `in(...)`. |
| Field present in the record | `exists(field)` | Takes a field identifier. |
| Field has a non-`null` value | [`isNotNull(field)`](boolean-functions.md#isnotnull) | `false` for missing and `null`. |
| Entity name / attribute (classic `dt.entity.*`) | `entityName` / `entityAttr` | Docs recommend `getNodeName` / `getNodeField` instead. |

## classicEntitySelector
Returns the IDs of entities that match a classic (Environment API v2) entity selector string, for use as an ID filter.

**Syntax**
```
classicEntitySelector(entitySelector)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| entitySelector | string | yes | - | Classic entity selector string; the entity selector's own limitations apply. |

**Returns:** array (of entity IDs).

**Notes:**
- Only supported in the form `in(field, classicEntitySelector(".."))`; other placements are not supported.
- Requires the `storage:entities:read` permission.
- A former optional `field` parameter was removed (2024); only the selector string is accepted.
- Lifecycle: no Preview/Deprecated marker; the page is general availability.

```dql
fetch logs
| filter in(dt.entity.cloud_application_instance, classicEntitySelector("type(CLOUD_APPLICATION_INSTANCE),toRelationShip.IS_NAMESPACE_OF_CAI(type(CLOUD_APPLICATION_NAMESPACE), entityId(CLOUD_APPLICATION_NAMESPACE-1B6CFC8C542A2273))"))
```

## entityAttr
Returns the value of an attribute of a classic entity.

**Syntax**
```
entityAttr(expression, name [, type])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | entity type | yes | - | Expression yielding the entity ID (e.g. `dt.entity.host`). |
| name | string | yes | - | Attribute name to read. |
| type | string | no | not documented | Entity type to query. |

**Returns:** depends on the queried attribute.

**Notes:**
- Lifecycle: not marked Deprecated, but the docs recommend the Smartscape-compatible [`getNodeField`](join-functions.md#getnodefield) instead.
- Without an alias, the new field is named `<entity-type>.<attribute-name>`.
- Requires the `storage:entities:read` permission.

```dql
timeseries avg(dt.host.cpu.idle), by:{ dt.entity.host }
| fieldsAdd entityAttr(dt.entity.host, "tags")
```

## entityName
Returns the name of a classic entity.

**Syntax**
```
entityName(expression [, type])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | entity type | yes | - | Expression yielding the entity ID. |
| type | string | no | not documented | Entity type to query. |

**Returns:** string.

**Notes:**
- Lifecycle: not marked Deprecated, but the docs (note added 2026-09-21) recommend the Smartscape-compatible [`getNodeName`](join-functions.md#getnodename) instead.
- Without an alias, the new field is named `<entity-type>.name`.
- Requires the `storage:entities:read` permission.

```dql
fetch bizevents
| fieldsAdd entityName(dt.entity.host)
```

## exists
Tests whether a field exists in the record.

**Syntax**
```
exists(field)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| field | field identifier | yes | - | Name of the field to check. |

**Returns:** boolean.

**Notes:**
- Checks presence, not value. `isNull`/`isNotNull` treat a missing field the same as `null`; `exists` distinguishes "missing" only. The result for a present field whose value is `null` is not documented.
- The argument must be a field identifier, not an arbitrary expression.

```dql
fetch logs
| limit 1
| fields exists(timestamp), exists(content), exists(non.existing.field)
// -> true, true, false
```

## in
Tests whether a value (or any element of an array value) is a member of one or more haystacks.

**Syntax**
```
in(needle, haystack, …)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| needle | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Element(s) to search for. |
| haystack | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Values to search in; repeatable; scalar values and arrays may be mixed. |

**Returns:** boolean.

**Notes:**
- Several haystack arguments are allowed and arrays are allowed in every argument.
- If the needle is an array, the documented results are `true` when any needle element occurs in the haystack(s).
- `null` needle/haystack behavior is not documented.
- Different from the `in` operator (`expression in [subquery]`), which compares against values returned by a DQL subquery. The function does not take an execution block.

```dql
data record(a = "java"), record(a = "python"), record(a = "dotnet"), record(a = "rust")
| fieldsAdd in(a, {"java", "go", "rust"})
// -> true, false, false, true
```

```dql
data record(technologies = array("Java", "Spring", "Jetty")),
     record(technologies = array("Python", "Flask")),
     record(technologies = array("Java", "Hibernate"))
| fieldsAdd in(technologies, "Python", "Hibernate"),
            in(technologies, array("Spring", "Flask"))
```

| technologies | in(technologies, "Python", "Hibernate") | in(technologies, array("Spring", "Flask")) |
|---|---|---|
| `[Java, Spring, Jetty]` | `false` | `true` |
| `[Python, Flask]` | `true` | `true` |
| `[Java, Hibernate]` | `true` | `false` |

```dql
// in operator with a subquery (not the in() function)
timeseries avg(dt.host.cpu.usage), filter:dt.entity.host in [fetch dt.entity.host
 | fieldsAdd tags
 | expand tags
 | filter tags == "ServiceNow" | fields id]
```

## Common mistakes
- `filter classicEntitySelector("type(HOST)")` or assigning it to a field -> only `in(field, classicEntitySelector("..."))` is supported.
- `in(x, [fetch ...])` -> the function takes values/arrays; for a subquery use the operator `x in [fetch ... | fields id]` (single-field result).
- `exists(field)` to check for a non-empty value -> use `isNotNull(field)`; `exists` only checks presence.
- `exists(lower(field))` -> `exists` takes a field identifier, not an expression.
- Writing new queries with `entityName`/`entityAttr` on Smartscape data -> use `getNodeName`/`getNodeField` with `dt.smartscape.*` IDs.
- Forgetting `storage:entities:read` -> `classicEntitySelector`, `entityAttr`, and `entityName` need it.
