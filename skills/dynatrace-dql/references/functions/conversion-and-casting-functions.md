# Conversion and casting functions

Use this file when a value has the wrong data type: type checks (`as*`, `type`), real conversions (`to*`), Base64/Base16 encoding, hex/number conversion, and building or inspecting `uid`, `uuid` and `smartscapeId` values. For the types themselves see [data types](../data-types.md).

## Contents

- [as* vs to*: semantics](#as-vs-to-semantics)
- [Casting matrix (as*)](#casting-matrix-as)
- [Conversion matrix (to*)](#conversion-matrix-to)
- [Choosing a function](#choosing-a-function)
- Casting: [asArray](#asarray) · [asBinary](#asbinary) · [asBoolean](#asboolean) · [asDouble](#asdouble) · [asDuration](#asduration) · [asIp](#asip) · [asLong](#aslong) · [asNumber](#asnumber) · [asRecord](#asrecord) · [asString](#asstring) · [asTimeframe](#astimeframe) · [asTimestamp](#astimestamp) · [asUid](#asuid)
- Encoding/bits: [decode](#decode) · [encode](#encode) · [getHighBits](#gethighbits) · [getLowBits](#getlowbits) · [hexStringToNumber](#hexstringtonumber) · [isUid128](#isuid128) · [isUid64](#isuid64) · [isUuid](#isuuid) · [numberToHexString](#numbertohexstring)
- Conversion: [toArray](#toarray) · [toBoolean](#toboolean) · [toDouble](#todouble) · [toDuration](#toduration) · [toIp](#toip) · [toLong](#tolong) · [toString](#tostring) · [toTimeframe](#totimeframe) · [toTimestamp](#totimestamp) · [toUid](#touid)
- Type and IDs: [type](#type) · [uid128](#uid128) · [uid64](#uid64) · [uuid](#uuid) · [smartscapeId](#smartscapeid) · [asSmartscapeId](#assmartscapeid) · [toSmartscapeId](#tosmartscapeid)
- [Common mistakes](#common-mistakes)

## as* vs to*: semantics

- **`as*` (cast, no conversion):** returns the value unchanged if it already has the target type, otherwise `null`. Documented as `asT(arg) => if(typeOf(arg) == 'T', arg)`. Typical use: after [`parse`](../commands/extraction-and-parsing-commands.md#parse) or on fields of unknown/variant type, to pick out values of one type. The docs also state that `as*` raises an exception (instead of `null`) when applied to a strongly typed field of an incompatible type; the per-function examples only show `null` results.
- **`to*` (convert):** transforms a value of a supported source type into the target type (e.g. string `"3"` -> long `3`). Unparsable input yields `null`. If the argument is an `array`, `to*` (except `toArray` and `toString`) converts only the element at position 0; use an iterative expression (`toLong(a[])`) to convert every element.
- The docs note that `asBoolean`, `asDouble` and `asTimestamp` also accept `variant<T>` of their type.

```dql
...
| parse content, "LD'DQL 'KVP{LD:key'='(LONG:valueLong| BOOLEAN:valueBoolean| [!;]*:valueStr)';'?}:q"
| fields timestamp, asLong(q[workTime])
```

## Casting matrix (as*)

Each `as*` function passes through exactly one input type; every other input gives `null` (or an exception on strongly typed fields, see above).

| Input type | Function that returns it unchanged |
|---|---|
| Integer | `asInteger`, `asNumber` (returns `Integer`) |
| Long | `asLong`, `asNumber` (returns `Long`) |
| Double | `asDouble`, `asNumber` (returns `Double`) |
| String | `asString` |
| Boolean | `asBoolean` |
| Timestamp | `asTimestamp` |
| Duration | `asDuration` |
| Timeframe | `asTimeframe` |
| Geopoint | `asGeopoint` |
| IpAddress | `asIpAddress` (function documented below as [`asIp`](#asip)) |
| SummaryStats | `asSummaryStats` |
| Binary | `asBinary` |
| Uid | `asUid` |
| smartscapeId | `asSmartscapeId` |
| Array | `asArray` |
| Record | `asRecord` |

**Note:** the official matrix lists `asInteger`, `asGeopoint`, `asIpAddress` and `asSummaryStats` as columns but has no function entries for them; treat them as not documented. In the official matrix the check marks for the Uid, smartscapeId, Array and Record rows are shifted (e.g. Uid is checked under `asArray`); the table above follows the documented per-function behavior (`asUid` on a uid returns the uid; `asArray` on an array returns the array).

## Conversion matrix (to*)

Accepted source types per documented parameter list (yes = accepted). "arr" = array argument, element 0 converted.

| Source \ Target | toArray | toBoolean | toDouble | toLong | toDuration | toTimestamp | toTimeframe | toIp | toString | toUid | toSmartscapeId |
|---|---|---|---|---|---|---|---|---|---|---|---|
| boolean | yes | yes | yes (1/0) | yes (1/0) | | | | | yes | | |
| long | yes | yes (0 -> false) | yes | yes | yes (ns) | yes (ns since epoch) | | yes (example) | yes (example) | yes ("number") | |
| double | yes | yes | yes | yes (truncates) | yes (ns) | yes | | | yes | yes ("number") | |
| string | yes | yes | yes | yes | yes (number of ns only) | yes | yes (`from/to`) | yes | yes (identity) | yes | yes |
| duration | yes | | yes (ns) | yes (ns) | yes | | | | yes | | |
| timestamp | yes | | yes (ns since epoch) | yes (ns since epoch) | | yes | | | yes | | |
| timeframe | yes | | | | yes (length) | | yes | | yes | | |
| ip | yes | | yes | yes | | | | yes | yes | | |
| record | yes | | | | | | | | yes (JSON) | | |
| uid | | | | | | | | | | yes | |
| array | itself | arr | arr | arr | arr | arr | arr | iterative example only | yes (whole array) | arr | arr |

## Choosing a function

| Situation | Use |
|---|---|
| Keep only values already of type T (e.g. after `parse` with alternatives) | `asT(x)` |
| Value is a string/number that must become T | `toT(x)` |
| Convert every element of an array | `toT(arr[])` (iterative expression) |
| Wrap a scalar into an array, keep arrays as-is | `toArray(x)` |
| Find out a value's type at runtime | `type(x)`; `type(x, withSubtype: true)` for `ip/ipv4`, `uid/uuid`, ... |
| Epoch nanoseconds -> timestamp | `toTimestamp(longValue)` |
| Timestamp/duration -> nanoseconds | `toLong(x)` |
| Number <-> hex text | `hexStringToNumber` / `numberToHexString` |
| Base64/Base16 | `encodeBase64`/`encodeBase16`, `decodeBase64ToString`/`decodeBase64ToBinary`/`decodeBase16ToString`/`decodeBase16ToBinary` |
| Build a uid from longs | `uid64(l)`, `uid128(hi, lo)`, `uuid(hi, lo)` |
| Parse a uid/uuid string | `toUid(s)` |
| Split a uid or ip into longs | `getHighBits` / `getLowBits` |
| Check uid subtype | `isUid64` / `isUid128` / `isUuid` |
| Entity ID string -> smartscapeId | `toSmartscapeId(s)`; from parts: `smartscapeId("HOST", 123)` |

## asArray

Returns the value if it is an `array`, otherwise `null`.

**Syntax**
```
asArray(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | array | yes | | Value to cast |

**Returns:** `array`; `null` for non-arrays.

```dql
data record(a = array(2, 3, 7, 7, 1)), record(a = "DQL is awesome!"), record(a = 3.14)
| fieldsAdd type(a), asArray(a)   // -> [2, 3, 7, 7, 1], null, null
```

## asBinary

Returns the value (byte array) if it is `binary`, otherwise `null`.

**Syntax**
```
asBinary(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | binary | yes | | Value to cast |

**Returns:** `binary`; `null` otherwise.

```dql
data record(a = "dynatrace"), record(a = decodeBase64ToBinary("ZHluYXRyYWNl"))
| fieldsAdd type(a), asBinary(a)   // string -> null; binary -> ZHluYXRyYWNl
```

## asBoolean

Returns the value if it is `boolean`, otherwise `null`.

**Syntax**
```
asBoolean(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | boolean | yes | | Value to cast |

**Returns:** `boolean`; `null` otherwise (string `"true"` -> `null`, long `1` -> `null`).

```dql
data record(a = true), record(a = "true"), record(a = 1)
| fieldsAdd type(a), asBoolean(a)   // -> true, null, null
```

## asDouble

Returns the value if it is `double`, otherwise `null`.

**Syntax**
```
asDouble(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | double | yes | | Value to cast |

**Returns:** `double`; `null` otherwise. A `long` is not a double: `asDouble(3)` -> `null`.

```dql
data record(a = 3), record(a = 3.14), record(a = "3.14")
| fieldsAdd type(a), asDouble(a)   // -> null, 3.14, null
```

## asDuration

Returns the value if it is `duration`, otherwise `null`.

**Syntax**
```
asDuration(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | duration | yes | | Value to cast |

**Returns:** `duration`; `null` for double, timeframe, and strings such as `"42"` or `"42s"`.

```dql
data record(a = 15s), record(a = 3.14), record(a = "42s")
| fieldsAdd type(a), asDuration(a)   // -> 15 s, null, null
```

## asIp

Casts to an IP address.

**Syntax**
```
asIp(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string expression, ip address | yes | | Expression to cast |

**Returns:** `ip`. Although the parameter lists string, the documented example returns `null` for the string `"10.0.0.1"`; use `toIp` to parse strings.

```dql
data record(a = ip("127.0.0.1")), record(a = "10.0.0.1")
| fieldsAdd type(a), asIp(a)   // -> 127.0.0.1, null
```

## asLong

Returns the value if it is `long`, otherwise `null`.

**Syntax**
```
asLong(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | long | yes | | Value to cast |

**Returns:** `long`; `null` otherwise (double `3.14` -> `null`, string `"3"` -> `null`).

```dql
data record(a = 3), record(a = 3.14), record(a = "3")
| fieldsAdd type(a), asLong(a)   // -> 3, null, null
```

## asNumber

Returns the value unchanged if it is numeric (`integer`, `long`, `double`), otherwise `null`.

**Syntax**
```
asNumber(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | double, long | yes | | Value to cast |

**Returns:** `double` or `long` (input type preserved); `null` for strings and other types.

```dql
data record(a = 3), record(a = 3.14), record(a = "3.14")
| fieldsAdd type(a), asNumber(a)   // -> 3, 3.14, null
```

## asRecord

Returns the value if it is a `record`, otherwise `null`.

**Syntax**
```
asRecord(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | record | yes | | Value to cast |

**Returns:** `record`; `null` otherwise (including arrays).

```dql
data record(a = record(b = 3)), record(a = 3.14), record(a = array(2, 3))
| fieldsAdd type(a), asRecord(a)   // -> {b: 3}, null, null
```

## asString

Returns the value if it is a `string`, otherwise `null`.

**Syntax**
```
asString(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | string | yes | | Value to cast |

**Returns:** `string`; `null` for arrays, numbers, records, etc. (use `toString` to stringify).

```dql
data record(a = array(1, 2, 3)), record(a = 3.14), record(a = "DQL is awesome!")
| fieldsAdd type(a), asString(a)   // -> null, null, "DQL is awesome!"
```

## asTimeframe

Returns the value if it is a `timeframe`, otherwise `null`.

**Syntax**
```
asTimeframe(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | timeframe | yes | | Value to cast |

**Returns:** `timeframe`; `null` otherwise, including a `"start/end"` string (use `toTimeframe`).

```dql
data record(tf = timeframe(from: - 24h, to: - 2h)),
     record(tf = "2019-08-01T15:30:00.000-0400/2019-08-01T22:00:00.000-0400")
| fieldsAdd type(tf), asTimeframe(tf)   // -> timeframe, null
```

## asTimestamp

Returns the value if it is a `timestamp`, otherwise `null`. To convert `long`, `double` or `string` values, use [`toTimestamp`](#totimestamp).

**Syntax**
```
asTimestamp(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | timestamp | yes | | Value to cast |

**Returns:** `timestamp`; `null` for epoch longs and ISO strings.

```dql
data record(timestamp = timestamp(2019, 8, 1, 13, 30, 0)),
     record(timestamp = 1564666200000000000),
     record(timestamp = "2019-08-01T09:30:00.000-0400")
| fieldsAdd type(timestamp), asTimestamp(timestamp)
// -> 2019-08-01T13:30:00.000Z, null, null
```

## asUid

Returns the value if it is a `uid`, otherwise `null`.

**Syntax**
```
asUid(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | uid | yes | | Value to cast |

**Returns:** `uid`; `null` otherwise.

```dql
data record(a = uid64(123)), record(a = 123)
| fields asUid(a)   // -> 000000000000007b, null
```

## decode

Decodes Base64 or Base16 (hex) text into a string or binary value. Four functions:

**Syntax**
```
decodeBase64ToBinary(expression)
decodeBase64ToString(expression)
decodeBase16ToBinary(expression)
decodeBase16ToString(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Encoded string |

**Returns:** `binary` (`...ToBinary`) or `string` (`...ToString`). Returns `null` if the encoding format does not match the outcome format.

```dql
data record(b64 = "RFFMIGlzIGF3ZXNvbWUh", hex = "44514c20697320617765736f6d6521")
| fieldsAdd decodeBase64ToString(b64),   // -> "DQL is awesome!"
            decodeBase16ToString(hex)    // -> "DQL is awesome!"
```

## encode

Encodes a string or binary value as Base64 or Base16 (lowercase hex) text.

**Syntax**
```
encodeBase64(expression)
encodeBase16(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, binary | yes | | Value to encode |

**Returns:** `string`.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd encodeBase16(content),   // -> 44514c20697320617765736f6d6521
            encodeBase64(content)    // -> RFFMIGlzIGF3ZXNvbWUh
```

## getHighBits

Most significant 64 bits of a `uid` or `ip` as a `long`.

**Syntax**
```
getHighBits(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | uid, ip address | yes | | Value to split |

**Returns:** `long`; `null` for any other type. `uid64` and IPv4 addresses return `0` (they fit in the low bits).

```dql
data record(a = uid128(123, 456)), record(a = ip("2001:0db8:0000:0000:0000:8a2e:0370:7334")), record(a = "foo")
| fields a, getHighBits(a)   // -> 123, 2306139568115548160, null
```

## getLowBits

Least significant 64 bits of a `uid` or `ip` as a `long`.

**Syntax**
```
getLowBits(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | uid, ip address | yes | | Value to split |

**Returns:** `long`; `null` for any other type. Values are signed: `ip("192.168.0.1")` -> `-1062731775`.

```dql
data record(a = uid64(123)), record(a = uuid(123, 456)), record(a = ip("127.0.0.1")), record(a = 1)
| fields a, getLowBits(a)   // -> 123, 456, 2130706433, null
```

## hexStringToNumber

Parses a hexadecimal string into a number. The `0x`/`0X` prefix is optional.

**Syntax**
```
hexStringToNumber(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string expression | yes | | Hex text |

**Returns:** `double` or `long`.

```dql
data record(a = "0x7f"), record(a = "100"), record(a = "0X80000000")
| fieldsAdd hexStringToNumber(a)   // -> 127, 256, 2147483648
```

## isUid128

Tests whether a `uid` has subtype `uid128`.

**Syntax**
```
isUid128(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | uid | yes | | uid to test |

**Returns:** `boolean`. A `uuid` is not `uid128` (-> `false`). `toUid` on a 32-hex-digit string yields `uid128`.

## isUid64

Tests whether a `uid` has subtype `uid64`.

**Syntax**
```
isUid64(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | uid | yes | | uid to test |

**Returns:** `boolean`. `toUid` on a 16-hex-digit string yields `uid64`.

## isUuid

Tests whether a `uid` has subtype `uuid`.

**Syntax**
```
isUuid(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | uid | yes | | uid to test |

**Returns:** `boolean`. `toUid` on a dashed `8-4-4-4-12` string yields `uuid`.

Shared example for the three tests:

```dql
data record(a = uid64(123)),
     record(a = toUid("000000000000007c00000000000001c8")),
     record(a = toUid("00000000-0000-007c-0000-0000000001c8"))
| fieldsAdd isUid64(a), isUid128(a), isUuid(a)
```

| a | isUid64 | isUid128 | isUuid |
|---|---|---|---|
| `000000000000007b` | true | false | false |
| `000000000000007c00000000000001c8` | false | true | false |
| `00000000-0000-007c-0000-0000000001c8` | false | false | true |

## numberToHexString

Formats a number as a lowercase hexadecimal string (no `0x` prefix).

**Syntax**
```
numberToHexString(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | numeric expression | yes | | Number to format |

**Returns:** `string`.

```dql
data record(a = 127), record(a = 256), record(a = 2147483648)
| fieldsAdd numberToHexString(a)   // -> 7f, 100, 80000000
```

## toArray

Returns arrays unchanged; wraps any other value in a single-element array.

**Syntax**
```
toArray(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | Value to wrap |

**Returns:** `array`.

```dql
data record(a = array(2, 3)), record(a = "DQL is awesome!"), record(a = 3.14)
| fieldsAdd toArray(a)   // -> [2, 3], ["DQL is awesome!"], [3.14]
```

## toBoolean

Converts a value to `boolean`. For an array argument, element 0 is converted.

**Syntax**
```
toBoolean(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | boolean, double, long, string, array | yes | | Value to convert |

**Returns:** `boolean`.
- Strings: `"true"` (case-insensitive) -> `true`. The text says other strings become `false`, but the examples show `"yes"` -> `null` and `"false"` -> `false`; do not rely on arbitrary strings mapping to `false`.
- Numbers: `0` -> `false`, any other number (including negatives and `-0.5`) -> `true`.
- `null` stays `null`.

```dql
data record(a = array(true, "false", null, 0, 1, -0.5, -1))
| fieldsAdd toBoolean(a[])   // -> [true, false, null, false, true, false, true]
```

| a | type(a) | toBoolean(a) |
|---|---|---|
| `"true"` | string | true |
| `"yes"` | string | null |
| `0` | long | false |
| `2` | long | true |

**Note:** in the iterative example `-0.5` became `false`, contradicting "other numeric values -> true"; treat fractional values as undocumented.

## toDouble

Converts a value to `double`. For an array argument, element 0 is converted.

**Syntax**
```
toDouble(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | double, long, string, boolean, ip, timestamp, duration, array | yes | | Value to convert |

**Returns:** `double`. `true` -> `1`, `false` -> `0`; timestamp -> nanoseconds since epoch; duration -> nanoseconds; ip -> numeric address (`10.0.0.1` -> `167772161`). Unparsable strings (`"1A3"`, `"false"`, `"true"`) -> `null`.

```dql
data record(a = array("0.85", -1.5, 3, "1A3", false, "false", true, "true", 1.6e-3))
| fieldsAdd toDouble(a[])   // -> [0.85, -1.5, 3, null, 0, null, 1, null, 0.0016]
```

## toDuration

Converts a value to `duration`. For an array argument, element 0 is converted.

**Syntax**
```
toDuration(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | duration, double, long, string, timeframe, array | yes | | Value to convert |

**Returns:** `duration`. Numbers are nanoseconds (`3.14` -> `3 ns`, fraction dropped); numeric strings are nanoseconds (`"42"` -> `42 ns`); a duration literal string such as `"42s"` -> `null`; a timeframe -> its length (`6.5 h` in the example).

```dql
data record(a = array(15s, 3.14, "42"))
| fieldsAdd toDuration(a[])   // -> [15s, 3ns, 42ns]
```

## toIp

Converts an expression to an IP address.

**Syntax**
```
toIp(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string expression, ip address | yes | | Value to convert |

**Returns:** `ip`. Invalid addresses (`"300.0.0.1"`) -> `null`. The example also converts a `long` (`1234567890` -> `73.150.2.210`) although `long` is not in the parameter list.

```dql
data record(a = "10.0.0.1"), record(a = "300.0.0.1"), record(a = 1234567890)
| fieldsAdd toIp(a)   // -> 10.0.0.1, null, 73.150.2.210
```

## toLong

Converts a value to `long`. For an array argument, element 0 is converted.

**Syntax**
```
toLong(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | long, double, string, boolean, ip, timestamp, duration, array | yes | | Value to convert |

**Returns:** `long`. Doubles are truncated (`3.14` -> `3`); `true`/`false` -> `1`/`0`; ip -> numeric address; duration -> nanoseconds (`15s` -> `15000000000`); timestamp -> nanoseconds since epoch.

```dql
data record(a = array(3, 3.14, "3", true, false))
| fieldsAdd toLong(a[])   // -> [3, 3, 3, 1, 0]
```

## toString

Returns the string representation of a value.

**Syntax**
```
toString(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | double, boolean, timestamp, timeframe, duration, ip, array, record | yes | | Value to render |

**Returns:** `string`. Notable formats from the examples: duration `5m` -> `"05:00.000000000"`; timestamp -> `"2019-08-01T13:30:00.000000000 +0000"`; timeframe -> `"<start> +0000/<end> +0000"`; record -> JSON (`{"content":"A nested record"}`); arrays -> `[1, 2, 3]`. `long` and `string` inputs also work in the example.

## toTimeframe

Converts a value to `timeframe`. For an array argument, element 0 is converted.

**Syntax**
```
toTimeframe(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | timeframe, string, array | yes | | Value to convert |

**Returns:** `timeframe`. Strings use the `start/end` form.

```dql
data record(tf = "2019-08-01T09:30:00.000-0400/2019-08-01T16:00:00.000-0400")
| fieldsAdd toTimeframe(tf)   // -> start 2019-08-01T13:30:00.000Z, end 2019-08-01T20:00:00.000Z
```

## toTimestamp

Converts a value to `timestamp`. For an array argument, element 0 is converted. Use `asTimestamp` if you only want values that already are timestamps.

**Syntax**
```
toTimestamp(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | timestamp, double, long, string, array | yes | | Value to convert |

**Returns:** `timestamp`. Numbers are nanoseconds since epoch; strings are ISO-8601 with offset.

```dql
data record(a = array(toTimestamp("2019-08-01T09:30:00.000-0400"),
                      1564666200000000000,
                      "2019-08-01T09:30:00.000-0400"))
| fieldsAdd toTimestamp(a[])   // -> three times 2019-08-01T13:30:00.000Z
```

## toUid

Converts a value to `uid`. For an array argument, element 0 is converted.

**Syntax**
```
toUid(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | number, string, uid, array | yes | | Value to convert |

**Returns:** `uid`. The subtype follows the input: number -> `uid64`; 16 hex digits -> `uid64`; 32 hex digits -> `uid128`; dashed UUID string -> `uuid`.

```dql
data record(a = "550e8400-e29b-41d4-a716-446655440000", b = 123, c = uid64(456), d = array(123))
| fields toUid(a), toUid(b), toUid(c), toUid(d)
// -> 550e8400-e29b-41d4-a716-446655440000, 000000000000007b, 00000000000001c8, 000000000000007b
```

## type

Returns the type name of a value as a `string`.

**Syntax**
```
type(expression [, withSubtype])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | Value to inspect |
| withSubtype | boolean | no | not documented (example implies `false`) | Append subtype |

**Returns:** `string`. Values seen: `array`, `boolean`, `long`, `double`, `duration`, `ip`, `string`, `timeframe`, `timestamp`, `record`, `uid`, `binary`, `smartscape_id`. With `withSubtype: true`: `ip/ipv4`, `ip/ipv6`, `uid/uid64`, `uid/uid128`, `uid/uuid`; other types are unchanged.

```dql
data record(a = toIp("2001:0db8:0000:0000:0000:8a2e:0370:7334")), record(a = uuid(123, 456))
| fieldsAdd type(a), type(a, withSubtype: true)   // -> ip, ip/ipv6 ; uid, uid/uuid
```

**Note:** the casting pseudocode above uses `typeOf`; the actual DQL function is `type`.

## uid128

Creates a `uid` of subtype `uid128` from two longs.

**Syntax**
```
uid128(mostSignificantBits, leastSignificantBits)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| mostSignificantBits | long | yes | | High 64 bits |
| leastSignificantBits | long | yes | | Low 64 bits |

**Returns:** `uid`. `uid128(123, 456)` -> `000000000000007b00000000000001c8`.

## uid64

Creates a `uid` of subtype `uid64` from a long.

**Syntax**
```
uid64(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | long | yes | | 64-bit value |

**Returns:** `uid`. `uid64(123)` -> `000000000000007b`.

## uuid

Creates a `uid` of subtype `uuid` from two longs.

**Syntax**
```
uuid(mostSignificantBits, leastSignificantBits)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| mostSignificantBits | long | yes | | High 64 bits |
| leastSignificantBits | long | yes | | Low 64 bits |

**Returns:** `uid`. `uuid(123, 456)` -> `00000000-0000-007b-0000-0000000001c8`.

## smartscapeId

Builds a `smartscapeId` from an entity type string and a numeric ID.

**Syntax**
```
smartscapeId(type, numericId)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| type | string | yes | | Entity type, e.g. `"HOST"` |
| numericId | long | yes | | Numeric ID |

**Returns:** `smartscapeId`. The ID is rendered as uppercase 16-digit hex.

```dql
data record(a = "HOST", b = 123)
| fields smartscapeId(a, b)   // -> HOST-000000000000007B
```

## asSmartscapeId

Returns the value if it is a `smartscapeId`, otherwise `null`.

**Syntax**
```
asSmartscapeId(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | string, smartscapeID | yes | | Value to cast |

**Returns:** `smartscapeId` or `null`. A string that looks like an entity ID is still a string and returns `null`; use `toSmartscapeId` for strings.

```dql
data record(a = "SERVICE-00590715D82398FE"),
     record(a = toSmartscapeId("SERVICE-00590715D82398FE")),
     record(a = 1)
| fieldsAdd type(a), asSmartscapeId(a)
// -> string/null ; smartscape_id/SERVICE-00590715D82398FE ; long/null
```

## toSmartscapeId

Converts a value to `smartscapeId`. For an array argument, only element 0 is converted.

**Syntax**
```
toSmartscapeId(value)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | string, array | yes | | Entity ID text such as `"SERVICE-02E04D7E459555EC"` |

**Returns:** `smartscapeId`.

```dql
data record(a = "SERVICE-02E04D7E459555EC", b = array("DISK-000392498B505BD0"))
| fields toSmartscapeId(a), toSmartscapeId(b)   // -> SERVICE-02E04D7E459555EC, DISK-000392498B505BD0
```

## Common mistakes

- `asLong("42")` / `asDouble("3.14")` to parse text -> returns `null`; use `toLong("42")` / `toDouble("3.14")`.
- `asDouble(longField)` -> `null` for longs; use `asNumber` (keeps long or double) or `toDouble`.
- `asTimestamp(1564666200000000000)` -> `null`; use `toTimestamp(...)` (nanoseconds since epoch).
- `asIp("10.0.0.1")` -> `null`; use `toIp("10.0.0.1")`.
- `asSmartscapeId("HOST-...")` on a string -> `null`; use `toSmartscapeId("HOST-...")`.
- `toDuration("42s")` -> `null`; numeric strings are nanoseconds (`toDuration("42")` = `42 ns`). Use duration literals (`42s`) instead.
- `toDuration(3)` expecting 3 seconds -> `3 ns`: numbers are nanoseconds; write a duration literal such as `3s` instead.
- `toLong(arrayField)` expecting all elements -> only element 0 is converted; use `toLong(arrayField[])`.
- `toBoolean("yes")` expecting `true` -> `null`; only `"true"` (any case) maps to `true`.
- `asString(42)` to stringify -> `null`; use `toString(42)`.
- Comparing `type(x) == "uuid"` -> `type` returns `uid`; use `type(x, withSubtype: true) == "uid/uuid"` or `isUuid(x)`.
- Expecting `getHighBits(ip("10.0.0.1"))` to be non-zero -> IPv4 lives in the low bits; use `getLowBits`.
