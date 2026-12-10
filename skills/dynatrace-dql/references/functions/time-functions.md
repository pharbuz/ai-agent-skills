# Time functions

Use this file when you need to build, convert, format, or decompose `timestamp`, `duration`, and `timeframe` values in DQL: creating durations from numbers, formatting timestamps as strings, extracting calendar parts (hour, weekday, month), working with timeframes, and converting to/from Unix epoch numbers.

## Contents

- [Choosing between time functions](#choosing-between-time-functions)
- [duration](#duration)
- [formatTimestamp](#formattimestamp)
- [getDayOfMonth](#getdayofmonth)
- [getDayOfWeek](#getdayofweek)
- [getDayOfYear](#getdayofyear)
- [getEnd](#getend)
- [getHour](#gethour)
- [getMinute](#getminute)
- [getMonth](#getmonth)
- [getStart](#getstart)
- [getSecond](#getsecond)
- [getYear](#getyear)
- [getWeekOfYear](#getweekofyear)
- [now](#now)
- [timeframe](#timeframe)
- [timestamp](#timestamp)
- [timestampFromUnixMillis](#timestampfromunixmillis)
- [timestampFromUnixNanos](#timestampfromunixnanos)
- [timestampFromUnixSeconds](#timestampfromunixseconds)
- [unixMillisFromTimestamp](#unixmillisfromtimestamp)
- [unixNanosFromTimestamp](#unixnanosfromtimestamp)
- [unixSecondsFromTimestamp](#unixsecondsfromtimestamp)
- [Common mistakes](#common-mistakes)

## Choosing between time functions

| Goal | Use | Why |
|---|---|---|
| Numeric field + unit string -> duration | `duration(value, unit)` | Unit can be dynamic (from a field). For constants, a duration literal such as `5m` or `1h` is simpler. |
| Timestamp -> human-readable / grouping string | `formatTimestamp(ts, format:"...")` | Supports `interval`, `timezone`, `locale`. Returns `string`, so do not use it for time arithmetic. |
| Timestamp -> numeric calendar part (for filters, `by:` grouping) | `getHour`, `getDayOfWeek`, `getMonth`, ... | Returns `long`; cheaper to compare than strings. All accept an optional `timezone`. |
| Epoch number field -> timestamp | `timestampFromUnixSeconds` / `Millis` / `Nanos` | Pick the variant that matches the field's unit; a wrong unit gives a wildly wrong date. |
| Timestamp -> epoch number | `unixSecondsFromTimestamp` / `Millis` / `Nanos` | Returns `long`. |
| Calendar components -> timestamp | `timestamp(year, month, day, hour, minute, second, ...)` | Use when the parts are separate fields; optional `timezone`. |
| ISO 8601 / other string -> timestamp | `toTimestamp` | See [conversion functions](conversion-and-casting-functions.md). |
| Build a start/end pair | `timeframe(from, to)`; read back with `getStart` / `getEnd` | A duration in `from`/`to` is an offset from `now()`. |
| Current time | `now()` | Fixed at query start; identical in every record. |

**Timezone handling:** `formatTimestamp`, `timestamp`, and all `get*` calendar functions take an optional `timezone` string (IANA TZDB names such as `"UTC"`, `"US/Eastern"`, `"Europe/Berlin"`). The default when `timezone` is omitted is not stated in the docs. In the documented examples the `get*` functions returned UTC-based values, while `formatTimestamp` without `timezone` rendered in the session's timezone (Europe/Berlin in the example). Pass `timezone:` explicitly whenever the result must be deterministic.

**Null behavior:** not documented for the functions in this file.

## duration

Creates a `duration` from a numeric amount and a time unit.

**Syntax**
```
duration(value, unit)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| value | long, double | yes | | The numeric amount. |
| unit | string | yes | | The time unit. |

**Returns:** `duration`.

**Notes:**
- Unit strings shown in the docs: `"ns"`, `"ms"`, `"s"`, `"h"`. The full list of accepted unit strings is not documented on this page; see [data types](../data-types.md) for duration literals.
- Both parameters may be field references, which is the main reason to prefer it over a literal.

```dql
data record(value = 1000, unit = "ns"),
     record(value = 60, unit = "s"),
     record(value = 1000 * 60 * 60 * 24, unit = "ms"),
     record(value = 24, unit = "h")
| fieldsAdd duration(value, unit)
// -> 1 µs, 1 min, 1 D, 1 D
```

## formatTimestamp

Formats a timestamp as a string using a pattern, optionally aligning it to an interval first and rendering it in a given timezone and locale.

**Syntax**
```
formatTimestamp(timestamp [, interval] [, format] [, timezone] [, locale])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | The timestamp to format. |
| interval | duration | no | | Duration used to align (bucket) the timestamp before formatting. Must be constant. |
| format | string | no | `"yyyy-mm-dd't'hh:mm:ss.sssssssss"` | The formatting pattern. Must be constant. |
| timezone | string | no | not documented | Timezone for formatting. Must be a string literal. IANA Time Zone Database (TZDB) IDs, as used by Java `ZoneId`. |
| locale | string | no | not documented | Locale for formatting (e.g. day/month names). Must be a string literal. ISO-639 language code, optionally followed by `-` and an ISO-3166 country code, e.g. `"en-US"`. |

**Returns:** `string`.

**Format pattern rules:**
- The default pattern is documented verbatim as `"yyyy-mm-dd't'hh:mm:ss.sssssssss"` (all lowercase, which in Java letters would mean minutes/12-hour clock); treat it as unreliable and always pass an explicit `format:`.
- Patterns follow the Java `DateTimeFormatter` pattern letters.
- Every letter `A`-`Z` and `a`-`z` is reserved as a pattern letter. An unrecognized pattern letter causes an error.
- Non-letter characters other than `[`, `]`, `{`, `}`, `#` and the single quote are copied to the output as-is. Wrap literal text in single quotes anyway (for example `'T'`) so future pattern changes cannot alter your output.

Pattern letters used in the documented examples:

| Pattern | Meaning | Example output (for 2019-08-01) |
|---|---|---|
| `yyyy` / `y` | year | `2019` |
| `MM` / `M` | month of year (padded / unpadded) | `08` / `8` |
| `dd` | day of month | `01` |
| `w` | week of year (locale-dependent) | `31` |
| `E` | abbreviated day name (locale-dependent) | `Thu` |
| `HH` / `H` | hour of day 0-23 | `15` |
| `mm` | minute of hour | `30` |
| `VV` | timezone ID | `Europe/Berlin` |

Other Java `DateTimeFormatter` letters (for example `ss` seconds, `SSS` fraction, `a` AM/PM, `hh` 1-12 hour, `XXX` offset) follow standard Java semantics. Note that pattern letters are case-sensitive: `mm` is minutes and `MM` is month.

**Notes:**
- `interval` is the way to produce bucket labels (e.g. hourly) directly from a timestamp.
- ISO 8601 timestamp strings can be parsed into the `timestamp` type (with `toTimestamp`); `formatTimestamp` goes the other way.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd formatted = formatTimestamp(timestamp, format:"MM-dd-yyyy"),
            dayofWeek = formatTimestamp(timestamp, format:"E", locale:"en-US"),
            time      = formatTimestamp(timestamp, format:"HH:mm, VV"),
            timeET    = formatTimestamp(timestamp, format:"HH:mm, VV", timezone:"US/Eastern")
// formatted -> "08-01-2019", dayofWeek -> "Thu",
// time -> "15:30, Europe/Berlin" (session timezone), timeET -> "09:30, US/Eastern"
```

## getDayOfMonth

Extracts the day of the month.

**Syntax**
```
getDayOfMonth(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getDayOfMonth(timestamp)   // -> 1
```

## getDayOfWeek

Extracts the ISO day of the week: `1` = Monday ... `7` = Sunday (weeks start on Monday).

**Syntax**
```
getDayOfWeek(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long` (1-7).

**Notes:**
- The docs state that this function always uses UTC, yet also list the optional `timezone` parameter (added later). Pass `timezone:` explicitly if the weekday must reflect a local day boundary, and verify the result.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getDayOfWeek(timestamp)   // -> 4 (Thursday)
```

## getDayOfYear

Extracts the day of the year.

**Syntax**
```
getDayOfYear(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getDayOfYear(timestamp)   // -> 213
```

## getEnd

Extracts the end timestamp of a timeframe.

**Syntax**
```
getEnd(timeframe)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timeframe | timeframe | yes | | Source timeframe. |

**Returns:** `timestamp`.

```dql
data record(timeframe = timeframe(from:"2019-08-01T09:30:00.000-0400", to:"2019-08-01T09:35:00.000-0400"))
| fieldsAdd getEnd(timeframe)   // -> 2019-08-01T13:35:00.000Z
```

## getHour

Extracts the hour of the day (0-23).

**Syntax**
```
getHour(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd utcHour = getHour(timestamp),                       // -> 13
            nyHour  = getHour(timestamp, timezone:"US/Eastern")
```

## getMinute

Extracts the minute of the hour.

**Syntax**
```
getMinute(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getMinute(timestamp)   // -> 30
```

## getMonth

Extracts the month of the year (1-12).

**Syntax**
```
getMonth(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getMonth(timestamp)   // -> 8
```

## getStart

Extracts the start timestamp of a timeframe.

**Syntax**
```
getStart(timeframe)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timeframe | timeframe | yes | | Source timeframe. |

**Returns:** `timestamp`.

```dql
data record(timeframe = timeframe(from:"2019-08-01T09:30:00.000-0400", to:"2019-08-01T09:35:00.000-0400"))
| fieldsAdd getStart(timeframe)   // -> 2019-08-01T13:30:00.000Z
```

## getSecond

Extracts the second of the minute.

**Syntax**
```
getSecond(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getSecond(timestamp)   // -> 0
```

## getYear

Extracts the year.

**Syntax**
```
getYear(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getYear(timestamp)   // -> 2019
```

## getWeekOfYear

Extracts the week of the year.

**Syntax**
```
getWeekOfYear(timestamp [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Source timestamp. |
| timezone | string | no | not documented | Timezone to evaluate in. |

**Returns:** `long`.

**Notes:** the week-numbering rule (ISO 8601 or other) is not documented.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd getWeekOfYear(timestamp)   // -> 31
```

## now

Returns the current time, fixed at the moment the query started.

**Syntax**
```
now()
```

**Returns:** `timestamp`. Every record in a query gets the same value.

```dql
fetch logs, from: now() - 2h
| filter timestamp > now() - 15m
```

## timeframe

Creates a `timeframe` (start/end pair) value.

**Syntax**
```
timeframe(from [, to])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| from | string, timestamp, duration | yes | | Start. A duration is treated as an offset from `now()`. |
| to | duration, string, timestamp | no | `now()` | End. A duration is treated as an offset from `now()`. |

**Returns:** `timeframe`.

**Notes:**
- String arguments are timestamp strings such as `"2019-08-01T09:30:00.000-0400"`.
- Use `getStart` / `getEnd` to extract the bounds again.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd timeframe(from:timestamp - 5m, to: timestamp)
// -> start: 2019-08-01T13:25:00.000Z, end: 2019-08-01T13:30:00.000Z
```

## timestamp

Creates a `timestamp` from calendar components.

**Syntax**
```
timestamp(year, month, day, hour, minute, second [, millis] [, micros] [, nanos] [, timezone])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| year | long | yes | | |
| month | long | yes | | |
| day | long | yes | | |
| hour | long | yes | | |
| minute | long | yes | | |
| second | long | yes | | |
| millis | long | no | | |
| micros | long | no | | |
| nanos | long | no | | |
| timezone | string | no | not documented | Timezone in which the components are interpreted. |

**Returns:** `timestamp`.

```dql
data record()
| fieldsAdd timestamp(year:2019, month:8, day:1, hour:13, minute:30, second:0, timezone:"UTC")
// -> 2019-08-01T13:30:00.000Z
```

## timestampFromUnixMillis

Creates a `timestamp` from milliseconds since the Unix epoch.

**Syntax**
```
timestampFromUnixMillis(millis)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| millis | long | yes | | Milliseconds since the Unix epoch. |

**Returns:** `timestamp`.

```dql
data record(millis = 1564666200000)
| fieldsAdd timestampFromUnixMillis(millis)   // -> 2019-08-01T13:30:00.000Z
```

## timestampFromUnixNanos

Creates a `timestamp` from nanoseconds since the Unix epoch.

**Syntax**
```
timestampFromUnixNanos(nanos)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| nanos | long | yes | | Nanoseconds since the Unix epoch. |

**Returns:** `timestamp`.

```dql
data record(nanos = 1564666200000000000)
| fieldsAdd timestampFromUnixNanos(nanos)   // -> 2019-08-01T13:30:00.000Z
```

## timestampFromUnixSeconds

Creates a `timestamp` from seconds since the Unix epoch.

**Syntax**
```
timestampFromUnixSeconds(seconds)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| seconds | long | yes | | Seconds since the Unix epoch. |

**Returns:** `timestamp`.

```dql
data record(seconds = 1564666200)
| fieldsAdd timestampFromUnixSeconds(seconds)   // -> 2019-08-01T13:30:00.000Z
```

## unixMillisFromTimestamp

Converts a timestamp to milliseconds since the Unix epoch.

**Syntax**
```
unixMillisFromTimestamp(timestamp)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Timestamp to convert. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd unixMillisFromTimestamp(timestamp)   // -> 1564666200000
```

## unixNanosFromTimestamp

Converts a timestamp to nanoseconds since the Unix epoch.

**Syntax**
```
unixNanosFromTimestamp(timestamp)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Timestamp to convert. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd unixNanosFromTimestamp(timestamp)   // -> 1564666200000000000
```

## unixSecondsFromTimestamp

Converts a timestamp to seconds since the Unix epoch.

**Syntax**
```
unixSecondsFromTimestamp(timestamp)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| timestamp | timestamp | yes | | Timestamp to convert. |

**Returns:** `long`.

```dql
data record(timestamp = toTimestamp("2019-08-01T09:30:00.000-0400"))
| fieldsAdd unixSecondsFromTimestamp(timestamp)   // -> 1564666200
```

## Common mistakes

- `formatTimestamp(ts, format:"yyyy-MM-dd HH:mm")` used for comparisons or arithmetic -> it returns a `string`; compare timestamps directly or use `get*` functions (`long`).
- `formatTimestamp(ts, format:"yyyy-mm-dd")` expecting a month -> `mm` is minutes; use `MM` for month.
- Literal text inside a pattern without quotes (e.g. `format:"yyyy-MM-ddTHH:mm"`) -> all letters are reserved pattern letters and an unrecognized one is an error; quote it: `format:"yyyy-MM-dd'T'HH:mm"`.
- Passing a field for `format`, `interval`, `timezone`, or `locale` in `formatTimestamp` -> these must be constants / string literals.
- Relying on the implicit timezone in `formatTimestamp` or `get*` -> pass `timezone:"..."` (IANA name) so results do not depend on the session.
- `getDayOfWeek` expecting Sunday = 0 or 1 -> it returns Monday = 1 ... Sunday = 7.
- `timestampFromUnixSeconds(epochMillisField)` -> match the unit: use `timestampFromUnixMillis` for millisecond epochs, `timestampFromUnixNanos` for nanoseconds.
- Expecting `now()` to advance between records -> it is fixed at query start.
- `duration("60", "s")` with a string value -> `value` must be `long` or `double`; for a constant just write a literal such as `60s` or `5m`.
