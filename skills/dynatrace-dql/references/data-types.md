# DQL data types

Use this file when you need the literal syntax, range/precision, constructor or conversion function of a DQL value type (boolean, long, double, timestamp, timeframe, duration, string, ip, uid, smartscapeId, array, record), or need to check what type a field has.

## Contents

- [Type system basics](#type-system-basics)
- [Primitive types](#primitive-types): [Boolean](#boolean), [Long](#long), [Double](#double), [Timestamp](#timestamp), [Timeframe](#timeframe), [Duration](#duration), [String](#string), [IpAddress](#ipaddress), [UID](#uid), [SmartscapeId](#smartscapeid)
- [Complex types](#complex-types): [Array](#array), [Record](#record)
- [Checking and converting types](#checking-and-converting-types)
- [Common mistakes](#common-mistakes)

## Type system basics

- DQL is strongly typed: functions and operators accept only their declared types. Which operators work on which type pairs (and what they return) is in [operators.md](operators.md#arithmetic-operators).
- A value gets its type from ingestion/parsing, from a casting/conversion function, or from literal notation in the query.
- Unsupported operator/type combinations do not raise errors in comparisons: ordering comparisons return `null`, `==` returns `false` ([details](operators.md#equality-operators)).

## Primitive types

### Boolean
Two values: `true` and `false`.

- **Literals:** `true`, `TRUE`, `false`, `FALSE`.
- **Conversion with [`toBoolean`](functions/conversion-and-casting-functions.md#toboolean):** strings `true`/`TRUE` → `true`, any other string → `false`; numeric `0` → `false`, any other number → `true`.
- **Expressions:** `a AND b`, `a OR b`, `a XOR b`, `NOT a` (three-valued with `null`, see [logical operators](operators.md#logical-operators)).

```dql
...
| fields toBoolean("true"), toBoolean("TrUe"), toBoolean("1"), toBoolean(3), toBoolean("test"), toBoolean(0)
```

### Long
Signed 64-bit integer: -2^63 to 2^63-1.

- **Literals:** decimal `-9223372036854775808` to `9223372036854775807`; hexadecimal `0x0` to `0xFFFFFFFFFFFFFFFF`.
- **Conversion:** [`toLong`](functions/conversion-and-casting-functions.md#tolong).
- `long / long` is integer division (fraction discarded); see [division](operators.md#arithmetic-operators).

```dql
...
| fields toLong("83457264009472472"), toLong(30), toLong(25.34)
```

### Double
64-bit IEEE 754 double-precision floating point.

- **Literals:** decimal `2.34`; scientific `2.4e2`.
- **Conversion:** [`toDouble`](functions/conversion-and-casting-functions.md#todouble) converts numeric values and expressions.

```dql
...
| fields toDouble("1234.5"), toDouble(4+3/2)    // note: 3/2 is long division -> 1, so the second value is 5.0
```

### Timestamp
A point in time with nanosecond precision.

- Most commonly used to set a custom query timeframe: `fetch logs, from:-2h, to:-20m`.
- **Create/convert:** [`toTimestamp`](functions/conversion-and-casting-functions.md#totimestamp) (e.g. from an ISO-8601 string), [`now`](functions/time-functions.md#now).
- **Arithmetic:** `timestamp ± duration` → timestamp; `timestamp - timestamp` → duration. Comparable with `==`, `<`, `>`, etc. Alignment with `@` (see [time alignment](operators.md#time-alignment-)).

```dql
...
| fields time = toTimestamp("2022-08-01T12:00:00+01:00")
| fieldsAdd time == now(), time > now()-10d, newTime = time + 3d
```

### Timeframe
An interval with a start and an end timestamp, both with nanosecond precision.

- **Create:** [`timeframe(from [, to])`](functions/time-functions.md#timeframe) — `from`/`to` accept timestamp, duration (offset from `now()`) or string; `to` defaults to `now()`. Convert with [`toTimeframe`](functions/conversion-and-casting-functions.md#totimeframe).
- **Access:** `tf[start]`, `tf[end]`.
- **Arithmetic:** `timeframe ± duration` → timeframe; `duration + timeframe` → timeframe. Only `==`/`!=` comparisons are supported.
- **Note:** to see nanoseconds in Notebooks, switch the result visualization to raw.

```dql
data record(tf = timeframe(from:now()-2h, to:now()))
| fields tf, tf[start], tf[end]
```

### Duration
A length of time (amount plus time unit), e.g. the span between two timestamps.

Time literals:

| Literal | Unit | Literal | Unit |
|---|---|---|---|
| `ns` | nanoseconds | `d` | days (see note) |
| `ms` | milliseconds | `w` | weeks |
| `s` | seconds | `M` | months |
| `m` | minutes | `q` | quarters |
| `h` | hours | `y` | years |

- `d` is treated as a calendar day in calculations; otherwise it represents `24h`.
- **Calendar durations** (`d`, `w`, `M`, `q`, `y`) can be used in calculations (e.g. `fetch logs, from: now()-1M+2w`) but **not as field values**.
- **Create from a number:** [`duration(value, unit)`](functions/time-functions.md#duration) — `unit` is a string such as `"ms"`, `"s"`, `"h"`.
- **Convert:** [`toDuration`](functions/conversion-and-casting-functions.md#toduration) interprets a number as nanoseconds.
- **Arithmetic:** duration ± duration, duration × / ÷ number (double results rounded to full nanoseconds), duration ÷ duration → double, duration % duration, unary `-`.

```dql
...
| fields     dur = 62
| fieldsAdd  dur_ms = duration(dur, unit:"ms")
| fieldsAdd  dur_ms > 50ms
```

```dql
...
| fields     dur = toDuration(62*1000000000*60*60*24)   // nanoseconds -> 62 days
| fieldsAdd  dur > 60d
```

```dql
fetch       logs
| filter    dt.entity.host == "HOST-DD5679D1A0C6426C"
| sort      timestamp desc
| limit     1
| fields    timestamp, age_message = now()-timestamp      // timestamp - timestamp -> duration
```

### String
A sequence of characters.

- **Literals:** double quotes, `"text"`. Escape an embedded `"` with `\`. Single quotes need no escaping.
- **Triple-quoted literals:** `"""someString"""` — no escaping needed inside, but the string cannot itself contain triple quotes (use a normal string or [`concat`](functions/string-functions.md#concat) then).
- **Conversion:** every DQL type converts to string with [`toString`](functions/conversion-and-casting-functions.md#tostring).
- Ordering comparisons (`<`, `>`) work between strings; there is no arithmetic on strings.

```dql
...
| fields toString(toBoolean(1)), toString(array(1,2,3)), toString(1), toString(toTimestamp(now())), toString(toIp("192.168.0.1"))
```

### IpAddress
An IPv4 or IPv6 address.

- **Create/convert:** [`toIp`](functions/conversion-and-casting-functions.md#toip); type check with [`asIp`](functions/conversion-and-casting-functions.md#asip). More functions in [network-functions.md](functions/network-functions.md).
- **Arithmetic:** `ip ± long/double/ip` → ip; `long/double + ip` → ip. Comparable with `==` and `<`/`>`.
- `~` on an ip matches only the full address string, never a prefix or wildcard ([search](operators.md#search-)).

### UID
Represents 64-bit and 128-bit identifiers.

- **Create:** [`uid64`](functions/conversion-and-casting-functions.md#uid64), [`uid128`](functions/conversion-and-casting-functions.md#uid128), [`toUid`](functions/conversion-and-casting-functions.md#touid); UUID form via [`uuid`](functions/conversion-and-casting-functions.md#uuid).
- `type(x, withSubtype:true)` reports `uid/uid64`, `uid/uid128` or `uid/uuid`.
- Only `==`/`!=` are supported (no ordering, no arithmetic).

### SmartscapeId
A Smartscape entity ID, stored as a type (alphanumeric, may contain underscores) plus a 128-bit identifier, written `{TYPE}-{IDENTIFIER}`, e.g. `HOST-0123456789ABCDEF`.

- **Convert from string:** [`toSmartscapeId`](functions/conversion-and-casting-functions.md#tosmartscapeid).
- **Construct:** [`smartscapeId(type, numericId)`](functions/conversion-and-casting-functions.md#smartscapeid) — `type` string, `numericId` long.
- No arithmetic. `~` matching is exact and case-sensitive.

```dql
data record(s = toSmartscapeId("HOST-0123456789ABCDEF"), t = smartscapeId("HOST", 0x123345))
```

## Complex types

### Array
An ordered sequence of values, accessed by 0-based index.

- **Create:** [`array(...)`](functions/array-functions.md#array), [`toArray`](functions/conversion-and-casting-functions.md#toarray).
- **Access:** `arr[0]`, `arr[4]`. Element-wise processing without `expand`: [iterative expressions](operators.md#iterative-expressions) (`arr[]`, `iAny`, `iCollectArray`).
- **Comparison:** only `==` (and `!=`) work directly on arrays; compare sizes etc. via [array functions](functions/array-functions.md).

```dql
...
| fieldsAdd int_array = array(1,2,2,3,4,5)
| fields first_element = int_array[0], fifth_element = int_array[4]
```

```dql
...
| fields a=array(1,2), b=array(1,2,3), c=array("a","b"), d=toArray("c,d")
| fields a == b, arraySize(b) > arraySize(c)
```

### Record
A set of key-value pairs; values may be of any DQL type (including nested records/arrays).

- **Create:** [`record(expression, ...)`](functions/record-functions.md#record). Other helpers in [record-functions.md](functions/record-functions.md).
- **Access:** `rec[key]`, nested `rec[a][b]`.
- **From parsing:** parsing JSON or key-value strings with [`parse`](commands/extraction-and-parsing-commands.md#parse) yields records. Record-producing DPL constructs: `STRUCTURE{matcher_expr, ...}:fieldname`, `JSON{matcher_expr, ...}:fieldname`, `KVP{matcher_expr, ...}:fieldname`, `$subpattern:fieldname`.

```dql
...
| fields person = record({name="john", age=33, address=record({city="Atlanta", pcode="30308"})})
| fields person[name], person[address][pcode]
```

```dql
...
| fields str = "name=\"john\"; age=33; city=\"Atlanta\""
| parse str, "KVP{LD:key'='(LONG:valueLong | STRING:valueStr)'; '?}:person"
| fields person[name], person[age], person[city]
```

```dql
...
| fields str = "{\"type\":\"update\",\"host\":\"CI_preprod_1\",\"version\":\"10.2.2367\"}"
| parse str, "JSON:event"
| fields event[type], event[host], event[version]
```

## Checking and converting types

All functions below are in [conversion-and-casting-functions.md](functions/conversion-and-casting-functions.md).

| Goal | Function family | Behavior |
|---|---|---|
| Inspect a type | [`type(expression [, withSubtype])`](functions/conversion-and-casting-functions.md#type) | Returns a string such as `long`, `double`, `string`, `boolean`, `timestamp`, `duration`, `timeframe`, `ip`, `uid`, `array`, `record`; with `withSubtype:true` e.g. `ip/ipv4`, `uid/uid64`. |
| Assert/cast without converting | `as*` (e.g. [`asLong`](functions/conversion-and-casting-functions.md#aslong), [`asString`](functions/conversion-and-casting-functions.md#asstring), [`asTimestamp`](functions/conversion-and-casting-functions.md#astimestamp)) | Returns the value if it already has the target type, `null` otherwise. Typical after `parse` on loosely typed fields. |
| Convert | `to*` (e.g. [`toLong`](functions/conversion-and-casting-functions.md#tolong), [`toDouble`](functions/conversion-and-casting-functions.md#todouble), [`toString`](functions/conversion-and-casting-functions.md#tostring), [`toTimestamp`](functions/conversion-and-casting-functions.md#totimestamp), [`toDuration`](functions/conversion-and-casting-functions.md#toduration), [`toIp`](functions/conversion-and-casting-functions.md#toip), [`toUid`](functions/conversion-and-casting-functions.md#touid), [`toSmartscapeId`](functions/conversion-and-casting-functions.md#tosmartscapeid)) | Actually converts between types (e.g. string → long). |
| Test for null | [`isNull`](functions/boolean-functions.md#isnull), [`isNotNull`](functions/boolean-functions.md#isnotnull) | `== null` never returns `true`. |

## Common mistakes

- `10 / 4` expecting `2.5` → `10 / 4.0` or `toDouble(10) / 4` (long/long is integer division).
- Storing a calendar duration as a field value (`fields x = 1M`) → calendar durations (`d`, `w`, `M`, `q`, `y`) are for calculations only; use fixed units (`h`, `m`, `s`, ...) for values.
- `toDuration(62)` expecting 62 seconds → `toDuration` takes nanoseconds; use `duration(62, unit:"s")`.
- `"5" > 3` (string vs long, yields `null`) → `toLong("5") > 3`.
- `asLong("42")` expecting `42` → `as*` does not convert strings; use `toLong("42")`.
- Field `x == null` → `isNull(x)`.
- `arr1 < arr2` or `record1 > record2` → not supported; only `==`/`!=` on arrays and records.
- A triple-quoted literal containing `"""` → use a normal escaped string or `concat`.
