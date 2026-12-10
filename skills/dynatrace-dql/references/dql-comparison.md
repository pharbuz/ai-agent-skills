# DQL compared to SQL, SPL, and KQL

Use this file when translating a query from SQL, Splunk SPL, or Microsoft Kusto (KQL) into DQL, or when explaining DQL to someone who knows one of those languages. Tables map common operations side by side; the gotchas list differences that most often break migrated queries.

## Contents

- [Concept mapping](#concept-mapping)
- [Loading data](#loading-data)
- [Filtering](#filtering)
- [Field selection](#field-selection)
- [Calculations and sorting](#calculations-and-sorting)
- [Grouping and distinct values](#grouping-and-distinct-values)
- [Aggregation](#aggregation)
- [Migration gotchas](#migration-gotchas)
- [Common mistakes](#common-mistakes)

## Concept mapping

DQL is a pipeline like SPL and KQL: each `|` stage receives the table produced by the previous stage. Unlike SQL, clause order is the execution order you write.

| Operation | DQL | SQL | SPL | KQL |
|---|---|---|---|---|
| Choose data source | `fetch events` | `FROM events` | `sourcetype=...` / `index=...` | `events` |
| Restrict time | `fetch logs, from:-2h` (or UI/API timeframe) | `WHERE ts > ...` | time picker / `earliest=-2h` | `where timestamp > ago(2h)` |
| Filter rows | `filter`, `filterOut`, `search` | `WHERE` | `where`, `search` | `where`, `search` |
| Keep columns | `fields`, `fieldsKeep` | `SELECT a, b` | `fields a, b` | `project a, b` |
| Drop columns | `fieldsRemove` | — | `fields - a` | `project-away` |
| Rename | `fieldsRename new = old` | `AS` | `rename` | `project-rename` |
| Computed column | `fieldsAdd x = expr` (keeps other fields) / `fields x = expr` (keeps only listed) | `SELECT expr AS x` | `eval` | `extend` / `project` |
| Sort | `sort f desc` (default `asc`) | `ORDER BY` | `sort -f` | `sort by f desc` |
| Limit | `limit n` | `LIMIT n` | `head n` | `take n` |
| Group + aggregate | `summarize c = count(), by:{a, b}` | `GROUP BY` | `stats count by a, b` | `summarize count() by a, b` |
| Filter on aggregates | `filter` after `summarize` | `HAVING` | `where` after `stats` | `where` after `summarize` |
| Distinct | `dedup a` or `summarize count(), by:{a}` | `DISTINCT` | `dedup` | `distinct` |
| Time buckets / chart | `makeTimeseries count(), interval:5m` | `GROUP BY` time bucket | `timechart` | `make-series` / `bin()` |
| Metrics | `timeseries avg(metric.key)` | — | `mstats` | — |
| Extract from text | `parse field, "DPL pattern"` | — | `rex` | `parse` |
| Expand arrays | `expand` | `UNNEST` | `mvexpand` | `mv-expand` |
| Join | `join [subquery], on:{...}`, `lookup`, `joinNested` | `JOIN` | `join` / `lookup` | `join` / `lookup` |
| Union | `append [subquery]` | `UNION ALL` | `append` | `union` |
| Membership in subquery | `x in [subquery]` | `x IN (SELECT ...)` | subsearch | `x in (subquery)` |
| Membership in list | `in(x, {"a", "b"})` | `x IN ('a','b')` | `x IN (...)` | `x in ("a","b")` |
| Conditional value | `if(cond, then [, else])`, `coalesce(...)` | `CASE`, `COALESCE` | `if`, `case`, `coalesce` | `iff`, `case`, `coalesce` |
| Inline test data | `data record(a = 1), record(a = 2)` | `VALUES` | `makeresults` | `datatable` |

The SQL/SPL/KQL columns show the usual equivalent construct for orientation; check the respective language documentation for exact syntax.

## Loading data

| DQL | SQL | SPL | KQL |
|---|---|---|---|
| `fetch events` | `SELECT * FROM events` | `sourcetype = event*` | `events` |

DQL returns all fields by default; there is no `SELECT *`. Metrics use `timeseries` instead of `fetch`.

## Filtering

Single condition:

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment"
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT * FROM events WHERE "event.type" = 'travel.funnel.booking-payment'` |
| SPL | `sourcetype = event* \| where event.type = "travel.funnel.booking-payment"` |
| KQL | `events \| where ['event.type'] == "travel.funnel.booking-payment"` |

Multiple conditions:

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment" and loyaltyStatus == "Platinum" and childrenTravelers > 0
```

| Language | Equivalent |
|---|---|
| SQL | `... WHERE "event.type" = '...' AND loyaltyStatus = 'Platinum' AND childrenTravelers > 0` |
| SPL | `\| where event.type = "..." AND loyaltyStatus = "Platinum" AND childrenTravelers > 0` |
| KQL | `\| where ['event.type'] == "..." and loyaltyStatus == "Platinum" and childrenTravelers > 0` |

Pattern and text matching:

| Intent | DQL | SQL | SPL | KQL |
|---|---|---|---|---|
| Substring | `contains(f, "x")` (case-sensitive by default; `caseSensitive:false` to change) | `f LIKE '%x%'` | `like(f, "%x%")` | `f contains_cs "x"` |
| Prefix / suffix | `startsWith(f, "x")`, `endsWith(f, "x")` | `LIKE 'x%'` / `'%x'` | `like(...)` | `startswith_cs` / `endswith_cs` |
| Token search, case-insensitive, `*` wildcards | `f ~ "x*"` | — | `search` | `has` |
| Phrase (token-based, case-insensitive by default) | `matchesPhrase(f, "a b")` | — | `"a b"` | — |
| Any field | `search "x"` | — | `search x` | `search "x"` |
| Exclude | `filterOut cond` or `filter not cond` | `WHERE NOT` | `where NOT` | `where not(...)` |

## Field selection

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment"
| fields product
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT product FROM events WHERE "event.type" = '...'` |
| SPL | `\| where event.type = "..." \| fields product` |
| KQL | `\| where ['event.type'] == "..." \| project product` |

Field selection can happen at any stage of a DQL pipeline; doing it early is a [best practice](dql-best-practices.md#recommended-order-of-commands).

## Calculations and sorting

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment"
| fieldsAdd journeyWeeks = journeyDuration/7
| sort journeyWeeks desc
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT journeyDuration/7 AS journeyWeeks FROM events WHERE "event.type" = '...' ORDER BY journeyWeeks DESC` |
| SPL | `\| where event.type = "..." \| eval journeyWeeks = journeyDuration/7 \| sort -journeyWeeks` |
| KQL | `\| where ['event.type'] == "..." \| extend journeyWeeks = journeyDuration/7 \| sort by journeyWeeks desc` |

`fieldsAdd` appends (or replaces) a field and keeps all others, like KQL `extend`; `fields x = expr` keeps only the listed fields, like KQL `project` or SQL `SELECT expr AS x`.

## Grouping and distinct values

```dql
fetch events
| summarize count(), by:event.type
| fields event.type
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT DISTINCT "event.type" FROM events` |
| SPL | `\| stats count by event.type` |
| KQL | `events \| summarize by ['event.type']` |

DQL alternative: `dedup event.type` keeps one full record per distinct value (which record is kept is random unless you pass `sort:`); the record count equals that of the `summarize` form.

## Aggregation

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment"
| summarize sum = sum(amount), by:travelAgency
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT travelAgency, SUM(amount) AS sum FROM events WHERE "event.type" = '...' GROUP BY travelAgency` |
| SPL | `\| where event.type = "..." \| stats sum(amount) as sum by travelAgency` |
| KQL | `\| where ['event.type'] == "..." \| summarize sum = sum(amount) by travelAgency` |

Aggregate, then compute on the aggregated result:

```dql
fetch events
| filter event.type == "travel.funnel.booking-payment"
| summarize sum = sum(amount), by:{travelAgency, travelers}
| fieldsAdd has_more_than_2 = travelers > 2
```

| Language | Equivalent |
|---|---|
| SQL | `SELECT travelAgency, travelers, SUM(amount) AS sum, travelers > 2 AS has_more_than_2 FROM events WHERE "event.type" = '...' GROUP BY travelAgency, travelers` |
| SPL | `\| stats sum(amount) as sum by travelAgency, travelers \| eval has_more_than_2 = travelers > 2` |
| KQL | `\| summarize sum = sum(amount) by travelAgency, travelers \| extend has_more_than_2 = travelers > 2` |

Aggregation over time (no direct single-statement SQL equivalent):

```dql
fetch logs
| filter loglevel == "SEVERE" or loglevel == "ERROR"
| makeTimeseries count = count(), by:loglevel, interval:5m
```

## Migration gotchas

- **Equality is `==`.** `=` only names or assigns (`fieldsAdd x = ...`, `summarize c = count()`, `fieldsRename new = old`). SQL/SPL-style `field = "value"` in a filter is not a comparison.
- **String literals use double quotes** (`"text"`, escape `"` with `\`), or triple quotes `"""text"""` with no escaping. A string may contain single quotes; the documented literal notation does not use single quotes as delimiters (they appear inside DPL patterns, which are themselves double-quoted strings).
- **Field names with dots need no quoting** (`event.type`). Backticks, not SQL quotes or KQL `['...']`, are used for names with special characters, leading digits, or reserved words. See [field naming rules](dql-reference.md#field-naming-rules).
- **Grouping syntax:** `by:` is a named parameter; multiple fields go in braces: `by:{a, b}`. Aggregations come before `by:`.
- **Optional parameters must be named:** `sort` direction is a keyword (`desc`), but most options are `name:value` (`from:-1h`, `interval:5m`, `caseSensitive:false`).
- **Pipeline order is execution order.** No `HAVING`: filter after `summarize`. No implicit optimizer reordering is documented; place filters early and `sort` last ([best practices](dql-best-practices.md)).
- **Time is part of `fetch`, not of `WHERE`.** Without `from:`/`to:`/`timeframe:`, the UI or API timeframe applies, defaulting to 2 hours. Relative times are duration literals (`-2h`, `now()-1d`), alignment uses `@` (`-1d@d`).
- **Default result size:** if no `limit` is given, 1000 records are returned (a `limit` is appended implicitly).
- **`limit` before aggregation truncates input** and gives wrong aggregates.
- **Null logic is tri-state:** `==`/`!=` with a `null` side yield `null`, and `filter` drops those records. `filter f != "x"` silently excludes records where `f` is missing; use `isTrueOrNull(f != "x")` or `isNull(f)` to include them. This resembles SQL `NULL` semantics.
- **Case sensitivity differs by tool:** `~`, `search`, and `matchesPhrase` (default `caseSensitive:false`) are case-insensitive; `contains`, `startsWith`, `endsWith` are case-sensitive by default (pass `caseSensitive:false` to change). `sort` is case-sensitive (uppercase before lowercase).
- **`~` matches tokens, not substrings:** `"helloWorld" ~ "World"` is false; use `contains` for substrings or wildcards (`~ "*world*"`).
- **Strong typing:** comparing values of different types (for example a string to a long) is not an error but evaluates to `false` for `==`; convert with `toLong`, `toString`, `toTimestamp`, etc.
- **Distinct vs. dedup:** `dedup` keeps whole records and picks a random one per key unless `sort:` is given; `summarize ... by:` returns only group fields and aggregates.
- **Subqueries are execution blocks** in square brackets: `in [fetch ...]`, `join [fetch ...], on:{...}`, `append [fetch ...]`. The `in` operator subquery must return a single field.
- **No `SELECT *` and no schema:** `fetch` returns all fields; unknown fields are resolved at runtime and can be extracted on read with `parse`.
- **Sampling and scan limits change results:** `samplingRatio` returns a fraction of records and `scanLimitGBytes` (default 500 GB) can stop the scan early — unlike SQL, a "full" result is not guaranteed unless you set these deliberately.
- **Permissions filter silently:** record- and field-level permissions can remove records or fields from results without an error.

## Common mistakes

- `fetch events | filter event.type = "x"` → `filter event.type == "x"`.
- `filter loglevel == 'ERROR'` → `filter loglevel == "ERROR"`.
- `summarize count() by host.name` (KQL style) → `summarize count(), by:{host.name}`.
- `summarize sum(amount) | where sum > 10` → `summarize s = sum(amount) | filter s > 10`.
- `sort -journeyWeeks` (SPL style) → `sort journeyWeeks desc`.
- `fields - debug_field` (SPL style) → `fieldsRemove debug_field`.
- `fetch event` → the data object is `events` (the official comparison page contains this typo).
- `SELECT DISTINCT a` translated as `fields a` → use `dedup a` or `summarize count(), by:{a}`.
- `filter content contains "x"` (KQL style) → `filter contains(content, "x")` or `filter content ~ "x"`.
- `where timestamp > ago(1h)` → `fetch logs, from:-1h`.
