# Array functions

Use this file when you need to create, inspect, aggregate, transform, or index DQL arrays — including the arrays produced by `timeseries` / `makeTimeseries` (one element per time bin) and by `collectArray`.

## Contents

- [Choosing between array functions](#choosing-between-array-functions)
- [Arrays from timeseries](#arrays-from-timeseries)
- [array](#array)
- [arrayAvg](#arrayavg)
- [arrayConcat](#arrayconcat)
- [arrayCumulativeSum](#arraycumulativesum)
- [arrayDelta](#arraydelta)
- [arrayDiff](#arraydiff)
- [arrayDistinct](#arraydistinct)
- [arrayElement](#arrayelement)
- [arrayFirst](#arrayfirst)
- [arrayFlatten](#arrayflatten)
- [arrayIndexOf](#arrayindexof)
- [arrayLast](#arraylast)
- [arrayLastIndexOf](#arraylastindexof)
- [arrayMax](#arraymax)
- [arrayMedian](#arraymedian)
- [arrayMin](#arraymin)
- [arrayMovingAvg](#arraymovingavg)
- [arrayMovingMax](#arraymovingmax)
- [arrayMovingMin](#arraymovingmin)
- [arrayMovingSum](#arraymovingsum)
- [arrayPercentile](#arraypercentile)
- [arrayRemoveNulls](#arrayremovenulls)
- [arrayReverse](#arrayreverse)
- [arraySize](#arraysize)
- [arraySlice](#arrayslice)
- [arraySort](#arraysort)
- [arraySum](#arraysum)
- [arrayToString](#arraytostring)
- [Common mistakes](#common-mistakes)

**Index base:** arrays are **0-based**. `arrayIndexOf` returns `0` for the first element and `-1` when not found; `arraySlice` and `arrayElement` treat `0` as the first element and `-1` as the last.

## Choosing between array functions

| Goal | Use | Key difference |
|---|---|---|
| One scalar from an array | `arrayAvg`, `arraySum`, `arrayMin`, `arrayMax`, `arrayMedian`, `arrayPercentile`, `arraySize` | `arrayAvg`/`arraySum` ignore non-numeric elements and return `double`; `arrayMedian` returns `null` on mixed types. |
| Change between consecutive elements | `arrayDelta` vs `arrayDiff` | `arrayDelta`: diff vs previous **non-null** element, negatives become `0` (counter-style increases). `arrayDiff`: diff vs the **immediately** previous element, keeps negatives, `null` if either side is null. |
| Running total | `arrayCumulativeSum` | `null` result if the array mixes types. |
| Smoothing / rolling window | `arrayMovingAvg`, `arrayMovingSum`, `arrayMovingMin`, `arrayMovingMax` | Window = current + previous elements, max 60. Nulls in the window are ignored. `null` result for mixed types. |
| Pick one element | `arrayFirst` / `arrayLast` (first/last **non-null**), `arrayElement(a, i)` / `a[i]` (by position) | `arrayElement` accepts a dynamic or negative index; `a[i]` needs a literal. |
| Sub-range | `arraySlice(a, from:, to:)` | `to` exclusive, negatives from the end, out-of-range indexes clamped. |
| Find position | `arrayIndexOf` / `arrayLastIndexOf` | Returns `-1` if absent. |
| Clean / reorder | `arrayRemoveNulls`, `arrayDistinct` (also sorts), `arraySort`, `arrayReverse`, `arrayFlatten` | |
| Combine arrays | `arrayConcat` | Skips null and non-array arguments. |
| Array -> string | `arrayToString(a, delimiter:)` | Default delimiter is empty. |

## Arrays from timeseries

`timeseries` and `makeTimeseries` return each metric as an array with one element per time bin (see [`timeseries`](../commands/metric-commands.md#timeseries) and [`makeTimeseries`](../commands/aggregation-commands.md#maketimeseries)). The array functions most often applied to those series:

| Task on a series | Function |
|---|---|
| Single value for the whole timeframe (for `filter`/`sort`) | `arrayAvg`, `arraySum`, `arrayMax`, `arrayMin`, `arrayPercentile`, `arrayMedian` |
| Latest / earliest non-null value | `arrayLast`, `arrayFirst` |
| Smoothing | `arrayMovingAvg` (also `arrayMovingMin` / `arrayMovingMax` / `arrayMovingSum`) |
| Increase per bin of a monotonic counter | `arrayDelta` (negative steps, e.g. counter resets, become `0`) |
| Signed change per bin | `arrayDiff` |
| Running total | `arrayCumulativeSum` |
| Drop empty bins before scalar math | `arrayRemoveNulls` |

```dql
timeseries cpu = avg(dt.host.cpu.usage), by: { dt.smartscape.host }
| fieldsAdd avgCpu = arrayAvg(cpu), peak = arrayMax(cpu), smooth = arrayMovingAvg(cpu, 5)
| filter avgCpu > 80
| sort avgCpu desc
```

## array

Creates an array from the given values.

**Syntax**
```
array(expression, …)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | An element of the array (repeatable). |

**Returns:** `array`.

```dql
data record()
| fieldsAdd array(2, 3, 7, 7, 1)   // -> [2, 3, 7, 7, 1]
```

## arrayAvg

Average of the array's numeric elements.

**Syntax**
```
arrayAvg(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `double`. Non-numeric elements are ignored; returns `0` if no element matches.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayAvg(a)   // -> 4
```

## arrayConcat

Concatenates several arrays into one.

**Syntax**
```
arrayConcat(array, …)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array expression | yes | | Array to combine with the others (repeatable). |

**Returns:** `array`. Null arguments and non-array arguments are skipped; returns `null` if no array argument is available. Null **elements** inside the input arrays are kept.

```dql
data record(a = array(2, 3, 7, 7, 1), b = array("hello", "world"), c = array(null, 13))
| fieldsAdd arrayConcat(a, b, c)   // -> [2, 3, 7, 7, 1, hello, world, NULL, 13]
```

## arrayCumulativeSum

Running total of the array's elements.

**Syntax**
```
arrayCumulativeSum(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `array`.

| a | arrayCumulativeSum(a) |
|---|---|
| `[2, 3, 7, 7, 1]` | `[2, 5, 12, 19, 20]` |
| `[2, null, 7, null, 1]` | `[2, 2, 9, 9, 10]` (null carries the previous total) |
| `[2, "3", 7, 7, 1]` (mixed types) | `null` |

## arrayDelta

For each element, the difference from the previous non-null element if positive, otherwise `0`.

**Syntax**
```
arrayDelta(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `array`. The first element is always `null`; null elements are skipped when finding the previous value; negative differences become `0`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayDelta(a)   // -> [NULL, 1, 4, 0, 0]
```

## arrayDiff

Element-wise difference between consecutive elements: `result[i] = array[i] - array[i - 1]` for `i > 0`.

**Syntax**
```
arrayDiff(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Array of `long`, `double`, `timestamp`, or `duration` elements. |

**Returns:** `array`. The first element is `null`. Unlike `arrayDelta`, it uses the immediately preceding element (not the previous non-null one) and keeps negative values; a null on either side, or an incompatible type pair, yields `null`.

| a | arrayDiff(a) |
|---|---|
| `[2, 3, 7, 7, 1]` | `[null, 1, 4, 0, -6]` |
| `[5, null, 2, 4, -1]` | `[null, null, null, 2, -5]` |
| `[now(), now()+1h, now()]` | `[null, 1h, -1h]` |
| `[2, 3, 1h, now(), 1h, 2h]` | `[null, 1, null, now()-1h, null, 1h]` |

## arrayDistinct

Removes duplicates and sorts the result (numbers ascending, strings lexicographically).

**Syntax**
```
arrayDistinct(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `array`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayDistinct(a)   // -> [1, 2, 3, 7]
```

## arrayElement

Returns the element at a given index. The index can be any dynamic `long` expression; for a literal index the bracket form `array[...]` is equivalent.

**Syntax**
```
arrayElement(expression, index)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array | yes | | Source array. |
| index | long | yes | | 0-based index. Negative values count from the end; `-1` is the last element. |

**Returns:** the type of the selected element; `null` when the index is out of range.

| a | i | `a[2]` | `arrayElement(a, i)` | `arrayElement(a, (arraySize(a)-1) / 2)` |
|---|---|---|---|---|
| `[0, 1, 2, 3, 4, 5, 6]` | `2` | `2` | `2` | `3` |
| `["foo", "bar"]` | `-1` | `null` | `"bar"` | `"foo"` |

## arrayFirst

Returns the first non-null element.

**Syntax**
```
arrayFirst(arrayName)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** the type of the returned element.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayFirst(a)   // -> 2
```

## arrayFlatten

Flattens nested arrays into a single array (behavior for more than one nesting level is not documented).

**Syntax**
```
arrayFlatten(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | The array to flatten. |

**Returns:** `array`. A non-nested array is returned unchanged; null elements and records are kept as elements.

```dql
data record(a = array(array(2, 3, null), array(record(a = 7), "7", 1)))
| fieldsAdd arrayFlatten(a)   // -> [2, 3, NULL, {a: 7}, "7", 1]
```

## arrayIndexOf

Returns the 0-based position of the first element equal to a value.

**Syntax**
```
arrayIndexOf(array, value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Array to search. |
| value | expression | yes | | Primitive value to look for. |

**Returns:** `long`; `-1` if not found.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayIndexOf(a, 2), arrayIndexOf(a, 7), arrayIndexOf(a, 11)   // -> 0, 2, -1
```

## arrayLast

Returns the last non-null element.

**Syntax**
```
arrayLast(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array (the docs also list boolean, double, duration, ip, long, record, string, timeframe, timestamp) | yes | | Input array. |

**Returns:** the type of the returned element.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayLast(a)   // -> 1
```

## arrayLastIndexOf

Returns the 0-based position of the last element equal to a value.

**Syntax**
```
arrayLastIndexOf(array, value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Array to search. |
| value | expression | yes | | Primitive value to look for. |

**Returns:** `long`; `-1` if not found.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayLastIndexOf(a, 2), arrayLastIndexOf(a, 7), arrayLastIndexOf(a, 11)   // -> 0, 3, -1
```

## arrayMax

Returns the largest element; strings compare lexicographically.

**Syntax**
```
arrayMax(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** element type (the docs word it as "the type of the last element").

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayMax(a)   // -> 7
```

## arrayMedian

Median of the array's elements.

**Syntax**
```
arrayMedian(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array | yes | | Array to compute the median of. |

**Returns:** `boolean`, `double`, `duration`, or `timestamp`. Returns `null` for arrays with mixed data types.

**Notes:** computed with an exponential-histogram approximation suited to large, high-dynamic-range data; expect small relative errors compared to an exact median.

```dql
fetch bizevents
| filter matchesValue(event.category, {"/v1/trade/buy", "/v1/trade/sell"})
| summarize amounts = collectArray(amount), by: event.category
| fieldsAdd arrayMedian(amounts)
```

## arrayMin

Returns the smallest element; strings compare lexicographically.

**Syntax**
```
arrayMin(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** type of the minimum element.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayMin(a)   // -> 1
```

## arrayMovingAvg

Replaces each element with the average of itself and the preceding elements inside the window.

**Syntax**
```
arrayMovingAvg(array, window)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |
| window | double, long | yes | | Maximum number of elements to look back at (including the current one). Maximum `60`. |

**Returns:** `array`. Nulls inside the window are ignored; the whole result is `null` if the array mixes types.

| a | arrayMovingAvg(a, 2) | arrayMovingAvg(a, 6) |
|---|---|---|
| `[2, 3, 7, 7, 1]` | `[2, 2.5, 5, 7, 4]` | `[2, 2.5, 4, 4.75, 4]` |
| `[2, NULL, 7, NULL, 1]` | `[2, 2, 7, 7, 1]` | `[2, 2, 4.5, 4.5, 3.333…]` |
| `[2, "3", 7, 7, 1]` | `null` | `null` |

## arrayMovingMax

Replaces each element with the maximum of itself and the preceding elements inside the window.

**Syntax**
```
arrayMovingMax(array, window)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |
| window | double, long | yes | | Maximum number of elements to look back at. Maximum `60`. |

**Returns:** `array`. Same null / mixed-type behavior as `arrayMovingAvg`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayMovingMax(a, 2)   // -> [2, 3, 7, 7, 7]
```

## arrayMovingMin

Replaces each element with the minimum of itself and the preceding elements inside the window.

**Syntax**
```
arrayMovingMin(array, windowSize)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |
| window | double, long | yes | | Maximum number of elements to look back at. Maximum `60`. |

**Returns:** `array`. Same null / mixed-type behavior as `arrayMovingAvg`.

**Notes:** the docs name the second parameter `windowSize` in the syntax but `window` in the parameter table; pass it positionally.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayMovingMin(a, 2)   // -> [2, 2, 3, 7, 1]
```

## arrayMovingSum

Replaces each element with the sum of itself and the preceding elements inside the window.

**Syntax**
```
arrayMovingSum(array, windowSize)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |
| window | double, long | yes | | Maximum number of elements to look back at. Maximum `60`. |

**Returns:** `array`. Same null / mixed-type behavior as `arrayMovingAvg`.

**Notes:** same `windowSize` / `window` naming inconsistency as `arrayMovingMin`; pass it positionally.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayMovingSum(a, 2)   // -> [2, 5, 10, 14, 8]
```

## arrayPercentile

Computes a percentile of the array's elements.

**Syntax**
```
arrayPercentile(expression, percentile)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array | yes | | Array to compute the percentile of. |
| percentile | double, long | yes | | Percentile between `0` and `100`. |

**Returns:** `boolean`, `double`, `duration`, or `timestamp`.

**Notes:** uses the same exponential-histogram approximation as `arrayMedian`; results may differ slightly from an exact calculation.

```dql
fetch bizevents
| filter matchesValue(event.category, {"/v1/trade/buy", "/v1/trade/sell"})
| summarize amounts = collectArray(amount), by: event.category
| fieldsAdd arrayPercentile(amounts, 90)
```

## arrayRemoveNulls

Removes null elements.

**Syntax**
```
arrayRemoveNulls(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `array`.

```dql
data record(a = array(2, 3, null, 7, 7, 1))
| fieldsAdd arrayRemoveNulls(a)   // -> [2, 3, 7, 7, 1]
```

## arrayReverse

Reverses element order.

**Syntax**
```
arrayReverse(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `array`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arrayReverse(a)   // -> [1, 7, 7, 3, 2]
```

## arraySize

Number of elements in the array.

**Syntax**
```
arraySize(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `long`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arraySize(a)   // -> 5
```

## arraySlice

Extracts the elements from index `from` (inclusive) to `to` (exclusive).

**Syntax**
```
arraySlice(array [, from] [, to])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Source array. |
| from | long | no | `0` | First index to include. |
| to | long | no | array length | Index to stop before (exclusive). |

**Returns:** `array`.

**Notes:**
- Indexes `>= 0` count from the start (`0` = first element); indexes `< 0` count from the end (`-1` = last element).
- Positive indexes past the end clamp to the end; negative indexes before the start clamp to the start.
- If `from >= to` (after resolving), the result is an empty array.

```dql
data record(a = array(0, 1, 2, 3, 4))
| fieldsAdd arraySlice(a, from: 2),             // -> [2, 3, 4]
            arraySlice(a, from: -2),            // -> [3, 4]
            arraySlice(a, to: -1),              // -> [0, 1, 2, 3]
            arraySlice(a, from: -100, to: 100), // -> [0, 1, 2, 3, 4]
            arraySlice(a, from: -1, to: 1),     // -> []
            arraySlice(a, from: 100, to: 101)   // -> []
```

## arraySort

Sorts the array, ascending by default.

**Syntax**
```
arraySort(array, direction)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |
| direction | string | no | `"ascending"` | `"ascending"` or `"descending"`. |

**Returns:** `array`.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arraySort(a), arraySort(a, direction: "descending")
// -> [1, 2, 3, 7, 7], [7, 7, 3, 2, 1]
```

## arraySum

Sum of the array's numeric elements.

**Syntax**
```
arraySum(array)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| array | array | yes | | Input array. |

**Returns:** `double`. Non-numeric elements are ignored; returns `0` if no element matches.

```dql
data record(a = array(2, 3, 7, 7, 1))
| fieldsAdd arraySum(a)   // -> 20
```

## arrayToString

Joins the array's elements into a string, optionally separated by a delimiter.

**Syntax**
```
arrayToString(expression [, delimiter])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array | yes | | Array to convert. |
| delimiter | string | no | `""` (none) | Text inserted between elements. |

**Returns:** `string`.

```dql
data record(a = array(1, 2, 3)),
     record(a = array("D", "Q", "L"))
| fieldsAdd arrayToString(a), arrayToString(a, delimiter:", ")
// -> "123", "1, 2, 3" and "DQL", "D, Q, L"
```

## Common mistakes

- Treating indexes as 1-based (`arrayElement(a, 1)` for the first element) -> arrays are 0-based: `arrayElement(a, 0)` or `a[0]`; use `-1` for the last element.
- `a[i]` with a field or computed index -> bracket notation needs a literal; use `arrayElement(a, i)`.
- Expecting `arrayIndexOf` to return `null` when the value is missing -> it returns `-1`.
- Using `arrayDelta` to see decreases -> it clamps negatives to `0`; use `arrayDiff` for signed changes.
- Using `arrayDiff` on a series with gaps and expecting values across the gap -> a null neighbor yields `null`; use `arrayDelta` (skips nulls) or `arrayRemoveNulls` first if position does not matter.
- `arrayMovingAvg(a, 120)` -> the window maximum is `60`.
- Moving-window or cumulative functions on mixed-type arrays -> the whole result is `null`; ensure a single numeric type.
- Expecting `arrayAvg`/`arraySum` of an all-null or non-numeric array to be `null` -> they return `0`.
- Expecting `arrayDistinct` to keep the original order -> it also sorts.
- Expecting exact results from `arrayMedian`/`arrayPercentile` -> they are approximations.
- `arraySlice(a, from: 1, to: 3)` expecting 3 elements -> `to` is exclusive (returns indexes 1 and 2).
