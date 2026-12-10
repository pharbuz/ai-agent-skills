# DQL language reference

Use this file when you need the fundamentals of Dynatrace Query Language: how a query is structured, how parameters and field names are written, how timeframes work, what data objects exist in Grail, how to discover fields, and how permissions shape query results.

## Contents

- [What DQL is](#what-dql-is)
- [Query structure and pipeline semantics](#query-structure-and-pipeline-semantics)
- [Language building blocks](#language-building-blocks)
- [Command syntax](#command-syntax)
- [Parameters](#parameters)
- [Parameter groups](#parameter-groups)
- [Field naming rules](#field-naming-rules)
- [Reserved words as field names](#reserved-words-as-field-names)
- [Comments](#comments)
- [Timeframes](#timeframes)
- [Sequential processing walkthrough](#sequential-processing-walkthrough)
- [Grail data model](#grail-data-model)
- [Data objects you can query](#data-objects-you-can-query)
- [Discovering fields](#discovering-fields)
- [Semantic field conventions](#semantic-field-conventions)
- [How permissions affect results](#how-permissions-affect-results)
- [Common mistakes](#common-mistakes)

## What DQL is

DQL is a pipeline-based, read-only query language for data stored in Grail. A query is plain text: it loads data (typically with `fetch`) and passes the resulting table through a chain of commands that filter, transform, aggregate, join, or reshape it. Grail applies schema on read, so no up-front schema definition is required; fields can also be extracted at query time with [`parse`](commands/extraction-and-parsing-commands.md#parse) and Dynatrace Pattern Language.

Typical uses: exploratory analysis in Notebooks and Dashboards, extracting structured fields from raw text, and aggregating data over time.

## Query structure and pipeline semantics

- A query contains one or more commands separated by the pipe `|`.
- Every command returns tabular output: records (rows) and fields (columns). The pipe streams that table into the next command.
- Processing is sequential, so command order changes both the result and the performance (see [recommended order](dql-best-practices.md#recommended-order-of-commands)).
- A query begins with a starting command that needs no pipeline input (documented as such: `fetch`, `data`, `timeseries`; data source commands such as `describe`, `fieldsSnapshot`, and `smartscapeNodes` also open a query).

```dql
fetch logs
| filter loglevel == "ERROR"
| summarize numErr = count()
```

`fetch` loads log records, `filter` keeps only `ERROR` records, and `summarize` returns one record with one field (`numErr`) holding the count.

The same pattern works for any data object, for example `fetch events | summarize Total_amount = sum(amount)`.

## Language building blocks

| Building block | Role | Reference |
|---|---|---|
| Commands | Load, filter, aggregate, join, and reshape data | [commands.md](commands.md) |
| Functions | Compute values from fields (strings, numbers, timestamps, arrays, ...) inside command expressions | [functions.md](functions.md) |
| Operators | Compare, combine, and calculate values in expressions (`+ - * / %`, `== != < <= > >=`, `not and or xor`, `in`, `@`, `~`) | [operators.md](operators.md) |
| Data types | The kinds of values a field can hold | [data-types.md](data-types.md) |

DQL is strongly typed: functions and operators accept only their declared types. A value gets its type during parsing, through a casting function, or from literal notation (for example a constant passed to a function).

## Command syntax

General form:

```
command parameter,.. [, optionalparameter],... | command …
```

Minimal valid query:

```dql
fetch bizevents | summarize count()
```

Example of a command signature, `summarize`:

```
summarize [field=] aggregation [, ...] [, by:{ [field=] groupexpression [, ...]}]
```

- `aggregation` is mandatory: at least one aggregation function call must be present.
- `field=` is optional and renames the output field (otherwise a default name derived from the expression, such as `count()`, is used).
- `by:` is optional and lists group expressions; the output contains one record per distinct combination of group values. Group expressions can also be named.

```dql
...
| summarize count()
```

```dql
...
| summarize event_count = count()
```

```dql
...
| summarize event_count = count(), by:{country=client.loc_cc, customer}
```

## Parameters

- Parameters of commands and functions are separated by commas.
- Optional parameters must be passed by name, using `name:value` (for example `from:now()-1h`, `by:{host.name}`).
- A parameter value can be:
  - a value or an expression, for example `now()-1h`;
  - an execution block in square brackets holding a subquery, for example `[fetch logs]` (used by commands such as `join`, `lookup`, `append`, and by the `in` operator);
  - a parameter group (see below).

```dql
timeseries avg(dt.host.cpu.usage), filter:dt.entity.host in [fetch dt.entity.host
 | fieldsAdd tags
 | expand tags
 | filter tags == "ServiceNow" | fields id]
```

## Parameter groups

Parameters that belong together, mandatory or optional, should be wrapped in curly braces `{}`. This matters most for named groups such as `by:{...}`.

- Braces do not change the data type of what they contain.
- Operators cannot be applied to a group as a whole.

```dql
...
| summarize {min(value), max(value)}, by:{field1, field2}
```

The first group (unnamed) holds the aggregations; the second (`by:`) holds the grouping fields.

## Field naming rules

- A field name can be any sequence of Unicode characters.
- A name containing any character outside `a-zA-Z0-9_.` must be enclosed in backticks.
- A name starting with any character outside `a-zA-Z_` must be enclosed in backticks (so a leading digit requires backticks).
- Backslash `\` is the escape character; backticks and backslashes inside a field name must be escaped.

| Field name as written | Meaning |
|---|---|
| `dt.entity.host` | Plain identifier; dots are allowed without backticks |
| `location_US_EAST_1` | Plain identifier |
| `` `my host*` `` | Contains a space and `*`, so backticks are required |
| `` `LOCAL_MACHINE\\Software` `` | Escaped backslash; the actual name contains a single `\` |

## Reserved words as field names

These eight keywords should not be used as field names or dimensions: `true`, `false`, `null`, `mod`, `and`, `or`, `xor`, `not`. If your data contains such a field, reference it in backticks.

```dql
...
| fields x = true    // boolean literal true
```

```dql
...
| fields x = `true`  // the field named "true"
```

Details and more examples: [dql-best-practices.md](dql-best-practices.md#field-names-to-avoid-or-use-in-backticks).

## Comments

The official examples use `//` for comments: a full line starting with `//`, or `//` after an expression on the same line. Commented text is ignored at execution. Block comment syntax is not documented in the sources used for this file.

```dql
fetch logs, from:now()-10m
// fetched all logs from the last 10 minutes
| filter endsWith(log.source, "pgi.log")   // keep only pgi.log sources
```

## Timeframes

- If the query does not set a timeframe, the timeframe of the calling context applies (for example the timeframe selector in Notebooks or Dashboards, or the API request).
- If neither the application nor the API specifies one, the default query timeframe is **2 hours**.
- Parameters set in the query override the UI selection. On `fetch` they are `from:`, `to:`, and `timeframe:`.
- `from:`/`to:` accept any duration literal (relative to now, for example `-24h`) or timestamp expression (`now() - 2h`). `timeframe:` takes an absolute interval string `"start/end"`.
- The `@` operator aligns a time to a unit, for example `-1d@d` (yesterday, start of day). See [operators.md](operators.md).
- Duration literal units: `ns`, `ms`, `s`, `m`, `h`, `d`, `w`, `M`, `q`, `y`. Calendar units (`d`, `w`, `M`, `q`, `y`) can be used in calculations but not as field values. See [data-types.md](data-types.md).

```dql
fetch logs, from:now() - 2h
```

```dql
fetch logs, from:now() - 24h, to:now() - 2h
```

```dql
fetch logs, from: -24h, to: -2h
```

```dql
fetch logs, timeframe:"2021-10-20T00:00:00Z/2021-10-28T12:00:00Z"
```

```dql
fetch logs, from: now()-1M+2w
```

Full `fetch` syntax, including `bucket:`, `samplingRatio:`, and `scanLimitGBytes:`:

```
fetch dataObject [, bucket: bucket, …] [, from] [, to] [, timeframe] [, samplingRatio] [, scanLimitGBytes]
```

See [`fetch`](commands/data-source-commands.md#fetch) and [dql-best-practices.md](dql-best-practices.md).

## Sequential processing walkthrough

A complete query going from raw logs to an aggregated table:

```dql
fetch       logs, from:now()-10m
// fetched all logs from the last 10 minutes
| filter    endsWith(log.source, "pgi.log")
| parse     content, "LD IPADDR:ip ':' LONG:payload SPACE LD 'HTTP_STATUS' SPACE INT:http_status  LD (EOL| EOS)"
| summarize total_payload = sum(payload),
            failedRequests = countIf(http_status >= 400),
            successfulRequests = countIf(http_status < 400),
            by:{ip, host.name}
| fieldsAdd total_payload_MB = total_payload/1000000
| fields    ip, host.name, failedRequests, successfulRequests, total_payload_MB
| sort      failedRequests desc
```

| Step | What it does |
|---|---|
| `fetch ... from:now()-10m` | Loads logs; `from:` sets the start of the timeframe |
| `//` line | Comment, ignored |
| `filter endsWith(...)` | Keeps records whose `log.source` ends with `pgi.log` |
| `parse content, "..."` | Extracts typed fields `ip`, `payload`, `http_status` from raw text with a DPL pattern |
| `summarize ... by:{ip, host.name}` | Multiple aggregations per group: `sum` and two `countIf` |
| `fieldsAdd` | Adds a computed field (bytes to MB) |
| `fields` | Keeps only the listed fields |
| `sort ... desc` | Orders the final result (default order is ascending) |

Note: the official source comments this example as "the last hour" although `from:now()-10m` selects 10 minutes; the comment above is adjusted to match the code.

## Grail data model

- Grail stores records (logs, spans, events, business events, metrics, topology, and more). Data is ingested via OneAgent, OpenTelemetry (OTLP), extensions, or ingest APIs, and is processed and enriched by OpenPipeline before storage.
- A **data object** is the table or view you name in `fetch`. Metrics are queried with `timeseries`/`metrics` instead of `fetch`, and Smartscape nodes with `smartscapeNodes`.
- Records are stored in **buckets**. Each record carries `dt.system.bucket`; `fetch` can restrict the scan with `bucket:` (names or `*` patterns). For example, Dynatrace-generated security data lands in `default_securityevents_builtin`, ingested security data in `default_securityevents` unless OpenPipeline routes it elsewhere.
- Grail adds system fields when it stores a record. `describe` lists the on-read schema of a data object; for `bizevents` it returns `dt.system.table`, `dt.system.environment`, `dt.system.bucket`, `dt.system.segment_id`, `timestamp`, and `dt.system.sampling_ratio`.
- `dt.system.sampling_ratio` is a hidden field: it appears only if you select it explicitly (for example with `fields`).
- **Known fields** are those in the on-read schema (returned by `describe`). **Unknown/dynamic fields** are any other ingested fields; their name and type are resolved at runtime when the query uses them.
- Fields can also be created at query time (`parse`, `fieldsAdd`, `jsonExtract`) — schema on read.

## Data objects you can query

| Data object | Query with | Content |
|---|---|---|
| `logs` | `fetch logs` | Log records |
| `spans` | `fetch spans` | Distributed trace spans |
| `events` | `fetch events` | Generic events, including SDLC and synthetic events |
| `bizevents` | `fetch bizevents` | Business events |
| `security.events` | `fetch security.events` | Vulnerability, compliance, detection, and threat findings |
| `user.events`, `user.sessions` | `fetch user.events` | Real User Monitoring events and sessions |
| `dt.davis.events`, `dt.davis.events.snapshots`, `dt.davis.problems` | `fetch dt.davis.problems` | Dynatrace Intelligence (Davis) events and problems |
| `dt.system.events` | `fetch dt.system.events` | Executed queries, audit and billing events; needs `storage:system:read` |
| `dt.maintenance.windows` | `fetch dt.maintenance.windows` | Maintenance window start/end events |
| `dt.entity.<type>` | `fetch dt.entity.host` | Classic entity views; use Smartscape for new queries |
| metrics | `timeseries`, `metrics` | Metric series |
| Smartscape nodes / edges | `smartscapeNodes "*"`, `smartscapeEdges` | Topology on Grail |
| `dt.semantic_dictionary.fields`, `dt.semantic_dictionary.models` | `fetch dt.semantic_dictionary.fields` | Field and data model definitions for your environment version |
| `dt.system.data_objects` | `fetch dt.system.data_objects` | List of all data objects (tables and views) |

List every data object available in your environment:

```dql
fetch dt.system.data_objects
| fields name, display_name, type
```

## Discovering fields

| Goal | Command |
|---|---|
| Guaranteed (on-read schema) fields and their types for a data object | `describe dataObject` |
| All fields actually present in recent records, including custom fields, with the percentage of records containing each | `fieldsSnapshot dataObject` (`logs`, `spans`, `metrics`, `smartscape.nodes` only) |
| Standard field definitions, types, stability, descriptions | `fetch dt.semantic_dictionary.fields` |
| Data models per data object | `fetch dt.semantic_dictionary.models` |
| Cardinality / top values of specific fields in a result | [`fieldsSummary`](commands/aggregation-commands.md#fieldssummary) |

```dql
describe logs
```

```dql
fieldsSnapshot logs, by:{dt.system.bucket, data_type}
```

```
fieldsSnapshot dataObject [, bucket: {bucket, ...}] [, by: {field, ...}]
```

- `fieldsSnapshot` reads periodically collected metadata, does not scan raw data, and produces no query consumption. Newly ingested fields can take some time to appear.
- `by:` supports `dt.system.bucket` and `data_type`; for `smartscape.nodes` also `node.type`; for `metrics` also `metric.key`. Output fields: `field`, `relative_count` (0.0–100.0), plus any `by:` dimensions.

```dql
fetch dt.semantic_dictionary.fields
| filter startsWith(name, "k8s.")
| filter isNull(model_id)
| fields name, type, stability, description
```

See [`describe`](commands/data-source-commands.md#describe) and [`fieldsSnapshot`](commands/data-source-commands.md#fieldssnapshot).

## Semantic field conventions

The Semantic Dictionary defines standard field names that keep the same meaning across logs, spans, events, metrics, and entities, so one filter works across data objects.

- **Resource fields** describe the source (host, process, container, cloud resource), for example `host.name`, `k8s.pod.name`, `k8s.namespace.name`. **Signal fields** describe a single record (span ID, HTTP URL, log status).
- **Entity IDs:** `dt.smartscape.<type>` fields hold Smartscape node IDs (for example `dt.smartscape.host`, `dt.smartscape.k8s_cluster`). `dt.entity.<type>` fields hold classic entity IDs and are deprecated; prefer `dt.smartscape.*` in new queries (`dt.smartscape.host` replaces `dt.entity.host`).
- **Naming rules:** lowercase letters, digits, `_`, and `.`, starting with a letter; `.` separates namespaces, `_` joins words in one part; booleans start with `is_` or `has_`; no units in names; array fields usually plural. Enumeration values use `snake_case` unless they mirror an external standard (for example HTTP methods `GET`).
- **Reserved namespaces:** `dt.*` (Dynatrace-owned), `dt.system.*` (added by Grail at storage, cannot be ingested), `dt.entity.*`, `dt.smartscape.*`, `dt.config.*`, `dt.davis.*`, `dt.rum.*`, `dt.sfm.*`, `orig.*` (original values kept on name clashes).
- **Metric keys** owned by Dynatrace start with `dt.` and run domain → resource → measurement, for example `dt.host.cpu.idle`.
- **Metric dimension clashes:** ingested dimensions named `metric.key`, `value`, `timeframe`, `timestamp`, or starting with `dt.system.` are stored with an `orig.` prefix (case-insensitive match).
- **Model-scoped fields:** a field defined by a data model can mean something different in another model (for example `status` in logs vs. system events). Check the model of the data object you query.
- **Stability levels:** Stable, Experimental, Deprecated (column `stability` in `dt.semantic_dictionary.fields`).
- Commonly used fields in the official examples: `timestamp` (record time), `loglevel` and `content` and `log.source` (logs), `event.type` (events, bizevents, security events), `host.name`, `k8s.*`.

## How permissions affect results

- Access is controlled at bucket, table, record, and field level. Without permissions, no Grail data can be queried.
- To read a table you need both a bucket permission (`storage:buckets:read`) and the table permission (for example `storage:logs:read`, `storage:spans:read`, `storage:metrics:read` for `timeseries`, `storage:smartscape:read` for `smartscapeNodes`/`smartscapeEdges`, `storage:system:read` for `dt.system.events`).
- **Record-level permissions** add `WHERE` conditions (for example on `dt.security_context`, `k8s.namespace.name`, `host.name`, `log.source`, `event.type`). Records outside the user's scope are simply not returned, so two users can get different counts from the same query.
- **Field permissions (fieldsets):** sensitive fields are dropped from results for users without the matching `storage:fieldsets:read` permission. Predefined fieldsets: `builtin-sensitive-spans`, `builtin-request-attributes-spans` (spans), `builtin-sensitive-user-events-and-sessions` (`user.events`, `user.sessions`). They do not apply to `logs` or `events`. Only authorized users can filter or group by such fields.
- Bucket permissions can restrict log queries to included query data (`storage:query-consumption="INCLUDED"`) or allow on-demand data (`"ON_DEMAND"`).
- Debugging hint: an unexpectedly empty result or a missing field can be caused by permissions rather than by the query.

## Common mistakes

- `fetch logs | filter loglevel = "ERROR"` → use `==` for comparison; `=` is only for assignment/naming (`fieldsAdd x = ...`, `summarize c = count()`).
- `fetch logs, 2h` → optional parameters must be named: `fetch logs, from:-2h`.
- `summarize count(), by: host.name, k8s.pod.name` → group several fields with braces: `by:{host.name, k8s.pod.name}`.
- `fields my host` or `fields 1st_field` → backtick names with special characters or a leading non-letter: `` `my host` ``, `` `1st_field` ``.
- `sort not desc` (meaning the field named `not`) → `` sort `not` desc ``.
- Assuming no timeframe means "all data" → without `from:`/`to:`/`timeframe:` the UI/API timeframe applies, defaulting to 2 hours.
- Expecting `dt.system.sampling_ratio` in default output → it is hidden; select it explicitly.
- Using `fieldsSnapshot` on `events` or `bizevents` → only `logs`, `spans`, `metrics`, `smartscape.nodes` are supported; use `describe` for other data objects.
- Using `dt.entity.*` fields in new queries → prefer `dt.smartscape.*`.
- Treating an empty or partial result as "no data" → check record- and field-level permissions.
