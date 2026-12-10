# String functions

Use this file when building, testing, searching, splitting, parsing, encoding, or measuring strings in DQL, and when choosing between the string-matching options (`==`, `~`, `contains`, `matchesPhrase`, `matchesValue`, `like`, `matchesPattern`).

## Contents

- [Choosing a matching function](#choosing-a-matching-function)
- [Choosing a parsing or extraction approach](#choosing-a-parsing-or-extraction-approach)
- [Case sensitivity and null handling](#case-sensitivity-and-null-handling)
- [concat](#concat) | [contains](#contains) | [decodeUrl](#decodeurl) | [encodeUrl](#encodeurl) | [endsWith](#endswith) | [escape](#escape)
- [getCharacter](#getcharacter) | [indexOf](#indexof) | [jsonField](#jsonfield) | [jsonPath](#jsonpath) | [lastIndexOf](#lastindexof)
- [levenshteinDistance](#levenshteindistance) | [like](#like) | [lower](#lower) | [matchesPattern](#matchespattern) | [matchesPhrase](#matchesphrase) | [matchesValue](#matchesvalue)
- [parse](#parse) | [parseAll](#parseall) | [punctuation](#punctuation) | [replacePattern](#replacepattern) | [replaceString](#replacestring)
- [splitByPattern](#splitbypattern) | [splitString](#splitstring) | [startsWith](#startswith) | [stringLength](#stringlength) | [substring](#substring)
- [trim](#trim) | [unescape](#unescape) | [unescapeHtml](#unescapehtml) | [upper](#upper)
- [Common mistakes](#common-mistakes)

## Choosing a matching function

| Need | Use | Match unit | Wildcards | Case default | Notes |
|---|---|---|---|---|---|
| Exact equality | `field == "value"` | whole value | none | exact comparison | Tri-state: `null` on either side gives `null`. See [equality operators](../operators.md#equality-operators). |
| Word/token search in one field | `field ~ "term"` | token (string split at separators) | `*` inside a token, max 64, no `**` | case-insensitive | Right side must be a string literal. Non-string types (long, IP, UID, Smartscape ID) match only on their full string form; patterns never match them. See [search operator](../operators.md#search-). |
| Token search across all fields | [`search`](../commands/filtering-commands.md#search) command | token | `*` | case-insensitive | Described as similar to `matchesPhrase`. |
| Token/phrase match as a function | `matchesPhrase` | token(s) | configurable `wildcard`, default `*` | `caseSensitive: false` | Works on strings and string arrays (any element). |
| Whole-value pattern match (anchored) | `matchesValue` | entire value | configurable `wildcard`, default `*` | `caseSensitive: false` (ASCII only) | Accepts several patterns; arrays are any-match; supports `smartscapeId`. |
| Arbitrary substring | `contains` | substring | none | `caseSensitive: true` | Literal substring, not token-aware. |
| Prefix / suffix | `startsWith` / `endsWith` | prefix / suffix | none | case-sensitive (see below) | Literal. |
| SQL-style pattern | `like` | whole value | `%` (any sequence), `_` (one char) | not documented | Without `%` behaves like `==`. No `caseSensitive` parameter. |
| Structural pattern | `matchesPattern` | whole value, DPL | DPL matchers | n/a | Uses Dynatrace Pattern Language (DPL), not regex. |

**Efficiency (documented best practices only):**
- Filter early with `filter` or `search` to reduce processed records.
- Prefer filtering directly on the field over transforming it first: use `filter k8s.namespace.name ~ "astro*"` instead of `filter matchesValue(lower(k8s.namespace.name), "astro*")`.
- For text searches, prefer matching words or phrases, e.g. `filter content ~ "refused"`.
- Prefer inclusive filters; avoid negations such as `filter not k8s.namespace.name ~ "astro*"`.
- The docs do not publish comparative performance figures for `contains`, `like`, `matchesValue`, or `matchesPattern`.

See also [dql-best-practices.md](../dql-best-practices.md).

## Choosing a parsing or extraction approach

| Need | Use |
|---|---|
| Add one or more parsed fields directly to each record (with failure handling) | [`parse`](../commands/extraction-and-parsing-commands.md#parse) command: `parse expression, pattern [, preserveFieldsOnFailure] [, parsingPrerequisite]` |
| Parse inside an expression (e.g. in `fieldsAdd`, `filter`, nested in other functions), first match only | `parse()` function: returns a primitive (one named matcher) or a record (several) |
| All matches of a pattern | `parseAll()` function: always returns an array (possibly empty) |
| Promote all root-level keys of a JSON string to fields | [`jsonExtract`](../commands/extraction-and-parsing-commands.md#jsonextract) command |
| One JSON value by key name | `jsonField(expression, fieldName)` |
| One JSON value by path (nested keys, array indexes) | `jsonPath(expression, "$.a.b[0]")` |
| Replace or split by a structural pattern | `replacePattern` / `splitByPattern` (DPL) |
| Replace or split by a literal string | `replaceString` / `splitString` |

`parse`, `parseAll`, `matchesPattern`, `replacePattern`, and `splitByPattern` all take Dynatrace Pattern Language (DPL) patterns. They are not regular expressions.

## Case sensitivity and null handling

- The docs state that string matching functions are case-sensitive by default and that `caseSensitive` changes this. Exceptions documented per function: `matchesPhrase` and `matchesValue` default to `caseSensitive: false`.
- `indexOf`, `lastIndexOf`, and `replaceString` are case-sensitive and have no `caseSensitive` parameter.
- Null-input behavior is not documented for most string functions. Documented null results: `getCharacter` with an out-of-range position, `jsonField`/`jsonPath` when the input does not start with JSON and `seek` is `false`. Use [`isNull`](boolean-functions.md#isnull) / [`coalesce`](conditional-functions.md#coalesce) when nulls matter.

## concat
Concatenates expressions into one string, optionally separated by a delimiter.

**Syntax**
```
concat(expression, … [, delimiter: ])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | double, long, string | yes | | Values to concatenate (repeatable). |
| delimiter | string | no | `""` | Constant string inserted between values. |

**Returns:** `string`.

```dql
data record(a = "DQL", b = "is", c = "awesome!")
| fieldsAdd concat(a, b, c, delimiter: " ")   // -> "DQL is awesome!"
```

## contains
Tests whether a string contains a substring.

**Syntax**
```
contains(expression, substring [, caseSensitive])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Field or expression to check. |
| substring | string | yes | | Substring to look for. |
| caseSensitive | boolean | no | `true` | Case-sensitive search. |

**Returns:** `boolean`.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd contains(content, "DQL"),                       // -> true
            contains(content, "dql", caseSensitive: false)  // -> true
```

## decodeUrl
Returns the URL-decoded form of a string. An already-decoded string is returned unchanged.

**Syntax**
```
decodeUrl(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to decode. |

**Returns:** `string`.

```dql
data record(content = "dynatrace.com%2Fplatform%2Fgrail")
| fieldsAdd decodeUrl(content)   // -> "dynatrace.com/platform/grail"
```

## encodeUrl
URL-encodes a string: characters that are not letters or digits become `%` plus hex code.

**Syntax**
```
encodeUrl(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to encode. |

**Returns:** `string`.

```dql
data record(content = "dynatrace.com/platform/grail")
| fieldsAdd encodeUrl(content)   // -> "dynatrace.com%2Fplatform%2Fgrail"
```

## endsWith
Tests whether a string ends with a suffix.

**Syntax**
```
endsWith(expression, suffix [, caseSensitive])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to check. |
| suffix | string | yes | | Expected ending. |
| caseSensitive | boolean | no | not stated in entry (page default: case-sensitive) | Case-sensitive check. |

**Returns:** `boolean`.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd endsWith(content, "AWESOME!", caseSensitive: false)   // -> true
```

## escape
Returns an escaped version of a string.

**Syntax**
```
escape(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string expression | yes | | String to escape. |

**Returns:** `string`.

**Escaping rules:**

| Input | Output |
|---|---|
| `"` / `'` | `\"` / `\'` (backticks are not escaped) |
| `\` | `\\` |
| backspace, form feed, new line, carriage return, horizontal tab | `\b`, `\f`, `\n`, `\r`, `\t` |
| other printable ASCII (0x20-0x7e) | unchanged |
| remaining ASCII control chars (0x00-0x07, 0x0b vertical tab, 0x0e-0x1f, 0x7f) | `\xhh` (e.g. vertical tab -> `\x0b`) |
| extended ASCII (0x80-0xff) and any non-ASCII Unicode | `\uhhhh` (e.g. `ö` -> `ö`) |

```dql
data record(content = """"foo@bar.com""")
| fieldsAdd escape(content)   // -> \"foo@bar.com
```

## getCharacter
Returns the character at a position (0-based). Negative positions count from the end.

**Syntax**
```
getCharacter(expression, position)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Source string. |
| position | long | yes | | Position; negative counts from the end (`-1` = last). |

**Returns:** `string`. `null` if the position is outside the string.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd getCharacter(content, 1),    // -> "Q"
            getCharacter(content, 17),   // -> null
            getCharacter(content, -1)    // -> "!"
```

## indexOf
Returns the index of the first occurrence of a substring, searching forward from `from`. Case-sensitive.

**Syntax**
```
indexOf(expression, substring [, from])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to search. |
| substring | string | yes | | Substring to find. |
| from | long | no | `0` | Start index for the forward search; negative counts from the end. |

**Returns:** `long`; `-1` if not found.

```dql
data record(content = "Dynatrace Query Language")
| fieldsAdd indexOf(content, "a"),             // -> 3
            indexOf(content, "a", from: 10),   // -> 17
            indexOf(content, "Query")          // -> 10
```

## jsonField
Parses a JSON string and extracts one value by key name.

**Syntax**
```
jsonField(expression, fieldName [, seek])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | JSON string to parse. |
| fieldName | string | yes | | String literal with the key to extract. |
| seek | boolean | no | `false` | Search for the first valid JSON object inside the string (for JSON embedded in text). |

**Returns:** `long`, `double`, `boolean`, `string`, `array`, or `record`. Returns `null` when the string does not start with JSON and `seek` is `false`.

**Notes:**
- The documented examples only show top-level keys; use `jsonPath` for nested values or array elements.

```dql
data record(content = """JSON: {"name": "John"} ...""")
| fieldsAdd jsonField(content, "name", seek: false)   // -> null
| fieldsAdd jsonField(content, "name", seek: true)    // -> "John"
```

## jsonPath
Parses a JSON string and extracts one value selected by a JSONPath expression.

**Syntax**
```
jsonPath(expression, jsonPath [, seek])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | JSON string to parse. |
| jsonPath | string | yes | | String literal with the JSONPath expression. |
| seek | boolean | no | `false` | Search for the first valid JSON object inside the string. |

**Returns:** `long`, `double`, `boolean`, `string`, `array`, or `record`. `null` when no JSON is found at the start and `seek` is `false`.

```dql
data record(content = """{"name":"John","children":["Mallory","Mary"],"address":{"city":"Boston","zip":"02210"}}""")
| fieldsAdd jsonPath(content, "$.children[0]")         // -> "Mallory"
| fieldsAdd jsonPath(content, "$.address.city")        // -> "Boston"
| fieldsAdd jsonPath(content, "$['address']['zip']")   // -> "02210"
```

## lastIndexOf
Returns the index of the last occurrence of a substring, searching backward from `from`. Case-sensitive.

**Syntax**
```
lastIndexOf(expression, substring [, from])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to search. |
| substring | string | yes | | Substring to find. |
| from | long | no | `-1` (end of string) | Start index for the backward search; negative counts from the end. |

**Returns:** `long`; `-1` if not found.

```dql
data record(content = "Dynatrace Query Language")
| fieldsAdd lastIndexOf(content, "a"),             // -> 21
            lastIndexOf(content, "a", from: 10)    // -> 6
```

## levenshteinDistance
Computes the Levenshtein (edit) distance between two strings. Comparison is case-sensitive (per the examples).

**Syntax**
```
levenshteinDistance(expression, expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| first expression | string | yes | | First string. |
| second | string | yes | | Second string. |

**Returns:** `long`.

```dql
data record(a = "Dynatrace Query Language", b = "dynatrace query language")
| fieldsAdd levenshteinDistance(a, b)   // -> 3
```

## like
Tests whether a string matches a SQL-style pattern: `%` matches zero or more characters, `_` matches exactly one. A pattern without `%` acts as an equality check (`==`).

**Syntax**
```
like(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to test. |
| pattern | string | yes | | Pattern with `%` / `_`. |

**Returns:** `boolean`.

**Notes:**
- The match covers the whole value; use `%` at both ends for a substring match.
- No `caseSensitive` parameter.

```dql
data record(content = "DQL is awesome!"), record(content = "Dynatrace Query Language")
| fieldsAdd like(content, "%DQL%"),   // -> true, false
            like(content, "D%L%"),    // -> true, true
            like(content, "D_L%")     // -> true, false
```

## lower
Converts a string to lowercase.

**Syntax**
```
lower(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to convert. |

**Returns:** `string`.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd lower(content)   // -> "dql is awesome!"
```

## matchesPattern
Tests whether a string matches a DPL (Dynatrace Pattern Language) pattern.

**Syntax**
```
matchesPattern(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Field or string expression to test. |
| pattern | string | yes | | DPL pattern. |

**Returns:** `boolean`.

**Notes:**
- The pattern must match the whole input (the examples show `TIME ' : ' LONG` failing on `12:53:00:123` and on an IP tail).

```dql
data record(content = "2023-11-01 12:52:12 : 766"),
     record(content = "2023-11-01 12:55:59 : 192.168.0.1")
| fieldsAdd matchesPattern(content, "TIME ' : ' LONG"),   // -> true, false
            matchesPattern(content, "TIME ' : ' IP")      // -> false, true
```

## matchesPhrase
Matches a phrase against a string (or array of strings) using token matching.

**Syntax**
```
matchesPhrase(expression, phrase [, caseSensitive] [, wildcard])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, array | yes | | String or array of strings to check. |
| phrase | string | yes | | Phrase to search for. |
| caseSensitive | boolean | no | `false` | Case-sensitive match. |
| wildcard | string | no | `*` | Single character used as the wildcard. |

**Returns:** `boolean`.

**Notes:**
- Matches whole tokens: `"Dyna"` does not match `Dynatrace Query Language`; use `"Dyna*"`.
- The wildcard matches zero or more characters within a token and can appear anywhere in the phrase. Max 64 wildcards per pattern; consecutive wildcards (`**`) are not supported.
- `"D*L"` matches the token `DQL` but not `Dynatrace Query Language` (the wildcard does not span tokens).
- To match a literal `*`, set another wildcard character, e.g. `wildcard: "%"`.
- For arrays, `true` if any element matches.

```dql
data record(content = "Dynatrace Query Language"), record(content = "D*L")
| fieldsAdd matchesPhrase(content, "query"),                        // -> true, false
            matchesPhrase(content, "query", caseSensitive: true),   // -> false, false
            matchesPhrase(content, "D*L", wildcard: "%")            // -> false, true
```

## matchesValue
Tests whether the whole value matches one or more wildcard patterns.

**Syntax**
```
matchesValue(expression, value, … [, caseSensitive] [, wildcard])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string, smartscapeId, array | yes | | Value (or array of strings) to check. |
| value | string, array | yes | | Pattern, array of patterns, or list of patterns (`{"a", "b"}`). |
| caseSensitive | boolean | no | `false` | Case-sensitive match. |
| wildcard | string | no | `*` | Single character used as the wildcard. |

**Returns:** `boolean`.

**Notes:**
- Anchored to the whole value: `matchesValue(content, "192.168.0.1")` is `false` for a longer log line; use `"*192.168.0.1"` or `"*failed to log*"`.
- Case-insensitive matching applies to ASCII characters only (`"österreich"` does not match `Österreich`).
- Arrays are any-match: `array("Java11", "java17")` matches `"java*"` but not `"java"`.
- Multi-pattern: returns `true` if any pattern matches. Only string patterns are used; other types are ignored.
- Wildcard limits: max 64 per pattern, no consecutive `**`; use the `wildcard` parameter to match a literal `*`.

```dql
data record(content = array("DQL", "is", "awesome", "!"))
| fieldsAdd matchesValue(content, array("Grail", "dql")),                  // -> true
            matchesValue(content, {"Grail", "dq*"}),                       // -> true
            matchesValue(content, {"Grail", "dq*"}, caseSensitive: true)   // -> false
```

## parse
Extracts a value from a string with a DPL pattern; returns a record when the pattern has several named matchers.

**Syntax**
```
parse(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Field or string expression to parse. |
| pattern | string | yes | | DPL pattern. |

**Returns:** a primitive value for one named matcher, or a `record` with one field per named matcher.

**Notes:**
- Default output field name in `fieldsAdd`: the matcher name (single matcher) or `parsed_record` (several matchers). Use an alias (`value = parse(...)`) to rename.
- Only the first match is returned; use `parseAll` for all matches.
- For adding many fields to records with failure handling, use the [`parse`](../commands/extraction-and-parsing-commands.md#parse) command.

```dql
data record(src = "45 46 47 48")
| fieldsAdd parse(src, "LONG:result"),                    // field result -> 45
            value = parse(src, "LONG:result"),            // -> 45
            parse(src, "LONG:field1 ' ' LONG:field2")     // parsed_record -> {field1: 45, field2: 46}
```

## parseAll
Extracts all matches of a DPL pattern from a string.

**Syntax**
```
parseAll(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Field or string expression to parse. |
| pattern | string | yes | | DPL pattern. |

**Returns:** `array`, always; empty if nothing matched. Elements are primitives (one named matcher) or records (several). Default field name with several matchers in the example: `parsed_records`.

```dql
data record(src = "45 46 47 48")
| fieldsAdd parseAll(src, "LONG:result"),                   // -> [45, 46, 47, 48]
            parseAll(src, "LONG:field1 ' ' LONG:field2")    // -> [{field1:45, field2:46}, {field1:47, field2:48}]
```

## punctuation
Extracts the punctuation characters from a string.

**Syntax**
```
punctuation(expression, [, count] [, withSpace])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Source string. |
| count | positive integer | no | `32` | Maximum number of characters returned. |
| withSpace | boolean | no | `false` | Include space characters. |

**Returns:** `string`; empty string if there is no punctuation.

**Notes:**
- In the documented output, included spaces are shown as `_` (e.g. `"DQL is awesome!"` with `count: 2, withSpace: true` -> `__`).

```dql
data record(content = "${placeholder}")
| fieldsAdd punctuation(content),             // -> "${}"
            punctuation(content, count: 2)    // -> "${"
```

## replacePattern
Replaces every substring matching a DPL pattern with a replacement string.

**Syntax**
```
replacePattern(expression, pattern, replacement)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to modify. |
| pattern | string | yes | | DPL pattern; must be a constant string expression. |
| replacement | string | yes | | Replacement for each match. |

**Returns:** `string`. Unchanged if nothing matches.

**Notes:**
- DPL, not regex. Matchers such as `LONG` can consume more than digits: in the docs, `"DQL 2019-08-01 09:30:00"` with `LONG` -> `"a"` becomes `"DQL aaa a:a:a"` (hyphens are part of the matches).

```dql
data record(content = "DQL 2019-08-01 09:30:00"), record(content = "Dynatrace Query L4nguage")
| fieldsAdd replacePattern(content, "TIME", "is awesome!"),   // -> "DQL is awesome!", unchanged
            replacePattern(content, "LONG", "a")              // -> "DQL aaa a:a:a", "Dynatrace Query Language"
```

## replaceString
Replaces each literal occurrence of a substring. Case-sensitive, no wildcards.

**Syntax**
```
replaceString(expression, substring, replacement)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to modify. |
| substring | string | yes | | Literal substring to replace. |
| replacement | string | yes | | Replacement string. |

**Returns:** `string`.

**Notes:**
- Only non-overlapping occurrences are replaced, scanning from the start: `"abcabca"` with `"abca"` -> one replacement.

```dql
data record(content = "abcabca")
| fieldsAdd replaceString(content, "abca", "xyz")   // -> "xyzbca"
```

## splitByPattern
Splits a string into an array at each match of a DPL pattern (the matched separators are dropped).

**Syntax**
```
splitByPattern(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to split. |
| pattern | string | yes | | DPL pattern for the separator. |

**Returns:** `array`. No match -> one-element array with the input; empty input -> `[]`.

```dql
data record(content = "one $1 two $4 three"), record(content = "")
| fieldsAdd splitByPattern(content, " ' $' LONG ' ' ")   // -> [one, two, three], []
```

## splitString
Splits a string at each literal occurrence of a separator.

**Syntax**
```
splitString(expression, pattern)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to split. |
| pattern | string | yes | | Literal separator, or `""` to split into one-byte strings. |

**Returns:** `array`.

**Notes:**
- Separator not found -> array containing only the input.
- Leading, trailing, and adjacent separators produce empty strings: `splitString("abc", "a")` -> `["", "bc"]`; `splitString("abbc", "b")` -> `["a", "", "c"]`.
- `""` splits into one-byte substrings; multi-byte (non-ASCII) characters are broken into invalid strings.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd splitString(content, " "),    // -> [DQL, is, awesome!]
            splitString(content, "XYZ")   // -> [DQL is awesome!]
```

## startsWith
Tests whether a string starts with a prefix.

**Syntax**
```
startsWith(expression, prefix [, caseSensitive])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to check. |
| prefix | string | yes | | Expected beginning. |
| caseSensitive | boolean | no | not stated in entry (page default: case-sensitive) | Case-sensitive check. |

**Returns:** `boolean`.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd startsWith(content, "dql", caseSensitive: false)   // -> true
```

## stringLength
Returns the length of a string in UTF-16 code units.

**Syntax**
```
stringLength(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to measure. |

**Returns:** `long`.

**Notes:**
- Can exceed the visible character count for combining diacritical marks or characters outside the BMP (emoji): `"🐕‍🦺"` -> `5`.
- No particular Unicode normalization form is guaranteed for Dynatrace-provided strings; normalize at ingest if consistent lengths matter.

## substring
Returns a code-unit range from `from` (inclusive) to `to` (exclusive).

**Syntax**
```
substring(expression [, from] [, to])
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | Source string. |
| from | long | no | not documented (start) | First index, inclusive; negative counts from the end. Clamped to bounds. |
| to | long | no | not documented (end) | End index, exclusive; negative counts from the end. Clamped to bounds. |

**Returns:** `string`. Empty string if `from >= to`.

**Notes:**
- Out-of-range positive indexes clamp to the string length; out-of-range negative indexes clamp to `0`.
- Never splits a UTF-16 surrogate pair; a `?` is emitted at the cut instead.

```dql
data record(content = "DQL is awesome!")
| fieldsAdd substring(content, from: 4),            // -> "is awesome!"
            substring(content, from: -2),           // -> "e!"
            substring(content, from: 4, to: 9),     // -> "is aw"
            substring(content, from: -42, to: 42)   // -> "DQL is awesome!"
```

## trim
Removes leading and trailing whitespace; any code point <= 32 (ASCII space) counts as whitespace.

**Syntax**
```
trim(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to trim. |

**Returns:** `string`.

## unescape
Returns the unescaped form of a string (inverse direction of `escape`).

**Syntax**
```
unescape(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string expression | yes | | String to unescape. |

**Returns:** `string`.

**Unescaping rules:**

| Input | Output |
|---|---|
| `\"`, `\'`, `` \` `` | `"`, `'`, `` ` `` |
| `\\` | `\` |
| `\a`, `\b`, `\f`, `\n`, `\r`, `\t`, `\v` | bell, backspace, form feed, new line, carriage return, horizontal tab, vertical tab |
| `\xhh` in 0x00-0x7f | that ASCII character (`\x40` -> `@`) |
| `\xhh` in 0x80-0xff | treated as `\u00hh` (`\xff` -> `ÿ`) |
| `\uhhhh` | that Unicode character (`.` -> `.`) |

```dql
data record(content = """"foo\x40bar.com""")
| fieldsAdd unescape(content)   // -> "foo@bar.com
```

## unescapeHtml
Converts HTML character entities back to characters (e.g. `&lt;` -> `<`, `&quot;` -> `"`).

**Syntax**
```
unescapeHtml(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to unescape. |

**Returns:** `string`.

```dql
data record(content = "DQL is &lt;bold&gt;awesome&lt;/bold&gt;!")
| fieldsAdd unescapeHtml(content)   // -> "DQL is <bold>awesome</bold>!"
```

## upper
Converts a string to uppercase.

**Syntax**
```
upper(expression)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | | String to convert. |

**Returns:** `string`.

## Common mistakes

- Regex in `replacePattern`, `splitByPattern`, `matchesPattern`, `parse`, `parseAll` (e.g. `"\\d+"`) -> use DPL (`"LONG"`, `"INT"`, `"IPADDR"`, quoted literals `' : '`).
- `matchesValue(content, "error")` to find a word in a log line -> it is anchored to the whole value; use `content ~ "error"`, `matchesPhrase(content, "error")`, or `matchesValue(content, "*error*")`.
- `matchesPhrase(content, "Dyna")` expecting a prefix match -> tokens must match whole; use `"Dyna*"`.
- `contains(content, "error")` expecting case-insensitive matching -> `contains` defaults to `caseSensitive: true`; add `caseSensitive: false` (or use `~`).
- `filter matchesValue(lower(field), "x*")` -> filter on the field directly: `filter field ~ "x*"`.
- `like(content, "error")` expecting a substring match -> without `%` it is equality; use `"%error%"`.
- `field ~ someField` or `field ~ concat(...)` -> the right side of `~` must be a string literal.
- `ip_field ~ "192.168.*"` -> patterns never match IP, long, UID, or Smartscape ID values; use [`ipIn`](network-functions.md#ipin) with CIDR or convert to string.
- `"**"` in wildcard patterns or more than 64 wildcards -> not supported.
- `jsonField(content, "name")` on text with a prefix before the JSON -> returns `null`; add `seek: true`.
- `jsonField(content, "address.city")` for nested values -> use `jsonPath(content, "$.address.city")`.
- `getCharacter(s, 1)` expecting the first character -> positions are 0-based; use `0`.
- `stringLength` as a character count for emoji/combined text -> it counts UTF-16 code units.
- `splitString(s, "")` on non-ASCII text -> splits bytes and produces invalid strings.
