# DQL function catalog

Use this file to check that a function exists, see its exact signature, and find its full reference entry. Every documented DQL function is listed (grouped by category). Open the linked category file for parameters, return types, null behavior, and examples.

Notation: `[...]` optional, `…` repeatable, `name:` named parameter.

## Contents

- [Aggregation functions](#aggregation-functions) — used in `summarize`; `makeTimeseries` and `timeseries` accept a documented subset
- [Array functions](#array-functions)
- [Bitwise functions](#bitwise-functions)
- [Boolean functions](#boolean-functions)
- [Conditional functions](#conditional-functions)
- [Conversion and casting functions](#conversion-and-casting-functions)
- [General functions](#general-functions)
- [Hash functions](#hash-functions)
- [Join functions](#join-functions)
- [Mathematical functions](#mathematical-functions)
- [Network functions](#network-functions)
- [Record functions](#record-functions)
- [String functions](#string-functions)
- [Time functions](#time-functions)
- [Vector distance functions](#vector-distance-functions)

If a function you expect is not in this catalog, it does not exist in DQL. Do not guess names from SQL, SPL, or KQL (for example, there is no `len()`, `strlen()`, `regex_match()`, `dateadd()`, or `case()`); use the mapping in [dql-comparison.md](dql-comparison.md).

## Aggregation functions

File: [`functions/aggregation-functions.md`](functions/aggregation-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`avg`](functions/aggregation-functions.md#avg) | `avg(expression)` | Calculates the average value of a field for a list of records. |
| [`collectArray`](functions/aggregation-functions.md#collectarray) | `collectArray(expression [, expand] [, maxLength])` | Collects the values of the provided field into an array. |
| [`collectDistinct`](functions/aggregation-functions.md#collectdistinct) | `collectDistinct(expression [, expand] [, maxLength])` | Collects distinct values of the provided field into an array. |
| [`correlation`](functions/aggregation-functions.md#correlation) | `correlation(expression1, expression2)` | Calculates the Pearson correlation of two numeric fields for a list of records. |
| [`count`](functions/aggregation-functions.md#count) | `count()` | Counts the total number of records. |
| [`countDistinct`](functions/aggregation-functions.md#countdistinct) | `countDistinct(expression [, precision])` | Alias of `countDistinctApprox`. |
| [`countDistinctApprox`](functions/aggregation-functions.md#countdistinctapprox) | `countDistinctApprox(expression [, precision])` | Calculates the cardinality of unique values of a field for a list of records based on a stochastic estimation. |
| [`countDistinctExact`](functions/aggregation-functions.md#countdistinctexact) | `countDistinctExact(expression)` | Calculates the cardinality of unique values of a field for a list of records. |
| [`countIf`](functions/aggregation-functions.md#countif) | `countIf(condition)` | Counts the number of records that match the condition. |
| [`max`](functions/aggregation-functions.md#max) | `max(expression)` | Calculates the maximum value of a field for a list of records. |
| [`median`](functions/aggregation-functions.md#median) | `median(expression [, weight])` | Calculates the median of an expression (short for `percentile(expression, 50)`). |
| [`min`](functions/aggregation-functions.md#min) | `min(expression)` | Calculates the minimum value of a field for a list of records. |
| [`percentile`](functions/aggregation-functions.md#percentile) | `percentile(expression, percentile [, weight])` | Calculates a given percentile of an expression. |
| [`percentiles`](functions/aggregation-functions.md#percentiles) | `percentiles(expression, percentile, … [, weight])` | Calculates the given percentiles of an expression. |
| [`percentileFromSamples`](functions/aggregation-functions.md#percentilefromsamples) | `percentileFromSamples(expression, percentile [, originalCount])` | Calculates a given percentile of an array expression. |
| [`percentRank`](functions/aggregation-functions.md#percentrank) | `percentRank(expression, value)` | Calculates the percentile rank for a given value. |
| [`stddev`](functions/aggregation-functions.md#stddev) | `stddev(expression)` | Calculates the standard deviation of a field for a list of records. |
| [`sum`](functions/aggregation-functions.md#sum) | `sum(expression)` | Calculates the sum of a field for a list of records. |
| [`takeAny`](functions/aggregation-functions.md#takeany) | `takeAny(expression)` | Returns any non-null value of a field for a list of records. |
| [`takeFirst`](functions/aggregation-functions.md#takefirst) | `takeFirst(expression)` | Returns the first non-null value of a field for a list of records. |
| [`takeLast`](functions/aggregation-functions.md#takelast) | `takeLast(expression)` | Returns the last non-null value of a field for a list of records. |
| [`takeMax`](functions/aggregation-functions.md#takemax) | `takeMax(expression)` | Retrieves the maximum from a list of records. |
| [`takeMin`](functions/aggregation-functions.md#takemin) | `takeMin(expression)` | Returns the minimum value of a field for a list of records. |
| [`variance`](functions/aggregation-functions.md#variance) | `variance(expression)` | Calculates the variance of a field for a list of records. |

## Array functions

File: [`functions/array-functions.md`](functions/array-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`array`](functions/array-functions.md#array) | `array(expression, …)` | Creates an `array` from the list of given parameters. |
| [`arrayAvg`](functions/array-functions.md#arrayavg) | `arrayAvg(array)` | Returns the average of an array. |
| [`arrayConcat`](functions/array-functions.md#arrayconcat) | `arrayConcat(array, …)` | Concatenates multiple arrays into a single array. |
| [`arrayCumulativeSum`](functions/array-functions.md#arraycumulativesum) | `arrayCumulativeSum(array)` | Returns the cumulative sum, also known as the running total, of the elements of the input array. |
| [`arrayDelta`](functions/array-functions.md#arraydelta) | `arrayDelta(array)` | Returns an array where each element is the difference from the previous non-null element, when positive, otherwise it returns 0. |
| [`arrayDiff`](functions/array-functions.md#arraydiff) | `arrayDiff(array)` | Calculates the element-wise difference between consecutive elements in an array. |
| [`arrayDistinct`](functions/array-functions.md#arraydistinct) | `arrayDistinct(array)` | Returns the array without duplicates. |
| [`arrayElement`](functions/array-functions.md#arrayelement) | `arrayElement(expression, index)` | Extracts a single element with the given index from an array. |
| [`arrayFirst`](functions/array-functions.md#arrayfirst) | `arrayFirst(arrayName)` | Returns the first non-null element of an array. |
| [`arrayFlatten`](functions/array-functions.md#arrayflatten) | `arrayFlatten(array)` | Returns a flattened array. |
| [`arrayIndexOf`](functions/array-functions.md#arrayindexof) | `arrayIndexOf(array, value)` | Returns the position of the first member in the array, which is equal to the given value. |
| [`arrayLast`](functions/array-functions.md#arraylast) | `arrayLast(array)` | Returns the last non-null element of an array. |
| [`arrayLastIndexOf`](functions/array-functions.md#arraylastindexof) | `arrayLastIndexOf(array, value)` | Returns position of the last member in the array, which is equal to the given value. |
| [`arrayMax`](functions/array-functions.md#arraymax) | `arrayMax(array)` | Returns the maximum element of an array. |
| [`arrayMedian`](functions/array-functions.md#arraymedian) | `arrayMedian(expression)` | Returns the median of the members of an array. |
| [`arrayMin`](functions/array-functions.md#arraymin) | `arrayMin(array)` | Returns the minimum element of an array. |
| [`arrayMovingAvg`](functions/array-functions.md#arraymovingavg) | `arrayMovingAvg(array, window)` | Replaces each element of the input array with the average of current and previous elements within the window. |
| [`arrayMovingMax`](functions/array-functions.md#arraymovingmax) | `arrayMovingMax(array, window)` | Replaces each element of the input array with the maximum of current and previous elements within the window. |
| [`arrayMovingMin`](functions/array-functions.md#arraymovingmin) | `arrayMovingMin(array, windowSize)` | Replaces each element of the input array with the minimum of current and previous elements within the window. |
| [`arrayMovingSum`](functions/array-functions.md#arraymovingsum) | `arrayMovingSum(array, windowSize)` | Replaces each element of the input array with the sum of current and previous elements within the window. |
| [`arrayPercentile`](functions/array-functions.md#arraypercentile) | `arrayPercentile(expression, percentile)` | Calculates a given percentile of an array. |
| [`arrayRemoveNulls`](functions/array-functions.md#arrayremovenulls) | `arrayRemoveNulls(array)` | Returns the array where NULL elements are removed. |
| [`arrayReverse`](functions/array-functions.md#arrayreverse) | `arrayReverse(array)` | Returns the array with elements in reversed order. |
| [`arraySize`](functions/array-functions.md#arraysize) | `arraySize(array)` | Returns the size of an array. |
| [`arraySlice`](functions/array-functions.md#arrayslice) | `arraySlice(array [, from] [, to])` | Extracts a slice from the input array using a `from` index (inclusive) and a `to` index (exclusive). |
| [`arraySort`](functions/array-functions.md#arraysort) | `arraySort(array, direction)` | Returns the array with elements sorted in ascending order by default. |
| [`arraySum`](functions/array-functions.md#arraysum) | `arraySum(array)` | Returns the sum of an array. |
| [`arrayToString`](functions/array-functions.md#arraytostring) | `arrayToString(expression [, delimiter])` | Converts an array into a string. |

## Bitwise functions

File: [`functions/bitwise-functions.md`](functions/bitwise-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`bitwiseAnd`](functions/bitwise-functions.md) | `bitwiseAnd(long expression, long expression)` | Calculates the bitwise `and` between two long expressions. |
| [`bitwiseCountOnes`](functions/bitwise-functions.md) | `bitwiseCountOnes(long expression)` | Counts the bits assigned to one of the long expressions. |
| [`bitwiseNot`](functions/bitwise-functions.md) | `bitwiseNot(long expression)` | Inverts the bits included in the long expression. |
| [`bitwiseShiftLeft`](functions/bitwise-functions.md) | `bitwiseShiftLeft(long expression, long expression)` | Shifts the long expressions by the number of given bits to the left. |
| [`bitwiseShiftRight`](functions/bitwise-functions.md) | `bitwiseShiftRight(long expression, long expression, ignoreSign: boolean)` | Shifts the long expression by number of given bits to the right. |
| [`bitwiseOr`](functions/bitwise-functions.md) | `bitwiseOr(long expression, long expression)` | Calculates the bitwise `or` between two long expressions. |
| [`bitwiseXor`](functions/bitwise-functions.md) | `bitwiseXor(long expression, long expression)` | Calculates the bitwise `xor` between two long expressions. |

## Boolean functions

File: [`functions/boolean-functions.md`](functions/boolean-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`isFalseOrNull`](functions/boolean-functions.md#isfalseornull) | `isFalseOrNull(expression)` | Evaluates if an expression is `false` or `null`. |
| [`isNotNull`](functions/boolean-functions.md#isnotnull) | `isNotNull(expression)` | Tests if a value is not `null`. |
| [`isNull`](functions/boolean-functions.md#isnull) | `isNull(expression)` | Tests if a value is `null`. |
| [`isTrueOrNull`](functions/boolean-functions.md#istrueornull) | `isTrueOrNull(expression)` | Evaluates if an expression is `true` or `null`. |

## Conditional functions

File: [`functions/conditional-functions.md`](functions/conditional-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`coalesce`](functions/conditional-functions.md#coalesce) | `coalesce(expression, …)` | Returns the first non-`null` argument, if any, otherwise `null`. |
| [`if`](functions/conditional-functions.md#if) | `if(condition, then [, else])` | Evaluates the condition, and returns the value of either the `then` or `else` parameter. |

## Conversion and casting functions

File: [`functions/conversion-and-casting-functions.md`](functions/conversion-and-casting-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`asArray`](functions/conversion-and-casting-functions.md#asarray) | `asArray(value)` | Returns array value if the value is `array`, otherwise, returns `null`. |
| [`asBinary`](functions/conversion-and-casting-functions.md#asbinary) | `asBinary(value)` | Returns binary value (byte array) if the value is `binary`, otherwise, returns `null`. |
| [`asBoolean`](functions/conversion-and-casting-functions.md#asboolean) | `asBoolean(value)` | Returns boolean value if the value is `boolean`, otherwise, returns `null`. |
| [`asDouble`](functions/conversion-and-casting-functions.md#asdouble) | `asDouble(value)` | Returns `double` value if the value is `double`, otherwise, returns `null`. |
| [`asDuration`](functions/conversion-and-casting-functions.md#asduration) | `asDuration(value)` | Returns duration value if the value is `duration`, otherwise, returns `null`. |
| [`asIp`](functions/conversion-and-casting-functions.md#asip) | `asIp(expression)` | You can use this function to cast to an IP address. |
| [`asLong`](functions/conversion-and-casting-functions.md#aslong) | `asLong(value)` | Returns `long` value if the value is `long`, otherwise `null`. |
| [`asNumber`](functions/conversion-and-casting-functions.md#asnumber) | `asNumber(value)` | Returns the same value if the value is `integer`, `long`, `double`, otherwise, returns `null`. |
| [`asRecord`](functions/conversion-and-casting-functions.md#asrecord) | `asRecord(value)` | Returns record value if the value is `record`, otherwise, returns `null`. |
| [`asString`](functions/conversion-and-casting-functions.md#asstring) | `asString(value)` | Returns string value if the value is `string`, otherwise, returns `null`. |
| [`asTimeframe`](functions/conversion-and-casting-functions.md#astimeframe) | `asTimeframe(value)` | Returns `timeframe` value if the value is `timeframe`, otherwise returns `null`. |
| [`asTimestamp`](functions/conversion-and-casting-functions.md#astimestamp) | `asTimestamp(value)` | Returns `timestamp` value if the value is `timestamp`, otherwise, returns `null`.\ |
| [`asUid`](functions/conversion-and-casting-functions.md#asuid) | `asUid(value)` | Returns a `uid` value if the value is `uid`, otherwise returns `null`. |
| [`decode`](functions/conversion-and-casting-functions.md#decode) | `decodeBase64ToBinary(expression)`, `decodeBase64ToString(expression)`, `decodeBase16ToBinary(expression)`, `decodeBase16ToString(expression)` | Decode Base64 or Base16 (hex) strings to binary or string. |
| [`encode`](functions/conversion-and-casting-functions.md#encode) | `encodeBase64(expression)`, `encodeBase16(expression)` | Encode binary or string values as Base64 or Base16 (hex) strings. |
| [`getHighBits`](functions/conversion-and-casting-functions.md#gethighbits) | `getHighBits(expression)` | Extracts the most significant bits of an expression. |
| [`getLowBits`](functions/conversion-and-casting-functions.md#getlowbits) | `getLowBits(expression)` | Extracts the least significant bits of an expression. |
| [`hexStringToNumber`](functions/conversion-and-casting-functions.md#hexstringtonumber) | `hexStringToNumber(expression)` | Converts a hexadecimal string to a number. |
| [`isUid128`](functions/conversion-and-casting-functions.md#isuid128) | `isUid128(expression)` | Tests if a `uid` value is of subtype `uid128`. |
| [`isUid64`](functions/conversion-and-casting-functions.md#isuid64) | `isUid64(expression)` | Tests if a `uid` value is of subtype `uid64`. |
| [`isUuid`](functions/conversion-and-casting-functions.md#isuuid) | `isUuid(expression)` | Tests if a `uid` value is of subtype `uuid`. |
| [`numberToHexString`](functions/conversion-and-casting-functions.md#numbertohexstring) | `numberToHexString(expression)` | Converts a number to a hexadecimal string. |
| [`toArray`](functions/conversion-and-casting-functions.md#toarray) | `toArray(value)` | Returns the value if it is an `array`. |
| [`toBoolean`](functions/conversion-and-casting-functions.md#toboolean) | `toBoolean(value)` | Converts a value to Boolean if the value is of a suitable type. |
| [`toDouble`](functions/conversion-and-casting-functions.md#todouble) | `toDouble(value)` | Converts a value to `double` if the value is of a suitable type. |
| [`toDuration`](functions/conversion-and-casting-functions.md#toduration) | `toDuration(value)` | Converts a value to `duration` if the value is of a suitable type. |
| [`toIp`](functions/conversion-and-casting-functions.md#toip) | `toIp(expression)` | You can use this function to convert an expression to an IP address. |
| [`toLong`](functions/conversion-and-casting-functions.md#tolong) | `toLong(value)` | Converts a value to `long` if the value is of a suitable type. |
| [`toString`](functions/conversion-and-casting-functions.md#tostring) | `toString(value)` | Returns the string representation of a value. |
| [`toTimeframe`](functions/conversion-and-casting-functions.md#totimeframe) | `toTimeframe(value)` | Converts a value to `timeframe` if the value is of a suitable type. |
| [`toTimestamp`](functions/conversion-and-casting-functions.md#totimestamp) | `toTimestamp(value)` | Converts a value to `timestamp` if the value is of a suitable type. |
| [`toUid`](functions/conversion-and-casting-functions.md#touid) | `toUid(value)` | Converts a value to `uid` if the value is of a suitable type. |
| [`type`](functions/conversion-and-casting-functions.md#type) | `type(expression [, withSubtype])` | Returns the type of a value as a `string`. |
| [`uid128`](functions/conversion-and-casting-functions.md#uid128) | `uid128(mostSignificantBits, leastSignificantBits)` | Creates a `uid` of subtype `uid128` from two `long` expressions. |
| [`uid64`](functions/conversion-and-casting-functions.md#uid64) | `uid64(expression)` | Creates a `uid` of subtype `uid64` from a `long` expression. |
| [`uuid`](functions/conversion-and-casting-functions.md#uuid) | `uuid(mostSignificantBits, leastSignificantBits)` | Creates a `uid` of subtype `uuid` from two `long` expressions. |
| [`smartscapeId`](functions/conversion-and-casting-functions.md#smartscapeid) | `smartscapeId(type, numericId)` | Creates a smartscapeId from the given string and long expression. |
| [`asSmartscapeId`](functions/conversion-and-casting-functions.md#assmartscapeid) | `asSmartscapeId(value)` | Returns smartscapeId value if the value is `smartscapeId`, otherwise returns `null`. |
| [`toSmartscapeId`](functions/conversion-and-casting-functions.md#tosmartscapeid) | `toSmartscapeId(value)` | Converts a value to `smartscapeId` if the value is of a suitable type. |

## General functions

File: [`functions/general-functions.md`](functions/general-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`classicEntitySelector`](functions/general-functions.md#classicentityselector) | `classicEntitySelector(entitySelector)` | Returns entities matching the specified entity selector. |
| [`entityAttr`](functions/general-functions.md#entityattr) | `entityAttr(expression, name [, type])` | We recommend using new Smartscape-compatible functions, getNodeField, instead of `entityAttr`. |
| [`entityName`](functions/general-functions.md#entityname) | `entityName(expression [, type])` | We recommend using new Smartscape-compatible functions, getNodeName, instead of `entityName`. |
| [`exists`](functions/general-functions.md#exists) | `exists(field)` | Tests if a field exists. |
| [`in`](functions/general-functions.md#in) | `in(needle, haystack, …)` | Tests if a value is a member of an `array`. |

## Hash functions

File: [`functions/hash-functions.md`](functions/hash-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`hashCrc32`](functions/hash-functions.md) | `hashCrc32(expression)` | Returns a CRC32 hash for a given string expression. |
| [`hashMd5`](functions/hash-functions.md) | `hashMd5(expression)` | Computes the MD5 hash for a given string expression. |
| [`hashSha1`](functions/hash-functions.md) | `hashSha1(expression)` | Computes the SHA-1 hash for a given string expression. |
| [`hashSha256`](functions/hash-functions.md) | `hashSha256(expression)` | Returns a SHA-256 hash for the given expression. |
| [`hashSha512`](functions/hash-functions.md) | `hashSha512(expression)` | Returns a SHA-512 hash for the given expression. |
| [`hashXxHash32`](functions/hash-functions.md) | `hashXxHash32(expression)` | Returns a xxHash32 hash for a given string expression. |
| [`hashXxHash64`](functions/hash-functions.md) | `hashXxHash64(expression)` | Returns a xxHash64 hash for a given string expression. |

## Join functions

File: [`functions/join-functions.md`](functions/join-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`lookup`](functions/join-functions.md#lookup) | `lookup(lookupTable, lookupField [, sourceField] [, executionOrder])` | Returns a record from a subquery (the lookup table) producing a match between a field in the source table (`sourceField`) and a field in the |
| [`getNodeName`](functions/join-functions.md#getnodename) | `getNodeName(expression)` | Returns the Smartscape node name. |
| [`getNodeField`](functions/join-functions.md#getnodefield) | `getNodeField(expression, name)` | Returns the field value for a Smartscape node. |

## Mathematical functions

File: [`functions/mathematical-functions.md`](functions/mathematical-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`abs`](functions/mathematical-functions.md#abs) | `abs(expression)` | Returns the absolute value of `numeric_expression`. |
| [`acos`](functions/mathematical-functions.md#acos) | `acos(expression)` | Computes arc cosine of `expression`. |
| [`asin`](functions/mathematical-functions.md#asin) | `asin(expression)` | Computes arc sine of `expression`. |
| [`atan`](functions/mathematical-functions.md#atan) | `atan(expression)` | Computes the arc tangent of `expression`. |
| [`atan2`](functions/mathematical-functions.md#atan2) | `atan2(ordinate, abscissa)` | Computes the angle theta from the conversion of rectangular coordinates (x, y) to polar coordinates (r, theta). |
| [`bin`](functions/mathematical-functions.md#bin) | `bin(expression, interval)` | Rounds values down to a multiple of a given numeric `bin` size. |
| [`ceil`](functions/mathematical-functions.md#ceil) | `ceil(expression)` | Calculates the smallest (closest to negative infinity) `double` value greater than or equal to the `numeric_expression`; is equal to a mathe |
| [`cos`](functions/mathematical-functions.md#cos) | `cos(expression)` | Computes the trigonometric cosine of an angle `expression` (in radians). |
| [`cosh`](functions/mathematical-functions.md#cosh) | `cosh(expression)` | Computes the hyperbolic cosine of an angle `<expression>`. |
| [`cbrt`](functions/mathematical-functions.md#cbrt) | `cbrt (numeric_expression)` | Calculates the real cubic root of a numeric expression. |
| [`degreeToRadian`](functions/mathematical-functions.md#degreetoradian) | `degreeToRadian(expression)` | Converts the numeric expression of an angle in degrees to an approximately equivalent angle as expressed in radians. |
| [`e`](functions/mathematical-functions.md#e) | `e()` | Returns Euler’s number. |
| [`exp`](functions/mathematical-functions.md#exp) | `exp(expression)` | Calculates the exponential function `e^x`, where `e` is the Euler's number and `x` is a numeric expression. |
| [`floor`](functions/mathematical-functions.md#floor) | `floor(expression)` | Calculates the largest (closest to positive infinity) `double` value less than or equal to the `numeric_expression`; and is equal to a mathe |
| [`hypotenuse`](functions/mathematical-functions.md#hypotenuse) | `hypotenuse(x, y)` | Returns `sqrt(x^2 + y^2)`. |
| [`log`](functions/mathematical-functions.md#log) | `log(expression)` | Calculates the natural logarithm (the base is `e`, the Euler's number) of a numeric expression. |
| [`log1p`](functions/mathematical-functions.md#log1p) | `log1p(expression)` | Calculates log(1+x), where `log` is the natural logarithm and `x` is a numeric expression. |
| [`log10`](functions/mathematical-functions.md#log10) | `log10(expression)` | Calculates the decadic (common) logarithm (the base is 10) of a numeric expression. |
| [`pi`](functions/mathematical-functions.md#pi) | `pi()` | Returns the constant value of PI (Archimedes’ number). |
| [`power`](functions/mathematical-functions.md#power) | `power(base, exponent)` | Raises a numeric expression to a given power. |
| [`radianToDegree`](functions/mathematical-functions.md#radiantodegree) | `radianToDegree(numeric_expr)` | Converts the numeric expression of an angle in radians to an approximately equivalent angle as expressed in degrees. |
| [`random`](functions/mathematical-functions.md#random) | `random()` | Creates a random double value. |
| [`range`](functions/mathematical-functions.md#range) | `range(expression, interval [, at])` | Aligns the given value/timestamp to value range based on the provided alignment parameter. |
| [`round`](functions/mathematical-functions.md#round) | `round(expression [, decimals])` | Rounds any numeric value to the specified number of decimal places. |
| [`signum`](functions/mathematical-functions.md#signum) | `signum(expression)` | Returns the `signum` (sign) result of an argument. |
| [`sin`](functions/mathematical-functions.md#sin) | `sin(expression)` | Computes the trigonometric sine of angle `<expression>` (in radians). |
| [`sinh`](functions/mathematical-functions.md#sinh) | `sinh(expression)` | Computes the hyperbolic sine of `<expression>`. |
| [`sqrt`](functions/mathematical-functions.md#sqrt) | `sqrt(expression)` | Computes the positive square root of a numeric expression. |
| [`tan`](functions/mathematical-functions.md#tan) | `tan(expression)` | Computes the trigonometric tangent of angle `expression` (in radians). |
| [`tanh`](functions/mathematical-functions.md#tanh) | `tanh(expression)` | Computes the hyperbolic tangent of `expression`. |

## Network functions

File: [`functions/network-functions.md`](functions/network-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`ip`](functions/network-functions.md#ip) | `ip(expression)` | You can use this function to create an IP address. |
| [`ipIn`](functions/network-functions.md#ipin) | `ipIn(needle_expressions, haystack_expressions...)` | This function returns a Boolean which indicates if at least one IP address of the first parameter can be found in the following ones - the s |
| [`ipIsLinkLocal`](functions/network-functions.md#ipislinklocal) | `ipIsLinkLocal(expression)` | Checks if an IP address is a link-local IP address. |
| [`ipIsLoopback`](functions/network-functions.md#ipisloopback) | `ipIsLoopback(expression)` | Checks if an IP address is a loopback IP address. |
| [`ipIsPrivate`](functions/network-functions.md#ipisprivate) | `ipIsPrivate(expression)` | Checks if an IP address is a private IP address. |
| [`ipIsPublic`](functions/network-functions.md#ipispublic) | `ipIsPublic(expression)` | Checks if an IP address is a public IP address. |
| [`ipMask`](functions/network-functions.md#ipmask) | `ipMask(expression, maskBits [, ipv6MaskBits])` | Masks an IP address with given bits (optional parameter for IPv6 addresses). |
| [`isIp`](functions/network-functions.md#isip) | `isIp(expression)` | Checks if an expression is an IPv4/v6 address. |
| [`isIpV4`](functions/network-functions.md#isipv4) | `isIpV4(expression)` | Checks if an expression is an IPv4 address. |
| [`isIpV6`](functions/network-functions.md#isipv6) | `isIpV6(expression)` | Checks if an expression is an IPv6 address. |

## Record functions

File: [`functions/record-functions.md`](functions/record-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`record`](functions/record-functions.md#record) | `record(expression, …)` | Creates a `record` from the keys and values of the parameter. |
| [`recordField`](functions/record-functions.md#recordfield) | `recordField(record, name)` | Returns the value of a single field from a record by name. |
| [`recordFields`](functions/record-functions.md#recordfields) | `recordFields(record)` | Returns all fields of a record as an array of key-value pairs. |
| [`recordFromFields`](functions/record-functions.md#recordfromfields) | `recordFromFields(fields)` | Creates a record from an array of key-value pairs. |
| [`recordKeys`](functions/record-functions.md#recordkeys) | `recordKeys(record)` | Returns the field names of a record as an array of strings. |
| [`recordValues`](functions/record-functions.md#recordvalues) | `recordValues(record)` | Returns the field values of a record as an array. |

## String functions

File: [`functions/string-functions.md`](functions/string-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`concat`](functions/string-functions.md#concat) | `concat(expression, … [, delimiter: ])` | Concatenates the expressions into a single string. |
| [`contains`](functions/string-functions.md#contains) | `contains(expression, substring [, caseSensitive])` | Searches the string expression for a substring. |
| [`decodeUrl`](functions/string-functions.md#decodeurl) | `decodeUrl(expression)` | Returns a URL-decoded string. |
| [`encodeUrl`](functions/string-functions.md#encodeurl) | `encodeUrl(expression)` | Encodes a URL string by replacing characters that aren't numbers or letters with percentage symbols and hexadecimal numbers. |
| [`endsWith`](functions/string-functions.md#endswith) | `endsWith(expression, suffix [, caseSensitive])` | Checks if a string expression ends with a suffix. |
| [`escape`](functions/string-functions.md#escape) | `escape(expression)` | Returns an escaped string. |
| [`getCharacter`](functions/string-functions.md#getcharacter) | `getCharacter(expression, position)` | Returns the character at a given position from a string expression. |
| [`indexOf`](functions/string-functions.md#indexof) | `indexOf(expression, substring [, from])` | Returns the index of the first occurrence of a substring in a string expression. |
| [`jsonField`](functions/string-functions.md#jsonfield) | `jsonField(expression, fieldName [, seek])` | Parses a JSON string and extracts one value selected by its name. |
| [`jsonPath`](functions/string-functions.md#jsonpath) | `jsonPath(expression, jsonPath [, seek])` | Parses a JSON string and extracts one value selected by a JSONPath expression. |
| [`lastIndexOf`](functions/string-functions.md#lastindexof) | `lastIndexOf(expression, substring [, from])` | Returns the index of the last occurrence of a substring in a string expression. |
| [`levenshteinDistance`](functions/string-functions.md#levenshteindistance) | `levenshteinDistance(expression, expression)` | Computes the Levenshtein distance between two input strings. |
| [`like`](functions/string-functions.md#like) | `like(expression, pattern)` | Tests if a string expression matches a pattern. |
| [`lower`](functions/string-functions.md#lower) | `lower(expression)` | Converts a string to lowercase. |
| [`matchesPattern`](functions/string-functions.md#matchespattern) | `matchesPattern(expression, pattern)` | Tests if a string expression matches the DPL pattern and returns `true` if it does, otherwise, returns `false`. |
| [`matchesPhrase`](functions/string-functions.md#matchesphrase) | `matchesPhrase(expression, phrase [, caseSensitive] [, wildcard])` | Matches a phrase against the input string expression using token matchers. |
| [`matchesValue`](functions/string-functions.md#matchesvalue) | `matchesValue(expression, value, … [, caseSensitive] [, wildcard])` | Searches records for a specific value in a given attribute. |
| [`parse`](functions/string-functions.md#parse) | `parse(expression, pattern)` | Extracts a single value from a string as specified in the pattern or a record if there are multiple named matchers. |
| [`parseAll`](functions/string-functions.md#parseall) | `parseAll(expression, pattern)` | Extracts several values from a string as specified in the pattern. |
| [`punctuation`](functions/string-functions.md#punctuation) | `punctuation(expression, [, count] [, withSpace])` | Extracts punctuation characters out of an input string. |
| [`replacePattern`](functions/string-functions.md#replacepattern) | `replacePattern(expression, pattern, replacement)` | Replaces each substring of a string that matches the DPL pattern with the given string. |
| [`replaceString`](functions/string-functions.md#replacestring) | `replaceString(expression, substring, replacement)` | Replaces each substring of a string with a given string. |
| [`splitByPattern`](functions/string-functions.md#splitbypattern) | `splitByPattern(expression, pattern)` | Splits a string into an array at each occurrence of the DPL pattern. |
| [`splitString`](functions/string-functions.md#splitstring) | `splitString(expression, pattern)` | Splits a string according to the parameters set.\ |
| [`startsWith`](functions/string-functions.md#startswith) | `startsWith(expression, prefix [, caseSensitive])` | Checks if a string expression starts with a prefix. |
| [`stringLength`](functions/string-functions.md#stringlength) | `stringLength(expression)` | Returns the length of a string expression. |
| [`substring`](functions/string-functions.md#substring) | `substring(expression [, from] [, to])` | Gets a code unit range using a start index (inclusive) and an end index (exclusive). |
| [`trim`](functions/string-functions.md#trim) | `trim(expression)` | Removes leading and trailing whitespaces. |
| [`unescape`](functions/string-functions.md#unescape) | `unescape(expression)` | Returns an unescaped string. |
| [`unescapeHtml`](functions/string-functions.md#unescapehtml) | `unescapeHtml(expression)` | Unescapes HTML in a string by replacing ASCII characters with HTML syntax. |
| [`upper`](functions/string-functions.md#upper) | `upper(expression)` | Converts a string to uppercase. |

## Time functions

File: [`functions/time-functions.md`](functions/time-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`duration`](functions/time-functions.md#duration) | `duration(value, unit)` | Creates a `duration` from the given amount and time unit. |
| [`formatTimestamp`](functions/time-functions.md#formattimestamp) | `formatTimestamp(timestamp [, interval] [, format] [, timezone] [, locale])` | Formats the timestamp according to a format string (using the defined interval). |
| [`getDayOfMonth`](functions/time-functions.md#getdayofmonth) | `getDayOfMonth(timestamp [, timezone])` | Extracts the day of the month from a timestamp. |
| [`getDayOfWeek`](functions/time-functions.md#getdayofweek) | `getDayOfWeek(timestamp [, timezone])` | Extracts the day of the week from a timestamp. |
| [`getDayOfYear`](functions/time-functions.md#getdayofyear) | `getDayOfYear(timestamp [, timezone])` | Extracts the day of the year from a timestamp. |
| [`getEnd`](functions/time-functions.md#getend) | `getEnd(timeframe)` | Extracts the end timestamp from a timeframe. |
| [`getHour`](functions/time-functions.md#gethour) | `getHour(timestamp [, timezone])` | Extracts the hour from a timestamp. |
| [`getMinute`](functions/time-functions.md#getminute) | `getMinute(timestamp [, timezone])` | Extracts the minute from a timestamp. |
| [`getMonth`](functions/time-functions.md#getmonth) | `getMonth(timestamp [, timezone])` | Extracts the month from a timestamp. |
| [`getStart`](functions/time-functions.md#getstart) | `getStart(timeframe)` | Extracts the start timestamp from a timeframe. |
| [`getSecond`](functions/time-functions.md#getsecond) | `getSecond(timestamp [, timezone])` | Extracts the second from a timestamp. |
| [`getYear`](functions/time-functions.md#getyear) | `getYear(timestamp [, timezone])` | Extracts the year from a timestamp. |
| [`getWeekOfYear`](functions/time-functions.md#getweekofyear) | `getWeekOfYear(timestamp [, timezone])` | Extracts the week of the year from a timestamp. |
| [`now`](functions/time-functions.md#now) | `now()` | Returns the current time as a fixed timestamp of the query start. |
| [`timeframe`](functions/time-functions.md#timeframe) | `timeframe(from [, to])` | Creates a `timeframe` structure from the given start and end timestamps. |
| [`timestamp`](functions/time-functions.md#timestamp) | `timestamp(year, month, day, hour, minute, second [, millis] [, micros] [, nanos] [, timezone])` | Creates a `timestamp` using provided values in mandatory parameters. |
| [`timestampFromUnixMillis`](functions/time-functions.md#timestampfromunixmillis) | `timestampFromUnixMillis(millis)` | Creates a `timestamp` from the given milliseconds since Unix epoch. |
| [`timestampFromUnixNanos`](functions/time-functions.md#timestampfromunixnanos) | `timestampFromUnixNanos(nanos)` | Creates a `timestamp` from the given nanoseconds since Unix epoch. |
| [`timestampFromUnixSeconds`](functions/time-functions.md#timestampfromunixseconds) | `timestampFromUnixSeconds(seconds)` | Creates a `timestamp` from the given seconds since Unix epoch. |
| [`unixMillisFromTimestamp`](functions/time-functions.md#unixmillisfromtimestamp) | `unixMillisFromTimestamp(timestamp)` | Converts a timestamp into milliseconds. |
| [`unixNanosFromTimestamp`](functions/time-functions.md#unixnanosfromtimestamp) | `unixNanosFromTimestamp(timestamp)` | Converts a timestamp into nanoseconds. |
| [`unixSecondsFromTimestamp`](functions/time-functions.md#unixsecondsfromtimestamp) | `unixSecondsFromTimestamp(timestamp)` | Converts a timestamp into seconds. |

## Vector distance functions

File: [`functions/vector-distance-functions.md`](functions/vector-distance-functions.md)

| Name | Syntax | Purpose |
|---|---|---|
| [`vectorL1Distance`](functions/vector-distance-functions.md#vectorl1distance) | `vectorL1Distance(firstExpression, secondExpression)` | Calculates the taxicab distance between numeric array expressions. |
| [`vectorL2Distance`](functions/vector-distance-functions.md#vectorl2distance) | `vectorL2Distance(firstExpression, secondExpression)` | Calculates the Euclidean distance between numeric array expressions. |
| [`vectorCosineDistance`](functions/vector-distance-functions.md#vectorcosinedistance) | `vectorCosineDistance(firstExpression, secondExpression)` | Calculates the cosine distance between numeric array expressions. |
| [`vectorInnerProductDistance`](functions/vector-distance-functions.md#vectorinnerproductdistance) | `vectorInnerProductDistance(firstExpression, secondExpression)` | Calculates the negative dot product between numeric array expressions. |
