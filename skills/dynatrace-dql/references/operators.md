# DQL operators

Use this file when you need operator precedence, the result type of an arithmetic expression, how comparisons and logic behave with `null` or mixed types, element-wise array iteration (`[]`, `iAny`, `iCollectArray`, `iIndex`), the `in` subquery operator, time alignment (`@`), or the `~` search operator.

## Contents

- [Operator overview and precedence](#operator-overview-and-precedence)
- [Choosing between ~, contains and matchesPhrase](#choosing-between--contains-and-matchesphrase)
- [Arithmetic operators](#arithmetic-operators)
- [Comparison operators](#comparison-operators)
- [Equality operators](#equality-operators)
- [Logical operators](#logical-operators)
- [Iterative expressions](#iterative-expressions)
  - [iAny](#iany)
  - [iCollectArray](#icollectarray)
  - [iIndex](#iindex)
- [in](#in)
- [Time alignment (@)](#time-alignment-)
- [Search (~)](#search-)
- [Common mistakes](#common-mistakes)

## Operator overview and precedence

| Operator | Meaning |
|---|---|
| `+` | Addition |
| `-` | Subtraction or arithmetic negation |
| `*` | Multiplication |
| `/` | Division |
| `%` | Modulo |
| `<`, `<=`, `>`, `>=` | Less than, less or equal, greater than, greater or equal |
| `==`, `!=` | Equals, does not equal |
| `not` | Logical NOT |
| `and` | Logical AND |
| `or` | Logical OR |
| `xor` | Logical XOR |
| `in` | Subquery comparison |
| `@` | Time alignment |
| `~` | Search |

Precedence, strongest (binds first) to weakest:

1. `-` (arithmetic negation)
2. `*`, `/`, `%`
3. `@`
4. `+`, `-` (subtraction)
5. `~`
6. `==`, `!=`, `>`, `>=`, `<`, `<=`
7. `in`
8. `not`
9. `and`
10. `xor`
11. `or`

Consequences worth remembering:

- `@` binds tighter than `+`/`-`, so in `now() - 1d@d` the alignment applies to `1d` only, not to `now() - 1d`. Use parentheses — `(now() - 1d)@d` — when in doubt.
- `not` binds weaker than comparisons: `not 2==1` means `not (2==1)`.
- `and` binds tighter than `or`: `a or b and c` is `a or (b and c)`.

## Choosing between ~, contains and matchesPhrase

| Need | Use |
|---|---|
| Case-insensitive token search in a string, array or record (incl. field names), optional `*` wildcards | `~` operator ([Search (~)](#search-)) |
| Substring match anywhere in a string (no tokenization) | [`contains`](functions/string-functions.md#contains) |
| Phrase/token-sequence match in a string | [`matchesPhrase`](functions/string-functions.md#matchesphrase) |
| Exact equality of a typed value | `==` ([Equality operators](#equality-operators)) |

## Arithmetic operators

Arithmetic works on `long` and `double`; some operators also accept `timestamp`, `timeframe`, `duration` or `ip`.

| Operator | Example |
|---|---|
| `+` | `2 + 2.5` |
| `-` | `0.2 - 0.11` |
| `*` | `4 * 5`, `60 * 1s` |
| `/` | `10 / 2`, `1h / 60` |
| `%` | `4 % 2` |
| `-` (negation) | `-1` |

The documented type matrices are compressed below as **left operand · right operand → result**. Every combination not listed is unsupported. In particular `string`, `boolean`, `binary`, `uid`, `smartscapeId`, `array` and `record` support no arithmetic operator at all.

**Addition `+`**

| Left | Right | Result |
|---|---|---|
| long | long | long |
| long | double | double |
| double | long / double | double |
| long / double | ip | ip |
| ip | long / double / ip | ip |
| timestamp | duration | timestamp |
| duration | timestamp | timestamp |
| duration | duration | duration |
| duration | timeframe | timeframe |
| timeframe | duration | timeframe |

**Subtraction `-`**

| Left | Right | Result |
|---|---|---|
| long | long | long |
| long | double | double |
| double | long / double | double |
| timestamp | timestamp | duration |
| timestamp | duration | timestamp |
| duration | duration | duration |
| timeframe | duration | timeframe |
| ip | long / double / ip | ip |

Note: `duration - timestamp` and `long/double - ip` are not supported (unlike addition, subtraction is not symmetric).

**Multiplication `*`**

| Left | Right | Result |
|---|---|---|
| long | long | long |
| long | double | double |
| double | long / double | double |
| long | duration | duration |
| double | duration | duration, rounded to full nanoseconds |
| duration | long | duration |
| duration | double | duration, rounded to full nanoseconds |

**Division `/`**

| Left | Right | Result |
|---|---|---|
| long | long | long (integer division, fractional part discarded) |
| long | double | double |
| double | long / double | double |
| duration | long / double | duration, rounded to full nanoseconds |
| duration | duration | double |

**Note:** `long / long` truncates: `10 / 4` gives `2`. Cast at least one operand with [`toDouble`](functions/conversion-and-casting-functions.md#todouble) (or use a double literal) to keep the fraction: `toDouble(10) / 4` or `10 / 4.0`.

**Modulo `%`**

| Left | Right | Result |
|---|---|---|
| long | long | long |
| long | double | double |
| double | long / double | double |
| duration | duration | duration |

**Arithmetic negation (unary `-`)**: supported for `long` (→ long), `double` (→ double) and `duration` (→ duration).

**Not documented:** behavior on long overflow and on division/modulo by zero. Do not assume a result; guard explicitly (for example with `if(divisor != 0, ...)`) if it matters.

```dql
data record(start = toTimestamp("2024-09-04T12:00:00Z"), stop = toTimestamp("2024-09-04T12:30:00Z"))
| fieldsAdd elapsed = stop - start          // duration (30 min)
| fieldsAdd later = start + 2h              // timestamp
| fieldsAdd ratio = elapsed / 1h            // double -> 0.5
| fieldsAdd half = elapsed / 2              // duration (15 min)
| fieldsAdd intDiv = 7 / 2, dblDiv = 7 / 2.0 // 3, 3.5
```

## Comparison operators

| Operator | Example |
|---|---|
| `<` | `8 < 9`, `now()-1m < now()` |
| `<=` | `4 <= 5` |
| `>` | `5 > 4`, `"a" > "A"` |
| `>=` | `4 >=4` |

`<`, `<=`, `>`, `>=` return `true`/`false` for supported type pairs and **`null` for every unsupported pair** (no error).

| Supported pairs (either order) | Notes |
|---|---|
| long / double with long / double | Numeric comparison across both numeric types |
| string with string | Example `"a" > "A"` is `true` |
| timestamp with timestamp | |
| duration with duration | |
| ip with ip | |
| smartscapeId with smartscapeId | See ambiguity note below |

Not orderable (always `null`): `boolean`, `timeframe`, `binary`, `uid`, `array`, `record`, and any mixed-type pair other than long/double.

**Note (doc ambiguity):** in the official matrix the SmartscapeId row's checkmark sits in the Record column. This is most likely a column misalignment meaning smartscapeId-to-smartscapeId; comparing a smartscapeId with a record is not a meaningful operation.

## Equality operators

| Operator | Example |
|---|---|
| `==` | `2 == 2` |
| `!=` | `1 != 2` |

Rules:

- If either operand is `null`, the result is `null` — including `null == null` → `null`. Use [`isNull`](functions/boolean-functions.md#isnull) / [`isNotNull`](functions/boolean-functions.md#isnotnull) to test for null.
- For comparable type pairs, the result is `true`/`false`.
- For non-comparable type pairs, `==` returns `false` and `!=` returns `true` (not `null`, not an error).

Comparable pairs: long/double with long/double, and each of `string`, `boolean`, `timestamp`, `duration`, `timeframe`, `binary`, `ip`, `uid`, `smartscapeId`, `array`, `record` with the same type. Arrays are compared by value (only `==`/`!=` work on arrays).

**Note (doc ambiguity):** in the official matrix the checkmarks for SmartscapeId, Array and Record are shifted one column (SmartscapeId→Record, Array→SmartscapeId, Record→Array). Read as same-type equality; this is an interpretation.

Because `filter` drops records whose condition is `null`, a negative filter silently excludes records where the field is missing:

```dql
fetch logs
| filter log.source != "logsourcename"                 // drops records where log.source is null/missing
```

```dql
fetch logs
| filter isTrueOrNull(log.source != "logsourcename")   // keeps null/missing records too
```

Related null-aware helpers: [`isTrueOrNull`](functions/boolean-functions.md#istrueornull), [`isFalseOrNull`](functions/boolean-functions.md#isfalseornull), [`isNull`](functions/boolean-functions.md#isnull), [`isNotNull`](functions/boolean-functions.md#isnotnull).

## Logical operators

| Operator | Meaning | Example (`true`) |
|---|---|---|
| `not` | Negation | `not 2==1` |
| `and` | `true` only if both operands are `true` | `not 2==1 and 1<2` |
| `or` | `true` if at least one operand is `true` | `1 < 2 or 1 > 2` |
| `xor` | `true` if exactly one operand is `true` | `1 < 2 xor 1 > 2` |

Three-valued logic (`true`, `false`, `null`):

| A | B | A `and` B | A `or` B | A `xor` B |
|---|---|---|---|---|
| true | null | null | true | null |
| false | null | false | null | null |
| null | true | null | true | null |
| null | false | false | null | null |
| null | null | null | null | null |

`not null` → `null`. Non-null combinations follow standard Boolean logic. Note that `xor` with any `null` operand is always `null`.

## Iterative expressions

Iterative expressions apply an expression to every element of an array without `expand`ing it into separate records.

- Append `[]` to an array (field or any array expression) to iterate: `myArray[]`.
- For arrays of records, `myArray[][fieldName]` iterates and extracts the field; for nested arrays, `myArray[][0]` iterates along one dimension.

Evaluation steps:

1. All `[]` references determine which arrays drive the iteration.
2. Iteration length = size of the referenced array(s). If several arrays are referenced they must have equal length, otherwise the result is `null`.
3. The expression is evaluated per index `i`, substituting the `i`-th element of each referenced array.
4. Per-index results go to the enclosing iterative function — or to `iCollectArray()` if there is none.

**Implicit wrapping:** an iterative expression outside an explicit iterative function is wrapped in `iCollectArray()`. These are equivalent:

```dql
| fieldsAdd a[] * b[]
```

```dql
| fieldsAdd iCollectArray(a[] * b[])
```

```dql
data record(a = array(1, 2, 3), b = array(10, 20, 30)),
     record(a = array(1, 2, 3), b = array(10, 20)),
     record(a = array(1, 2, 3), b = null)
| fieldsAdd a[] * b[]
```

| a | b | a[] * b[] |
|---|---|---|
| `[1, 2, 3]` | `[10, 20, 30]` | `[10, 40, 90]` |
| `[1, 2, 3]` | `[10, 20]` | `null` (length mismatch) |
| `[1, 2, 3]` | `null` | `null` |

### iAny
Evaluates an iterative Boolean expression across elements.

**Syntax**
```
iAny(iterativeBooleanExpression)
```

**Returns:** `true` if the expression is `true` for at least one element; `false` if never `true` (non-boolean per-element values count as `false`); `null` if all elements are `null`.

**Notes:**
- Records whose array is entirely `null` never pass `filter iAny(...)`, regardless of where `not` is placed.
- "None match": `not iAny(x[] == v)`. "Some element does not match": `iAny(not x[] == v)`.
- "All elements of `needle` are in `haystack`": `not iAny(not in(needle[], haystack))` (uses the [`in`](functions/general-functions.md#in) function, not the subquery operator).

```dql
data record(a = array(1, 2, 3)), record(a = array(4, 5, 6))
| fieldsAdd iAny(a[] >= 4)          // -> false, true
```

```dql
data record(a = array(record(b = 1), record(b = 2), record(b = 3))),
     record(a = array(record(b = 4), record(b = 5), record(b = 6)))
| fieldsAdd iAny(a[][b] >= 4)       // -> false, true
```

```dql
data record(technologies = array("Java", "Python")),
     record(technologies = array("Go", "Rust")),
     record(technologies = array(null, null))
| fieldsAdd no_java      = not iAny(technologies[] == "Java"),
            any_but_java = iAny(not technologies[] == "Java")
```

| technologies | no_java | any_but_java |
|---|---|---|
| `[Java, Python]` | `false` | `true` |
| `[Go, Rust]` | `true` | `true` |
| `[null, null]` | `null` | `null` |

```dql
data record(needle = array(1, 2), haystack = array(1, 2, 3)),
     record(needle = array(3, 4), haystack = array(1, 2, 3))
| fieldsAdd not iAny(not in(needle[], haystack))   // -> true, false
```

### iCollectArray
Collects the per-element results of an iterative expression into a new array.

**Syntax**
```
iCollectArray(iterativeExpression)
```

**Returns:** array. `null` if the expression cannot be evaluated (referenced arrays differ in length, or a referenced array is `null`).

**Notes:**
- Place `iCollectArray()` explicitly *inside* a consuming function such as `arraySum(...)`; otherwise the implicit wrapper encloses the outer function instead.
- Inside `if(...)`, wrap the iterative part explicitly; otherwise the whole `if()` is evaluated per element and yields `null` when the arrays are missing or of unequal size.

```dql
data record(a = array(1, 2, 3), b = array(10, 20, 30))
| fieldsAdd iCollectArray(a[] + b[])               // -> [11, 22, 33]
```

```dql
data record(services = array(record(name = "auth",    latency = 12),
                             record(name = "gateway", latency = 8),
                             record(name = "cache",   latency = 5)))
| fieldsAdd total_latency = arraySum(iCollectArray(services[][latency]))   // -> 25
| fieldsAdd service_names = iCollectArray(services[][name])               // -> [auth, gateway, cache]
```

```dql
data record(a = array(1, 2, 3), b = array(10, 20, 30)),
     record(a = array(1, 2, 3), b = null)
| fieldsAdd c = if(isNotNull(b), iCollectArray(a[] * b[]), else: a)
// -> [10, 40, 90] ; [1, 2, 3]
```

### iIndex
Returns the 0-based integer index of the current element inside an iterative expression.

**Syntax**
```
iIndex()
```

**Returns:** integer index (0-based).

**Notes:** only valid in an expression that contains at least one `[]` iteration.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd a_indexed = record(value = a[], index = iIndex())
// -> [{value:2,index:0}, {value:3,index:1}, ...]
```

```dql
data record(a = array(2, 3, 7, 7, 1))
| fields a = record(value = a[], index = iIndex())
| expand a
| fields index = a[index], value = a[value]
// -> one row per element: (0,2), (1,3), (2,7), (3,7), (4,1)
```

**Note:** older docs also listed `iSum`, `iMin`, `iMax`, `iAvg`; the current operators page documents only `iAny`, `iCollectArray` and `iIndex`.

## in
Subquery comparison operator: checks whether the value of the left-side expression occurs in the list of values returned by a DQL subquery on the right side.

**Syntax**
```
expression in [execution block]
```

| Side | Type | Req. | Constraints |
|---|---|---|---|
| left | expression | yes | A field identifier or an expression. |
| right | execution block (subquery in `[ ]`) | yes | Must return a single field providing the list of values. |

**Notes:**
- Subquery limits (row count, timeout) are not documented on this page.
- Not to be confused with the [`in`](functions/general-functions.md#in) *function* (`in(value, array)`), which tests membership in an array.

```dql
timeseries avg(dt.host.cpu.usage), filter:dt.entity.host in [fetch dt.entity.host
 | fieldsAdd tags
 | expand tags
 | filter tags == "ServiceNow" | fields id]
```

## Time alignment (@)
Rounds a timestamp down to the start of the given time unit.

**Syntax**
```
[timestamp|duration|calendarDuration] @ unit
```

**Left side**
- A `timestamp` expression, a `duration` expression, or a calendar duration.
- Omitted: `now()` is used — `@h` equals `now()@h` (start of the current hour).
- A duration or calendar duration is an offset to `now()`: `-2M@M` equals `(now() - 2M)@M`.

**Right side (unit)**
- Any DQL duration unit, e.g. `s`, `m`, `h`, or a calendar unit `d`, `w`, `M`, `q`, `y` (see [Duration](data-types.md#duration)).
- Duration units `h`, `m`, `s`, `ms`, `us`, `ns` accept a factor, e.g. `@3h` (no factor = `1`). Allowed factors:
  - `h`: divisors of 24 — `1h`, `2h`, `3h`, `4h`, `6h`, `8h`, `12h`, `24h`. `@24h` is similar to `@1d` but can differ across daylight-saving changes.
  - `m`, `s`: divisors of 60 — `1`, `2`, `3`, `4`, `5`, `6`, `10`, `12`, `15`, `20`, `30`, `60`.
  - `ms`, `us`, `ns`: divisors of 1000.
- Week: `w` uses the first day of the week from the configured locale. Explicit start day: `w0` (Sunday), `w1` (Monday), `w2` (Tuesday), `w3` (Wednesday), `w4` (Thursday), `w5` (Friday), `w6` (Saturday), `w7` (Sunday).

Examples, assuming now = Wednesday 2024-09-04 14:47:05+02:00:

| Modifier | Meaning | Result |
|---|---|---|
| `-2h@h` | 2 hours ago, aligned to the hour | 2024-09-04 12:00:00+02:00 |
| `-1d@d` | Yesterday, aligned to the day | 2024-09-03 00:00:00+02:00 |
| `-7d@d` | 7 days ago, aligned to the day | 2024-08-28 00:00:00+02:00 |
| `@w0` | Start of week (Sunday) | 2024-09-01 00:00:00+02:00 |
| `@w1` | Start of week (Monday) | 2024-09-02 00:00:00+02:00 |
| `@M` | Start of this month | 2024-09-01 00:00:00+02:00 |
| `-1M@M` | Start of last month | 2024-08-01 00:00:00+02:00 |
| `@q` | Start of this quarter | 2024-07-01 00:00:00+02:00 |
| `@y` | Start of this year | 2024-01-01 00:00:00+01:00 |

```dql
fetch logs, from: -1d@d, to: @d    // all of yesterday
```

## Search (~)
Matches the value of an expression against a search string. Case-insensitive (except for smartscapeId), token-based, supports `*` wildcards.

**Syntax**
```
expression ~ "string literal"
```

- **Left side:** any expression; behavior depends on its type (below).
- **Right side:** a string literal, with or without `*` wildcards, e.g. `content ~ "error"`, `user ~ "*dynatrace.com"`. At most 64 wildcards; consecutive wildcards (`**`) are not supported.

**Returns:** `boolean` — `true` on match, otherwise `false`.

**Without wildcards**, by left-side type:

| Left type | Behavior |
|---|---|
| string | Matches if the search string equals a whole token of the string (case-insensitive). `"Hello World" ~ "world"` → `true`; `"HelloWorld" ~ "world"` → `false`. |
| long, double, smartscapeId, ip, uid | Matches only if the value's string representation equals the search string exactly (no tokenization). smartscapeId match is case-sensitive. |
| array | `true` if at least one element matches. |
| record | `true` if any (nested) field name or value matches. |
| boolean, timestamp, duration, binary | Always `false`. |

**With wildcards**, by left-side type:

| Left type | Behavior |
|---|---|
| string | `true` if at least one token matches the pattern. |
| array | `true` if an element matches. |
| record | `true` if a nested field name or value matches. |
| any other type (long, double, smartscapeId, ip, uid, boolean, timestamp, duration, binary) | Always `false` — patterns work only on strings. |

Edge cases:

| Value (type) | Search | Result | Why |
|---|---|---|---|
| `"helloWorld"` (string) | `~"World"` | `false` | No separator, so one token |
| `"192.168.0.7"` (string) | `~"192"` | `true` | String is tokenized into four tokens |
| `192.168.0.7` (ip) | `~"192"` / `~"192.168.0.7"` | `false` / `true` | Non-strings need an exact match |
| `SmartscapeId("HOST", 1)` | `~"host-0000000000000001"` | `false` | Case-sensitive for smartscapeId |
| `record(firstName="John",lastName="Doe")` | `~"lastName"` / `~"name"` | `true` / `false` | Field names searched as whole tokens |
| `"There was an NoAuthenticationError"` | `~"authentication*"` | `false` | Wildcard pattern applies per token, prefix must start the token |
| `"hello world"` | `~"*ow*"` | `false` | Tokens `hello`, `world` contain no `ow` |
| `array(1,2,3,5,8,13)` | `~"3"` | `true` | Element `3` auto-converted |
| `true` (boolean), `1h` (duration) | `~"true"`, `~"1h"` | `false` | Unsupported types |

```dql
fetch logs
| filter content ~ "timeout" or content ~ "*exception"
```

## Common mistakes

- `filter field != "x"` expecting null/missing records to be kept → `filter isTrueOrNull(field != "x")`.
- `filter field == null` → `filter isNull(field)` (`== null` always yields `null`).
- `count / total` with two longs expecting a fraction → `toDouble(count) / total`.
- `duration - timestamp` → `timestamp - duration` (result timestamp) or `timestamp - timestamp` (result duration).
- Comparing mixed types such as `"5" > 3` (yields `null`) → convert first, e.g. `toLong("5") > 3`.
- `myArray == "x"` to test membership (non-comparable → `false`) → `in("x", myArray)` or `iAny(myArray[] == "x")`.
- `now() - 1d@d` expecting "yesterday at midnight" of the full expression → `-1d@d` or `(now() - 1d)@d` (`@` binds tighter than `-`).
- `@7m` or `@5h` → only divisors of 60 (minutes/seconds) or 24 (hours) are allowed.
- `ip ~ "192.168.*"` on an ip-typed field (always `false`) → `toString(ip) ~ "192.168.*"`, or use [network functions](functions/network-functions.md).
- `content ~ "**err"` → single `*` only; consecutive wildcards are unsupported.
- `arraySum(a[] * 2)` (implicit `iCollectArray` wraps the outer call) → `arraySum(iCollectArray(a[] * 2))`.
- `iAny(...)` on an all-null array expecting `false` → it returns `null`; handle with `isFalseOrNull(iAny(...))` if needed.
