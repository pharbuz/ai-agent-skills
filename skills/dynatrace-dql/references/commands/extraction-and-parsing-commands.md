# DQL extraction and parsing commands

Use this file when you need to turn string content (log lines, JSON payloads) into typed fields: `jsonExtract` for JSON objects and `parse` for Dynatrace Pattern Language (DPL) patterns.

## Contents

- [Choosing between parse, jsonExtract and the parsing functions](#choosing-between-parse-jsonextract-and-the-parsing-functions)
- [jsonExtract](#jsonextract)
- [parse](#parse)
- [DPL matcher primer](#dpl-matcher-primer)
- [Common mistakes](#common-mistakes)

## Choosing between parse, jsonExtract and the parsing functions

| Need | Use | Result |
|---|---|---|
| Promote all root-level keys of a JSON object to top-level fields | [`jsonExtract`](#jsonextract) command | One field per root key; existing fields never overwritten |
| Read one JSON key | [`jsonField(expression, fieldName [, seek])`](../functions/string-functions.md#jsonfield) | Single value (`long`, `double`, `boolean`, `string`, `array` or `record`) |
| Read a nested JSON value by path | [`jsonPath(expression, jsonPath [, seek])`](../functions/string-functions.md#jsonpath) | Single value, e.g. `jsonPath(content, "$.address.city")` |
| Extract several fields from text with a pattern, directly as top-level fields | [`parse`](#parse) command | One field per named matcher; overwrites same-named fields |
| Extract a value (or record) from text inside an expression, with a chosen field name | [`parse(expression, pattern)`](../functions/string-functions.md#parse) function | Primitive for one named matcher, `record` (default name `parsed_record`) for several |
| Extract all occurrences of a pattern | [`parseAll(expression, pattern)`](../functions/string-functions.md#parseall) function | Always an `array` (possibly empty) |
| JSON with a text prefix (e.g. `JSON: {...}`) | `jsonField`/`jsonPath` with `seek: true` | `seek: false` (default) returns `null` for such input |

## jsonExtract

Parses a JSON string and writes the object's root-level keys as root-level record fields.

**Syntax**
```
jsonExtract input [, conflicts]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| input | string | yes | — | String expression holding a JSON object. |
| conflicts | field identifier | no | — (collisions discarded) | Field that receives keys colliding with existing fields. |

**Returns:** the input record plus one field per root-level JSON key. Type mapping:

| JSON type | DQL type |
|---|---|
| `number` | `long` / `double` |
| `boolean` | `boolean` |
| `string` | `string` |
| `null` | `null` |
| `array` | `array` (element types preserved) |
| `object` | `record` (nested types preserved) |

**Null/edge behavior:**
- Existing fields are never removed or overwritten. Colliding JSON keys are discarded, or, with `conflicts:`, collected into a record under that field name. With `conflicts:` set and no collision, the field contains an empty record.
- Duplicate keys in the JSON: only one value is kept; which one is not guaranteed.
- Behavior for invalid JSON or non-object input is not documented.

**Notes:**
- Grail constraint: all fields of the input stream must be known at query-planning time. With schemaless data such as `fetch logs`, put a `fields` command before `jsonExtract` to name the fields to keep.

```dql
data record(timestamp = now(),
            content = """{"loggerName":"Log4JGenerator", "threadId":33, "loglevel":"ERROR"}""",
            loglevel = "WARN",
            log.source = "/var/log/messages")
| jsonExtract content, conflicts: collisions
// -> loggerName: "Log4JGenerator", threadId: 33, loglevel stays "WARN", collisions: {loglevel: "ERROR"}
```

```dql
fetch logs
| filter startsWith(content, "{")
| fields timestamp, content
| jsonExtract content
```

## parse

Parses a string expression with a DPL pattern and adds one field per named (exported) matcher.

**Syntax**
```
parse expression, pattern [, preserveFieldsOnFailure] [, parsingPrerequisite]
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | string | yes | — | Field or string expression to parse. |
| pattern | DPL pattern string | yes | — | The parse pattern. Use `"""..."""` for multi-line patterns or patterns with quotes. |
| preserveFieldsOnFailure | boolean | no | not documented for DQL (`true` in OpenPipeline) | Keep existing values of pattern fields when parsing fails. |
| parsingPrerequisite | boolean | no | — | Condition; only records where it is `true` are parsed. |

**Returns:** the input record plus a field for every named matcher, typed by the matcher (e.g. `HTTPDATE` -> timestamp, `IPADDR` -> ip).

**Null/edge behavior:**
- Fields created by `parse` override existing fields of the same name. If the same field name appears twice in the statement, the query returns the warning ``The field `<fieldName>` overrides an existing field.``
- If parsing fails, the pattern's fields are `null`; with `preserveFieldsOnFailure: true`, already existing fields (here `username`) keep their value:

| content | sequence | username | ip |
|---|---|---|---|
| `1,alice,192.168.1.1` | `1` | `alice` | `192.168.1.1` |
| `2,,10.6.24.18` (had `username = "bob"`) | `null` | `bob` | `null` |

- Records excluded by `parsingPrerequisite` get `null` for the pattern fields.

```dql
data record(content="117.16.75.9--[14/Mar/2016:23:34:25 +0200] GET//setup.php HTTP/1.1 404 474")
| parse content, "IPV4:ip LD HTTPDATE:time ']' LD:text"
// -> ip: 117.16.75.9, time: 2016-03-14T21:34:25.000Z, text: " GET//setup.php HTTP/1.1 404 474"
```

```dql
data record(content = "1,alice,192.168.1.1"),
     record(content = "2,,10.6.24.18", username = "bob"),
     record(content = "3,mallory,192.168.1.3")
| parse content, "( INT:sequence LD:username IPADDR:ip)(fs=',')",
    preserveFieldsOnFailure: true
```

```dql
data record(content = "2016-03-14 23:37:07;www.example.com (192.168.0.1)"),
     record(content = "2016-03-14 23:37:06;www.example.com")
| parse content, "TIMESTAMP ';'LD ( '(' IPADDR:server ')' )",
    parsingPrerequisite: contains(content,"(")
// -> server: 192.168.0.1 / null
```

```dql
fetch logs
| filter dt.entity.process_group == "PROCESS_GROUP-628E1D4CAD1B41B9"
| fieldsKeep content
| parse content, """(IPADDR:'http.client_ip' | [! \n]+):host
    ' ' ('-' | NSPACE:ident)
    ' ' ('-' | (DATA{1,8096}:auth >>(' [' HTTPDATE)))
    ' ' '[' HTTPDATE:event_time ']'
    ' ' (('\"' [A-Z-_]+:'http.method' ' '  LD{0,8096}:uri ' ' LD{3,10}:'http.flavor' '\"')
            | DQS:invalid_request
      )
    ' ' LONG:'http.status_code'
    ' ' (LONG:'http.response.content_length' | '-')
    (' ' DQS:referer (' ' DQS:user_agent)?)?"""
| summarize count = count(), by: { http.status_code }
```

## DPL matcher primer

Only the constructs used in the examples on this page. For full grammar, matcher semantics, modifiers and presets use the separate **dynatrace-dpl** skill.

| Construct | Meaning (as used here) |
|---|---|
| `MATCHER:name` | Named matcher; its value is exported as field `name`. Dotted names are single-quoted in the examples: `LONG:'http.status_code'`. |
| `MATCHER` (no name) | Matches but exports nothing, e.g. `LD`, `TIMESTAMP`. |
| `'literal'` | Literal text, e.g. `']'`, `' '`. |
| `IPV4`, `IPADDR` | IP addresses. |
| `INT`, `LONG` | Integer numbers. |
| `TIMESTAMP`, `HTTPDATE` | Timestamps (`HTTPDATE` = Apache-style `14/Mar/2016:23:34:25 +0200`). |
| `LD`, `DATA`, `NSPACE`, `DQS` | Line data, arbitrary data, non-space run, double-quoted string. |
| `JSON` | A JSON value (used with `previewExternalParse`, see [external data commands](../commands/external-data-commands.md#previewexternalparse)). |
| `{min,max}` | Length quantifier, e.g. `LD{0,8096}`, `DATA{1,8096}`. |
| `( a \| b )`, `( ... )?` | Alternatives and optional groups. |
| `[A-Z-_]+`, `[! \n]+` | Character classes with repetition. |
| `>>( ... )` | Look-ahead: the following text must match without being consumed. |
| `( ... )(fs=',')` | Group with a configuration (here field separator `,`). |

## Common mistakes

- Expecting `jsonExtract` to replace an existing `loglevel` with the JSON value -> existing fields always win; use `conflicts:` to capture the JSON value, or `jsonField`.
- `fetch logs | jsonExtract content` failing at planning time -> add `| fields timestamp, content` (all input fields must be known) before `jsonExtract`.
- Expecting `parse` to keep an existing field with the same name -> `parse` overrides it; use different export names or `preserveFieldsOnFailure: true` for failure cases only.
- Running an expensive pattern on all records -> restrict with `parsingPrerequisite:` or `filter` first.
- Using the `parse` command when the value is needed inside an expression -> use the `parse()` function (returns a value/record) or `parseAll()` (array of all matches).
- Needing a nested JSON value with `jsonField` -> `jsonField` selects a key by name; use `jsonPath(content, "$.a.b")` for paths.
