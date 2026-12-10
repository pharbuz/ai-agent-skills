# Boolean functions

Use this file when you must test for `null`/missing values or evaluate a boolean expression so that `null` collapses to a definite `true`/`false` (for example inside `filter`). For field existence see [`exists`](general-functions.md#exists); for fallbacks see [`coalesce`](conditional-functions.md#coalesce).

## Choosing between null tests

DQL comparisons and logical operators use tri-state logic: `x != "a"` is `null` when `x` is `null` or missing, and `filter` keeps only records whose condition is `true` (see [operators](../operators.md)).

| Function | `true` | `false` | `null` value | missing field | Typical use |
|---|---|---|---|---|---|
| `isNull(x)` | `false` | `false` | `true` | `true` | Find records lacking a value |
| `isNotNull(x)` | `true` | `true` | `false` | `false` | Keep records having a value |
| `isTrueOrNull(cond)` | `true` | `false` | `true` | `true` | Filter that also keeps `null`/missing |
| `isFalseOrNull(cond)` | `false` | `true` | `true` | `true` | Negative filter that also keeps `null`/missing |
| [`exists(field)`](general-functions.md#exists) | - | - | - | `false` | Field presence (takes a field identifier, not an expression) |

## isFalseOrNull
Returns `true` when a boolean expression is `false` or `null`.

**Syntax**
```
isFalseOrNull(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | boolean | yes | - | Boolean expression to evaluate. |

**Returns:** boolean. `true` -> `false`; `false`, `null`, or missing field -> `true`. Never returns `null`.

```dql
data record(value = true), record(value = false), record(value = null), record()
| fieldsAdd isFalseOrNull(value)
// -> false, true, true, true
```

## isNotNull
Tests whether a value is not `null`.

**Syntax**
```
isNotNull(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Value to test. |

**Returns:** boolean. `false` for a `null` value and for a field that does not exist; `true` otherwise (including the boolean value `false`).

```dql
fetch logs
| filter isNotNull(dt.entity.kubernetes_cluster)
```

## isNull
Tests whether a value is `null`.

**Syntax**
```
isNull(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Value to test. |

**Returns:** boolean. `true` for a `null` value and for a field that does not exist; `false` for any non-`null` value, including the boolean `false`.

```dql
data record(value = true), record(value = false), record(value = "DQL is awesome!"),
     record(value = null), record()
| fieldsAdd isNull(value)
// -> false, false, false, true, true
```

## isTrueOrNull
Returns `true` when a boolean expression is `true` or `null`.

**Syntax**
```
isTrueOrNull(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | boolean | yes | - | Boolean expression to evaluate. |

**Returns:** boolean. `true`, `null`, or missing field -> `true`; `false` -> `false`. Never returns `null`.

**Notes:**
- Main use: a negative comparison that must not drop records where the field is `null` or missing.

```dql
fetch logs
| filter log.source != "logsourcename"                 // drops records where log.source is null/missing
```

```dql
fetch logs
| filter isTrueOrNull(log.source != "logsourcename")   // keeps them
```

## Common mistakes
- `filter field != "x"` expecting records with a missing `field` -> they are dropped (comparison yields `null`); use `filter isTrueOrNull(field != "x")`.
- `filter field == null` -> comparisons with `null` yield `null`; use `isNull(field)`.
- Using `isNotNull` to check that a field exists in the schema -> it cannot distinguish "missing" from "present but `null`"; use [`exists(field)`](general-functions.md#exists) for presence.
- Passing a non-boolean to `isTrueOrNull`/`isFalseOrNull` -> they accept boolean expressions only; use `isNull`/`isNotNull` for other types.
- `filter not cond` to keep `null` rows -> `not null` is `null`, so those rows are dropped; use `isFalseOrNull(cond)`.
