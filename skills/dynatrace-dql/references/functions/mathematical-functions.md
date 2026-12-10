# Mathematical functions

Use this file for numeric calculations in DQL expressions: rounding (`round`, `ceil`, `floor`), bucketing (`bin`, `range`), logarithms/powers, trigonometry, constants, and `random`. Most entries document that a `null` input yields `null`; where the docs are silent, this is not stated below.

## Contents
- [Choosing a rounding or bucketing function](#choosing-a-rounding-or-bucketing-function)
- [abs](#abs) · [acos](#acos) · [asin](#asin) · [atan](#atan) · [atan2](#atan2)
- [bin](#bin) · [ceil](#ceil) · [cos](#cos) · [cosh](#cosh) · [cbrt](#cbrt)
- [degreeToRadian](#degreetoradian) · [e](#e) · [exp](#exp) · [floor](#floor) · [hypotenuse](#hypotenuse)
- [log](#log) · [log1p](#log1p) · [log10](#log10) · [pi](#pi) · [power](#power)
- [radianToDegree](#radiantodegree) · [random](#random) · [range](#range) · [round](#round) · [signum](#signum)
- [sin](#sin) · [sinh](#sinh) · [sqrt](#sqrt) · [tan](#tan) · [tanh](#tanh)
- [Common mistakes](#common-mistakes)

## Choosing a rounding or bucketing function

| Need | Use | Example result |
|---|---|---|
| Nearest integer / N decimals | `round(x [, decimals: n])` | `round(0.55, decimals: 1)` -> `0.6` |
| Round up / down to integer | `ceil(x)` / `floor(x)` | `ceil(-0.5)` -> `0`, `floor(-0.5)` -> `-1` |
| Group values or timestamps into fixed-size buckets (bucket start) | `bin(x, interval [, at: offset])` | `bin(27, 10)` -> `20` |
| Same, but return bucket start and end | `range(x, interval [, at: offset])` | `range(27, 10)` -> `{start: 20, end: 30}` |
| Align a timestamp to a time unit | `@` operator (see [operators](../operators.md)) | - |
| Time buckets in aggregations | `bin` with [`summarize`](../commands/aggregation-commands.md#summarize) `by:`, or [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries) | - |

## abs
Absolute value.

**Syntax**
```
abs(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration | yes | - | Value whose absolute value is computed. |

**Returns:** `double`, `long`, or `duration` (follows the input). `null` for `null` input.

```dql
data record(x = -42.13), record(x = 0), record(x = 6.8545)
| fieldsAdd abs(x)
// -> 42.13, 0, 6.8545
```

## acos
Arc cosine; result in radians in the range `0.0` to pi.

**Syntax:** `acos(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `acos(-1)` -> `3.1416`, `acos(1)` -> `0`.

## asin
Arc sine; result in radians in the range -pi/2 to pi/2.

**Syntax:** `asin(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `asin(1)` -> `1.5708`.

## atan
Arc tangent; result in radians in the range -pi/2 to pi/2.

**Syntax:** `atan(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `atan(1)` -> `0.7854`.

## atan2
Angle theta (radians) of the polar form of rectangular coordinates.

**Syntax**
```
atan2(ordinate, abscissa)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| ordinate | double, long | yes | - | Ordinate (y) coordinate. |
| abscissa | double, long | yes | - | Abscissa (x) coordinate. |

**Returns:** `double`; `null` if either argument is `null`. Note the order: ordinate first. `atan2(2, 3)` -> `0.588`.

## bin
Rounds values down to a multiple of `interval`, optionally shifted by an offset. Collapses scattered values into a small set of bucket keys; commonly used in `summarize ..., by:`.

**Syntax**
```
bin(expression, interval)
bin(expression, interval, at: offset)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | timestamp, long, double, duration | yes | - | Value to align. |
| interval | duration, double, long | yes | - | Bucket size. Must be statically evaluated (a constant, not a per-record field). |
| at | timestamp, number, duration | no | `0` | Offset by which bucket boundaries are shifted. |

**Returns:** `double`, `long`, `duration`, or `timestamp` (follows the input).

**Notes:**
- Always rounds **down** (toward negative infinity): `bin(-42.13, 10)` -> `-50`.
- Numeric buckets are multiples of `interval` (shifted by `at`, default `0`); in the documented timestamp examples `bin(timestamp, 1d)` yields midnight UTC.
- `at` shifts the grid: `bin(0, 10, at:5)` -> `-5`; `bin(timestamp, 1d, at: 12h)` aligns to noon UTC.

```dql
data record(x = -42.13), record(x = 0), record(x = 6.8545), record(x = 27)
| fieldsAdd bin(x, 10), bin(x, 10, at:5)
```

| x | bin(x, 10) | bin(x, 10, at:5) |
|---|---|---|
| `-42.13` | `-50` | `-45` |
| `0` | `0` | `-5` |
| `6.8545` | `0` | `5` |
| `27` | `20` | `25` |

```dql
data record(timestamp = toTimestamp("2022-12-24T18:13:23.672-0400"))
| fieldsAdd bin(timestamp, 1m), bin(timestamp, 1d), bin(timestamp, 1d, at: 12h)
// -> 2022-12-24T22:13:00.000Z, 2022-12-24T00:00:00.000Z, 2022-12-24T12:00:00.000Z
```

```dql
fetch logs
| summarize count(), by:{ bucket = bin(timestamp, 5m) }
```

## ceil
Smallest integer value greater than or equal to the input (rounds up).

**Syntax:** `ceil(expression)` — expression: double, long (required).
**Returns:** `double` or `long`, same type as the input; `null` for `null` input. `ceil(-0.5)` -> `0`, `ceil(0.5)` -> `1`.

## cos
Cosine of an angle in radians.

**Syntax:** `cos(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `cos(pi())` -> `-1`.

## cosh
Hyperbolic cosine.

**Syntax:** `cosh(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `cosh(1)` -> `1.5431`.

## cbrt
Real cube root.

**Syntax:** `cbrt(expression)` (documented as `cbrt (numeric_expression)`) — expression: double, long (required).
**Returns:** `double`. Negative inputs are allowed: `cbrt(-8)` -> `-2`.

## degreeToRadian
Converts degrees to radians.

**Syntax:** `degreeToRadian(expression)` — expression: double, long (required), angle in degrees.
**Returns:** `double`; `null` for `null` input. `degreeToRadian(180)` -> `3.1416`.

## e
Euler's number.

**Syntax:** `e()` — no parameters.
**Returns:** `double` (`2.7183`).

## exp
Exponential function e^x.

**Syntax:** `exp(expression)` — expression: double, duration, long (required).
**Returns:** `double`. `exp(1)` -> `2.7183`, `exp(4)` -> `54.5982`.

## floor
Largest integer value less than or equal to the input (rounds down).

**Syntax:** `floor(expression)` — expression: double, long (required).
**Returns:** `double` or `long`, same type as the input; `null` for `null` input. `floor(-0.5)` -> `-1`, `floor(0.5)` -> `0`.

## hypotenuse
Returns `sqrt(x^2 + y^2)`.

**Syntax**
```
hypotenuse(x, y)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| x | double, long | yes | - | Length of the first leg (cathetus). |
| y | double, long (inferred) | yes | - | Length of the second leg; not listed in the docs' parameter table but used in syntax and examples. |

**Returns:** `double`; `null` for `null` input. `hypotenuse(3, 4)` -> `5`.

## log
Natural logarithm (base e).

**Syntax:** `log(expression)` — expression: double, long (required).
**Returns:** `double`. `log(e())` -> `1`, `log(1)` -> `0`, **`log(0)` -> `null`**.

## log1p
Natural logarithm of `1 + x`.

**Syntax:** `log1p(expression)` — expression: double, long (required).
**Returns:** `double`. `log1p(0)` -> `0`, `log1p(6.8545)` -> `2.0611`.

## log10
Base-10 logarithm.

**Syntax:** `log10(expression)` — expression: double, long (required).
**Returns:** `double`. `log10(100)` -> `2`.

## pi
The constant pi.

**Syntax:** `pi()` — no parameters.
**Returns:** `double` (`3.1416`).

## power
Raises `base` to `exponent`.

**Syntax**
```
power(base, exponent)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| base | double, long | yes | - | Base. |
| exponent | double, long | yes | - | Exponent. |

**Returns:** `double`, even for integer inputs. `power(2, 4)` -> `16`, `power(3, 5)` -> `243`.

## radianToDegree
Converts radians to degrees.

**Syntax:** `radianToDegree(expression)` (documented as `radianToDegree(numeric_expr)`) — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `radianToDegree(pi())` -> `180`.

## random
Generates a random `double` in the range `[0.0, 1.0)` (0.0 inclusive, 1.0 exclusive).

**Syntax**
```
random()
```

**Returns:** `double`.

**Notes:**
- Not deterministic: each evaluation and each query run yields different values; no seed parameter is documented.
- For whole-number buckets in `[0, n)`, combine with `floor`, e.g. `floor(random() * 10)` (still a `double`).

```dql
data record()
| fieldsAdd random()
// -> e.g. 0.563
```

## range
Like `bin`, but returns the whole bucket as a record with `start` and `end` instead of only the lower bound.

**Syntax**
```
range(expression, interval [, at])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | numeric, timestamp, or duration expression | yes | - | Value to align into buckets (named `expressions` in the docs table). |
| interval | numeric or duration expression | yes | - | Bucket size. |
| at | expression | no | `0` (numbers), epoch (timestamps) | Start value of the bucket grid. |

**Returns:** `record` with fields `start` and `end` (end = start + interval).

```dql
data record(x = -42.13), record(x = 0), record(x = 27)
| fieldsAdd range(x, 10), range(x, 10, at: 5)
```

| x | range(x, 10) | range(x, 10, at:5) |
|---|---|---|
| `-42.13` | start `-50`, end `-40` | start `-45`, end `-35` |
| `0` | start `0`, end `10` | start `-5`, end `5` |
| `27` | start `20`, end `30` | start `25`, end `35` |

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd range(timestamp, 1d)
// -> {start: 2019-08-01T00:00:00.000Z, end: 2019-08-02T00:00:00.000Z}
```

## round
Rounds to the nearest integer, or to `decimals` places after the decimal point.

**Syntax**
```
round(expression [, decimals])
```
Pass the second argument by name: `round(x, decimals: 1)`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long | yes | - | Value to round. |
| decimals | long | no | none (rounds to nearest integer) | Number of places after the decimal point. |

**Returns:** `double` or `long`, same type as the input (a `double` input stays `double` even with no `decimals`).

**Notes:**
- Documented tie results: `round(0.5)` -> `1`, `round(-0.5)` -> `0`, `round(0.55, decimals: 1)` -> `0.6`.
- Negative `decimals` are not documented.

```dql
data record(x = -0.5), record(x = 0), record(x = 0.5), record(x = 0.55)
| fieldsAdd round(x), round(x, decimals: 1)
```

| x | round(x) | round(x, decimals:1) |
|---|---|---|
| `-0.5` | `0` | `-0.5` |
| `0.5` | `1` | `0.5` |
| `0.55` | `1` | `0.6` |

## signum
Sign of the input: `-1`, `0`, or `1`.

**Syntax:** `signum(expression)` — expression: double, long (required).
**Returns:** `double` or `long`, same type as the input; `null` for `null` input. `signum(-42.13)` -> `-1`.

## sin
Sine of an angle in radians.

**Syntax:** `sin(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `sin(pi() / 2)` -> `1`.

## sinh
Hyperbolic sine.

**Syntax:** `sinh(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `sinh(1)` -> `1.1752`.

## sqrt
Positive square root.

**Syntax:** `sqrt(expression)` — expression: double, long (required).
**Returns:** `double`. `sqrt(81)` -> `9`; **negative input returns `null`** (`sqrt(-14)` -> `null`).

## tan
Tangent of an angle in radians.

**Syntax:** `tan(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `tan(pi() / 4)` -> `1`.

## tanh
Hyperbolic tangent.

**Syntax:** `tanh(expression)` — expression: double, long (required).
**Returns:** `double`; `null` for `null` input. `tanh(1)` -> `0.7616`.

## Common mistakes
- Relying on a positional `round(x, 2)` -> prefer the named form used in the docs: `round(x, decimals: 2)`.
- Expecting `round` on a `double` to return a `long` -> the type is preserved; convert explicitly (see [conversion functions](conversion-and-casting-functions.md)).
- `bin(x, someField)` -> `interval` must be statically evaluated (constant).
- Expecting `bin` to round to the nearest bucket -> it always rounds down; negative values go to the lower multiple (`-42.13` -> `-50`).
- Expecting `bin(timestamp, 1d)` to align to local midnight -> documented results are UTC midnight; use `at:` to shift.
- Treating `sqrt`/`log` errors as failures -> invalid domains (`sqrt(-14)`, `log(0)`) return `null`; filter or `coalesce` them.
- Swapping `atan2` arguments -> order is `atan2(ordinate, abscissa)` (y, x).
- Passing degrees to `sin`/`cos`/`tan` -> convert with `degreeToRadian` first.
- Reproducible sampling with `random()` -> results are non-deterministic and unseeded.
