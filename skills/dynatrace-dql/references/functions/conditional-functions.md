# Conditional functions

Use this file when a value must depend on a condition (`if`) or when you need the first non-`null` value from several candidates (`coalesce`). For `null`/existence tests see [boolean functions](boolean-functions.md) and [`exists`](general-functions.md#exists).

## Choosing between conditional and null-handling functions

| Need | Use |
|---|---|
| Fallback value when a field is `null` or missing | `coalesce(field, default)` |
| Different value depending on a condition | `if(condition, then, else: other)` |
| Several conditions (CASE/WHEN) | Nest `if` in the `else` argument |
| Boolean test that treats `null` as true / false | [`isTrueOrNull`](boolean-functions.md#istrueornull) / [`isFalseOrNull`](boolean-functions.md#isfalseornull) |

## coalesce
Returns the first argument that is not `null`.

**Syntax**
```
coalesce(expression, …)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Candidate value; returned only if all earlier arguments are `null`. Repeatable. |

**Returns:** the first non-`null` argument; `null` if every argument is `null`. A field that does not exist in a record counts as `null`.

**Notes:**
- Typical use is a default value: `coalesce(field, "unknown")`.
- Mixing argument types is not described by the docs; keep all arguments the same type to get a predictable result type.

```dql
data record(a = "a", b = "b", c = "c"),
     record(b = "b", c = "c"),
     record(c = "c"),
     record()
| fieldsAdd coalesce(a, b, c)
```

| a | b | c | coalesce(a, b, c) |
|---|---|---|---|
| `a` | `b` | `c` | `a` |
| *null* | `b` | `c` | `b` |
| *null* | *null* | `c` | `c` |
| *null* | *null* | *null* | *null* |

## if
Evaluates a boolean condition and returns either the `then` or the `else` value.

**Syntax**
```
if(condition, then [, else])
```
The `else` argument is passed by name in the documented examples: `if(cond, x, else: y)`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| condition | boolean | yes | - | Condition to evaluate. |
| then | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | - | Returned when the condition is `true`. |
| else | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | no | `null` (implicit) | Returned when the condition is `false` **or `null`**. |

**Returns:** `then` if the condition is `true`; `else` if the condition is `false` or `null`; `null` if the condition is `false`/`null` and `else` is omitted.

**Notes:**
- A `null` condition (for example a comparison against a missing field, which yields `null` under tri-state logic) takes the `else` branch, not an error.
- Nest `if` calls in `else` for multi-branch logic.

```dql
data record(a = 10),
     record(a = 20)
| fieldsAdd if(a < 15, "a is smaller than 15"),
            if(a < 15, "a is smaller than 15", else: "a is not smaller than 15")
// a=10 -> both "a is smaller than 15"
// a=20 -> null, and "a is not smaller than 15"
```

```dql
fetch logs
| fieldsAdd severity = if(loglevel == "ERROR", "high",
                          else: if(loglevel == "WARN", "medium", else: "low"))
```

## Common mistakes
- `if(cond, "x")` expecting an empty string when false -> it returns `null`; add `else: ""` if you need a value.
- Assuming a `null` condition is skipped -> it goes to `else`; guard with [`isNotNull`](boolean-functions.md#isnotnull) when `null` must be distinguished from `false`.
- Relying on a positional third argument `if(cond, a, b)` -> prefer the named form `else: b` used in all documented examples.
- Using `if(isNull(x), d, else: x)` -> `coalesce(x, d)` is shorter and equivalent.
