# Record functions

Use this file when you need to build a `record` value or take one apart dynamically: read a field by a computed name, list a record's keys or values, or convert a record to and from an array of key-value pairs.

## Contents

- [Choosing between record functions](#choosing-between-record-functions)
- [record](#record)
- [recordField](#recordfield)
- [recordFields](#recordfields)
- [recordFromFields](#recordfromfields)
- [recordKeys](#recordkeys)
- [recordValues](#recordvalues)
- [Common mistakes](#common-mistakes)

## Choosing between record functions

| Goal | Use | Notes |
|---|---|---|
| Build a record / data rows | `record(...)` | Also the row constructor for the `data` command. |
| Read one field whose name is known only at runtime | `recordField(rec, name)` | For a fixed name, ordinary field access is enough (see [operators](../operators.md)). For a JSON **string**, use [`jsonField`](string-functions.md#jsonfield). |
| List field names | `recordKeys(rec)` | `array` of `string`. |
| List field values | `recordValues(rec)` | `array`; element types follow the fields. |
| Iterate over / transform key-value pairs | `recordFields(rec)` -> process -> `recordFromFields(pairs)` | Pairs are records `{key, value}`; non-recursive. |

**Null behavior:** not documented for these functions.

## record

Creates a record from named expressions.

**Syntax**
```
record(expression, …)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| expression | array, boolean, double, duration, ip, long, record, string, timeframe, timestamp | yes | | A (named) expression added as a field of the record (repeatable). |

**Returns:** `record`.

```dql
data record(executable = "java", technologies = array("Java", "Spring", "Jetty")),
     record(executable = "python", technologies = array("Python", "Flask"))
// -> two rows with fields executable and technologies
```

## recordField

Returns the value of one field of a record, selected by name. It is the record counterpart of `jsonField` (which reads from a JSON string).

**Syntax**
```
recordField(record, name)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| record | record | yes | | Record to read from. |
| name | string | yes | | Name of the field to return. |

**Returns:** the type of the named field.

```dql
data record(event = "failed to find product",
            metadata = record(host = "web-1", region = "us-east-1"))
| fieldsAdd recordField(metadata, "host")   // -> "web-1"
```

## recordFields

Converts a record into an array of key-value pair records.

**Syntax**
```
recordFields(record)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| record | record | yes | | Record to convert. |

**Returns:** `array`; each element is a `record` with fields `key` (`string`, the field name) and `value` (the field value).

**Notes:**
- Non-recursive: a field whose value is itself a record is returned as-is, not expanded.
- Use array field access on the result: `pairs[]["key"]` gives all keys, `pairs[]["value"]` all values.
- Inverse: [`recordFromFields`](#recordfromfields).

```dql
data record(metadata = record(host = "web-1", region = "us-east-1", env = "prod"))
| fieldsAdd pairs = recordFields(metadata)
| fieldsAdd keys = pairs[]["key"], values = pairs[]["value"]
| fieldsRemove pairs
// keys -> [host, region, env], values -> [web-1, us-east-1, prod]
```

## recordFromFields

Builds a record from an array of key-value pair records; the inverse of `recordFields`.

**Syntax**
```
recordFromFields(fields)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| fields | array | yes | | Array of records, each with a `key` (`string`) field and a `value` field, as produced by `recordFields`. |

**Returns:** `record`.

**Notes:** behavior for duplicate keys or elements missing `key`/`value` is not documented.

```dql
data record(metadata = record(host = "web-1", region = "us-east-1"))
| fieldsAdd pairs = recordFields(metadata)
| fieldsAdd reconstructed = recordFromFields(pairs)
| fieldsRemove pairs
// reconstructed -> {host: web-1, region: us-east-1}
```

## recordKeys

Returns a record's field names.

**Syntax**
```
recordKeys(record)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| record | record | yes | | Record whose field names to return. |

**Returns:** `array` of `string`.

```dql
data record(metadata = record(host = "web-1", region = "us-east-1", env = "prod"))
| fieldsAdd recordKeys(metadata)   // -> [host, region, env]
```

## recordValues

Returns a record's field values.

**Syntax**
```
recordValues(record)
```

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| record | record | yes | | Record whose field values to return. |

**Returns:** `array`; each element has the type of the corresponding field value.

```dql
data record(metadata = record(host = "web-1", region = "us-east-1", env = "prod"))
| fieldsAdd recordValues(metadata)   // -> [web-1, us-east-1, prod]
```

## Common mistakes

- `recordField(content, "name")` on a JSON string -> `recordField` needs a `record`; use `jsonField` for JSON text, or parse it into a record first.
- Expecting `recordFields` to expand nested records -> it is one level only; nested records stay as `value`.
- Building input for `recordFromFields` with other field names (e.g. `name`/`val`) -> each element must have the `key` and `value` fields produced by `recordFields`.
- Using `recordKeys`/`recordValues` and then pairing them up by position to rebuild a record -> use `recordFields` + `recordFromFields` instead.
