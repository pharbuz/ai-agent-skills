# Aggregation functions

Use this file when writing the aggregation expressions inside [`summarize`](../commands/aggregation-commands.md#summarize), [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries) or [`timeseries`](../commands/metric-commands.md#timeseries): what each function accepts, what it returns, and how it treats nulls and mixed types.

## Contents

- [Where each function can be used](#where-each-function-can-be-used)
- [Input/output types for homogeneous data](#inputoutput-types-for-homogeneous-data)
- [Choosing between similar functions](#choosing-between-similar-functions)
- [avg](#avg) · [collectArray](#collectarray) · [collectDistinct](#collectdistinct) · [correlation](#correlation) · [count](#count)
- [countDistinct](#countdistinct) · [countDistinctApprox](#countdistinctapprox) · [countDistinctExact](#countdistinctexact) · [countIf](#countif)
- [max](#max) · [median](#median) · [min](#min) · [percentile](#percentile) · [percentiles](#percentiles) · [percentileFromSamples](#percentilefromsamples) · [percentRank](#percentrank)
- [stddev](#stddev) · [sum](#sum) · [takeAny](#takeany) · [takeFirst](#takefirst) · [takeLast](#takelast) · [takeMax](#takemax) · [takeMin](#takemin) · [variance](#variance)
- [Common mistakes](#common-mistakes)

## Where each function can be used

Every function on this page works in `summarize`. `makeTimeseries` and `timeseries` accept only a subset, with extra parameters (`default`, `rate`, and for `timeseries` also `filter`, `rollup`, `scalar`); see the command files for those signatures.

| Function | `summarize` | `makeTimeseries` | `timeseries` (metrics) |
|---|---|---|---|
| `sum`, `avg`, `min`, `max` | yes | yes | yes |
| `count` | yes (`count()`) | yes (`count([default] [, rate])`) | yes (`count(metric.key ...)`: number of distinct metric series per slot) |
| `countIf` | yes | yes | no |
| `median` | yes | yes | no |
| `percentile` | yes | yes | yes (histogram metrics; gauge/count need `rollup`) |
| `percentRank` | yes | yes | yes (histogram metrics; gauge/count need `rollup`) |
| `percentileFromSamples` | yes | yes | no |
| `countDistinctExact` | yes | yes | no |
| `countDistinctApprox` | yes | yes | no |
| `countDistinct` | yes (alias of `countDistinctApprox`) | not listed | Preview; for `cardinality`-type metrics |
| `percentiles`, `collectArray`, `collectDistinct`, `correlation`, `stddev`, `variance`, `takeAny`, `takeFirst`, `takeLast`, `takeMax`, `takeMin` | yes | not listed | not listed |

`start()` and `end()` are also available in `makeTimeseries`/`timeseries`, but only alongside another aggregation. In `summarize`, only `min`, `max`, `sum` and `avg` accept an iterative expression (e.g. `sum(series[])`) to combine timeseries arrays element-wise.

## Input/output types for homogeneous data

Result type when all aggregated values share one type (double & long counts as compatible). Column groups as documented: Numeric (double, long, double & long), Calculables (duration, timestamp), Clear ordering (boolean, string, array), Ambiguous ordering (timeframe, smartscapeId, record).

| In -> out | double | long | double & long | duration | timestamp | boolean | string | timeframe | smartscapeId | record | array |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `count()` / `countIf()` | long | long | long | long | long | long | long | long | long | long | long (number of arrays) |
| `sum()` / `avg()` | double | double | double | duration | null | null | null | null | null | null | null |
| `correlation()` / `stddev()` / `variance()` | double | double | double | null | null | null | null | null | null | null | null |
| `first()` / `last()` (takeFirst/takeLast) | same as input | same | same | same | same | same | same | same | same | same | same |

Rules:

- Mixing two types yields `null`, except allowed combinations such as `long` + `double`.
- An operation the function does not cover also yields `null` (e.g. `sum()` of booleans).
- `sum`/`avg`: numeric inputs -> `double` (even `long` + `long`); durations -> `duration`; numeric mixed with duration -> `null`.
- `min`/`max`: accept numeric, duration, timestamp, string and boolean. All-`long` input -> `long`; other numeric -> `double`; any other mix -> `null`. Strings compare lexicographically; `false < true`.
- `takeFirst`/`takeLast`: accept every type; return the first/last non-null value in the current order, with that value's own type.
- `takeMin`/`takeMax`/`takeAny`: accept every type, including non-homogeneous data (see entries).

## Choosing between similar functions

| Need | Use | Why |
|---|---|---|
| Distinct count on large/high-cardinality data | `countDistinctApprox` (= `countDistinct`) | Sketch-based (UltraLogLog), bounded memory; tunable `precision` |
| Exact distinct count, moderate cardinality | `countDistinctExact` | Exact, but warns at 100k distinct values and the query fails above 1M |
| One percentile of raw values | `percentile(expr, p)` | Single value; optional `weight` |
| Several percentiles in one pass | `percentiles(expr, p1, p2, ...)` | Returns an `array` |
| 50th percentile | `median(expr)` | Shorthand for `percentile(expr, 50)` |
| Percentile from pre-sampled arrays (e.g. `aggregation.duration_samples` on spans) | `percentileFromSamples(arr, p, originalCount: n)` | Input is an array of samples; `originalCount` restores the true population size |
| Fraction of values below X | `percentRank(expr, X)` | Inverse of `percentile`, returns 0.0-1.0 |
| Min/max of one homogeneous type | `min` / `max` | Typed result; `null` on mixed types |
| Min/max across mixed types | `takeMin` / `takeMax` | Works on non-homogeneous data |
| First/last non-null value by order | `takeFirst` / `takeLast` | Order-dependent: `sort` first |
| Any representative non-null value | `takeAny` | No ordering guarantee, cheapest intent |
| All values / distinct values as array | `collectArray` / `collectDistinct` | Max 131072 elements; `expand` flattens arrays |

## avg

Average of an expression over the records.

**Syntax**
```
avg(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, iterative expression | yes | | Values to average |

**Returns:** `double` or `duration`. Numeric mixed with duration -> `null`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize avg(a)   // -> 4
```

## collectArray

Collects the expression's values into an array. Element order is not guaranteed.

**Syntax**
```
collectArray(expression [, expand] [, maxLength])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | Values to collect |
| expand | boolean | no | not documented (example shows `false` keeps nesting) | `true` flattens array values into one flat array |
| maxLength | long | no | `131072` | Max result length, `1`-`131072` |

**Returns:** `array`.

```dql
data record(a = 2), record(a = array(3, 7)), record(a = array(7)), record(a = array(array(1)))
| summarize collectArray(a, expand: false),   // -> [2, [3, 7], [7], [[1]]]
            collectArray(a, expand: true)     // -> [2, 3, 7, 7, 1]
```

With `maxLength: 3` on values 2,3,7,7,1 the result was `[2, 3, 7]`.

## collectDistinct

Like `collectArray`, but keeps only distinct values. Element order is not guaranteed.

**Syntax**
```
collectDistinct(expression [, expand] [, maxLength])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | Values to collect |
| expand | boolean | no | not documented | `true` flattens arrays before deduplication |
| maxLength | long | no | `131072` | Max result length, `1`-`131072` |

**Returns:** `array`.

```dql
data record(a = 2), record(a = array(3, 7)), record(a = array(7)), record(a = array(array(1)))
| summarize collectDistinct(a, expand: false),  // -> [2, [3, 7], [7], [[1]]]
            collectDistinct(a, expand: true)    // -> [2, 3, 7, 1]
```

## correlation

Pearson correlation coefficient of two numeric expressions.

**Syntax**
```
correlation(expression1, expression2)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression1 | double, long | yes | | First series |
| expression2 | double, long | yes | | Second series |

**Returns:** `double`. If either input is constant, the covariance is zero, the coefficient divides by zero, and the result is `null`.

```dql
data record(a = 2, b = 14.55), record(a = 3, b = -6.13), record(a = 7, b = -77.2),
     record(a = 7, b = 99.99), record(a = 1, b = -6.13)
| summarize correlation(a, b)   // -> 0.0888
```

## count

Number of records.

**Syntax**
```
count()
```

**Returns:** `long`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize count()   // -> 5
```

## countDistinct

Alias for [`countDistinctApprox`](#countdistinctapprox) (same parameters and behavior).

**Syntax**
```
countDistinct(expression [, precision])
```

**Note:** in [`timeseries`](../commands/metric-commands.md#timeseries), `countDistinct(metric.key ...)` is a Preview aggregation for `cardinality`-type metrics.

## countDistinctApprox

Estimates the number of distinct values using the UltraLogLog (ULL) sketch, a HyperLogLog variant that needs less memory for the same error.

**Syntax**
```
countDistinctApprox(expression [, precision])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values whose distinct count is estimated |
| precision | long | no | `14` (range `3`-`16`, as documented for `makeTimeseries`) | Estimation precision |

**Returns:** `long`.

**Notes:**
- Standard relative error = `0.782/((2^precision)^(1/2))`, e.g. ~0.61% at precision 14, ~19.6% at precision 4. This is an expected/average error; individual estimates can deviate more.
- Low precision visibly distorts small counts (example below).

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize countDistinctApprox(a),                 // -> 4
            countDistinctApprox(a, precision: 4)    // -> 3
```

## countDistinctExact

Exact number of distinct values.

**Syntax**
```
countDistinctExact(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values to count distinctly |

**Returns:** `long`.

**Notes:**
- Emits a warning at 100k distinct values; the query fails above 1M distinct values. Use `countDistinctApprox` for unbounded cardinality.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize countDistinctExact(a)   // -> 4
```

## countIf

Number of records for which a condition is true.

**Syntax**
```
countIf(condition)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| condition | boolean | yes | | Records to count |

**Returns:** `long`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize countIf(a > 2)   // -> 3
```

## max

Maximum of an expression.

**Syntax**
```
max(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, timestamp, string, boolean, iterative expression | yes | | Values to compare |

**Returns:** `double`, `long`, `timestamp`, `duration`, `string` or `boolean`. `long` only when all inputs are `long`. Mixed types (other than double + long) -> `null`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize max(a)   // -> 7
```

## median

Median; shorthand for `percentile(expression, 50)`. Uses an exponential-histogram approximation (small relative error; may differ slightly from exact methods).

**Syntax**
```
median(expression [, weight])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, timestamp, boolean | yes | | Values |
| weight | double, long | no | `1` | Weight of each value; minimum `0` |

**Returns:** `boolean`, `double`, `duration` or `timestamp`.

```dql
fetch bizevents
| filter event.category == "/broker-service/v1/trade/buy"
| summarize median(amount)
```

## min

Minimum of an expression.

**Syntax**
```
min(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, string, timestamp, boolean, iterative expression | yes | | Values to compare |

**Returns:** `double`, `long`, `timestamp`, `duration`, `string` or `boolean`. Same typing and mixed-type rules as `max`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize min(a)   // -> 1
```

## percentile

A single percentile of an expression, computed with an exponential-histogram approximation (small relative error).

**Syntax**
```
percentile(expression, percentile [, weight])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, timestamp, boolean | yes | | Values |
| percentile | double, long | yes | | `0`-`100` |
| weight | double, long | no | `1` | Weight of each value; minimum `0` |

**Returns:** `double`, `boolean`, `duration` or `timestamp`.

```dql
fetch bizevents
| filter event.category == "/broker-service/v1/trade/buy"
| summarize percentile(amount, 90)
```

## percentiles

Several percentiles of one expression in one call; like `percentile` but returns an array.

**Syntax**
```
percentiles(expression, percentile, … [, weight])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration, timestamp, boolean | yes | | Values |
| percentile | double, long | yes (one or more) | | Each `0`-`100` |
| weight | double, long | no | `1` | Weight of each value; minimum `0` |

**Returns:** `array` (one element per requested percentile).

```dql
fetch bizevents
| filter event.category == "/broker-service/v1/trade/buy"
| summarize percentiles(amount, 90, 95, 99)
```

## percentileFromSamples

A percentile computed from array-valued sample fields (for example pre-aggregated span samples).

**Syntax**
```
percentileFromSamples(expression, percentile [, originalCount])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array | yes | | Sample array |
| percentile | double, long | yes | | `0`-`100` |
| originalCount | double, long | no | | Original element count the samples represent; minimum `0` |

**Returns:** `boolean`, `double`, `timestamp` or `duration`.

```dql
fetch spans
| filter isNotNull(aggregation.duration_samples) and isNotNull(aggregation.count)
| summarize p95 = percentileFromSamples(aggregation.duration_samples, 95, originalCount: aggregation.count)
```

## percentRank

Fraction of values below a given value (inverse of `percentile`), between `0.0` and `1.0`.

**Syntax**
```
percentRank(expression, value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, duration | yes | | Values |
| value | double, long, duration | yes | | Threshold to rank |

**Returns:** `double`.

```dql
fetch bizevents
| filter event.category == "/broker-service/v1/trade/buy"
| summarize percentRank(amount, 5000)
```

## stddev

Standard deviation of a numeric expression.

**Syntax**
```
stddev(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long | yes | | Values |

**Returns:** `double`. Non-numeric input -> `null`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize stddev(a)   // -> 2.5298
```

## sum

Sum of an expression.

**Syntax**
```
sum(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, duration, long | yes | | Values to add |

**Returns:** `double` (numeric input, including all-`long`) or `duration`. Numeric mixed with duration -> `null`.

**Notes:** the parameter table omits "iterative expression", but the `timeseries` docs state `sum` supports iterative expressions (and the changelog says so).

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize sum(a)   // -> 20
```

## takeAny

Any one non-null value of the expression.

**Syntax**
```
takeAny(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values |

**Returns:** `array`, `binary`, `boolean`, `double`, `duration`, `ip`, `long`, `record`, `string`, `timeframe`, `timestamp` or `uid`. Nulls are skipped.

```dql
data record(a = null), record(a = 3), record(a = 7), record(a = 5), record(a = null)
| summarize takeAny(a)   // -> 3 in the documented run; any non-null value is valid
```

## takeFirst

First non-null value in the current record order.

**Syntax**
```
takeFirst(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values |

**Returns:** same type list as `takeAny`; the result has the type of the selected value. Nulls are skipped.

**Warning:** record order can change between executions and `summarize` does not sort. Put [`sort`](../commands/ordering-commands.md#sort) before `summarize takeFirst(...)` for deterministic results.

```dql
data record(a = null), record(a = 3), record(a = 7), record(a = 5), record(a = null)
| summarize takeFirst(a)   // -> 3
```

## takeLast

Last non-null value in the current record order.

**Syntax**
```
takeLast(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values |

**Returns:** same type list as `takeAny`; the result has the type of the selected value. Nulls are skipped.

**Warning:** same ordering caveat as `takeFirst`: `sort` before `summarize`.

```dql
data record(a = null), record(a = 3), record(a = 7), record(a = 5), record(a = null)
| summarize takeLast(a)   // -> 5
```

## takeMax

Maximum value; unlike `max`, works on homogeneous and non-homogeneous (mixed-type) data.

**Syntax**
```
takeMax(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values |

**Returns:** `array`, `binary`, `boolean`, `double`, `duration`, `ip`, `long`, `record`, `string`, `timeframe`, `timestamp` or `uid`. The cross-type ordering is not documented.

```dql
data record(a = 2, b = 2),
     record(a = 3, b = array(1, 2, 3)),
     record(a = 7, b = ("2019-08-01T09:30:00.000-0400")),
     record(a = 7, b = "DQL is awesome!"),
     record(a = 1, b = 5m)
| summarize takeMax(a), max(a), takeMax(b), max(b)
```

| takeMax(a) | max(a) | takeMax(b) | max(b) |
|---|---|---|---|
| `7` | `7` | `[1, 2, 3]` | null |

## takeMin

Minimum value; unlike `min`, works on mixed-type data.

**Syntax**
```
takeMin(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | any | yes | | Values |

**Returns:** same type list as `takeMax`.

With the same input as the `takeMax` example: `takeMin(a)` -> `1`, `min(a)` -> `1`, `takeMin(b)` -> `2`, `min(b)` -> `null` (mixed types).

## variance

Variance of a numeric expression.

**Syntax**
```
variance(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long | yes | | Values |

**Returns:** `double`. Non-numeric input -> `null`.

```dql
data record(a = 2), record(a = 3), record(a = 7), record(a = 7), record(a = 1)
| summarize variance(a)   // -> 6.4
```

## Common mistakes

- `max(field)` on a field with mixed types (e.g. string and long) -> silently `null`; use `takeMax(field)` or convert first (`max(toDouble(field))`).
- Expecting `sum` of `long` values to stay `long` -> it returns `double`; wrap with `toLong()` if needed.
- `sum`/`avg` over mixed numeric and duration values -> `null`; normalize types first.
- `countDistinctExact` on high-cardinality fields (trace IDs, IPs) -> fails above 1M distinct values; use `countDistinctApprox`/`countDistinct`.
- `countDistinctApprox(x, precision: 4)` for "speed" -> ~20% standard error; keep the default unless memory matters.
- `summarize takeFirst(x)` without a preceding `sort` -> nondeterministic; `sort timestamp asc | summarize takeFirst(x)`.
- Expecting `takeFirst`/`takeLast`/`takeAny` to return `null` when the first/last record is null -> they skip nulls.
- `percentile(x, 0.95)` for p95 -> the percentile is on a `0`-`100` scale: `percentile(x, 95)`.
- Calling `percentile` three times for p90/p95/p99 -> `percentiles(x, 90, 95, 99)` returns one array.
- Using `percentile` on span sample arrays -> use `percentileFromSamples(aggregation.duration_samples, 95, originalCount: aggregation.count)`.
- Relying on element order from `collectArray`/`collectDistinct` -> order is not guaranteed; sort the array afterwards if needed.
- Using `correlation`, `stddev`, `percentiles`, `collect*` or `take*` inside `makeTimeseries` -> not in its documented function list; use `summarize`.
