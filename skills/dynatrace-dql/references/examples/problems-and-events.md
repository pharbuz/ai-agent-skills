# Problem and event query patterns

Use this file when you query problems detected by Dynatrace Intelligence (formerly Davis) root-cause analysis and the raw Davis events behind them: counts, active problems, trends, affected entities, resolution time, and concurrently open problems.

**Environment-dependent:** the data objects `dt.davis.problems` and `dt.davis.events` and their fields (`event.id`, `display_id`, `event.status`, `event.start`, `event.end`, `affected_entity_ids`, `resolved_problem_duration`, `dt.davis.is_duplicate`, `dt.davis.is_frequent_event`, `maintenance.is_under_maintenance`, `event.kind`, `event.type` values such as `OSI_HIGH_CPU`) belong to the problems/events data model, which the DQL reference pages do not document. Verify them with `fetch dt.davis.problems | limit 10` before use. IDs and names below are placeholders.

Key model fact: a problem is stored as a series of update records sharing the same `event.id` (stable problem ID; `display_id` is the human-readable `P-...` ID). Take the latest record per problem before filtering on state.

## Contents

- [Count problems in a timeframe](#count-problems-in-a-timeframe)
- [Currently active problems](#currently-active-problems)
- [Problem trend](#problem-trend)
- [Most affected entities](#most-affected-entities)
- [Problems affecting a named host](#problems-affecting-a-named-host)
- [Look up one problem](#look-up-one-problem)
- [Mean time to resolve over time](#mean-time-to-resolve-over-time)
- [Concurrently open problems](#concurrently-open-problems)
- [Davis events over time](#davis-events-over-time)
- [Common mistakes](#common-mistakes)

## Count problems in a timeframe

Goal: number of distinct problems in the last 24 hours.

```dql
fetch dt.davis.problems, from:now()-24h, to:now()
| summarize {problemCount = countDistinctExact(event.id)}
```

- Counting records (`count()`) would count every problem update; count distinct `event.id` instead.

## Currently active problems

Goal: problems whose latest state is active, excluding duplicates.

```dql
fetch dt.davis.problems
| dedup event.id, sort:{timestamp desc}
| filter event.status == "ACTIVE" and dt.davis.is_duplicate == false
| summarize {activeProblems = countDistinctExact(event.id)}
```

- `dedup ..., sort:{timestamp desc}` keeps the newest update of each problem. Filtering `event.status == "ACTIVE"` on all records would also count problems that were active earlier but are closed now.
- The duplicate flag can be set later in a problem's life, which is another reason to evaluate it on the latest record. Drop the `summarize` to list the problems.

## Problem trend

Goal: chart how many problem records occur over 7 days.

```dql
fetch dt.davis.problems, from:now()-7d
| makeTimeseries count(default: 0)
```

- `default: 0` fills slots without problems with `0` instead of `null`. To count each problem once, add `| dedup event.id, sort:{timestamp desc}` before `makeTimeseries`, or use `countDistinctExact(event.id)` as the aggregation.

## Most affected entities

Goal: top 3 entities by number of distinct problems.

```dql
fetch dt.davis.problems
| expand affected_entity_ids
| summarize problem_count = countDistinctExact(display_id), by:{affected_entity_ids}
| sort problem_count desc
| limit 3
```

- `expand` turns the entity-ID array into one record per entity, so each entity can be a group key.

## Problems affecting a named host

Goal: all problems whose affected entities include a host named `myhost`.

```dql
fetch dt.davis.problems
| expand affected_entity_ids
| fieldsAdd host.name = entityName(affected_entity_ids, type: "dt.entity.host")
| filter host.name == "myhost"
```

- `entityName(id, type:)` resolves a classic entity ID to its name; the reference recommends `getNodeName` for Smartscape IDs (`dt.smartscape.*` fields).

## Look up one problem

Goal: the latest state of one problem by its display ID.

```dql
fetch dt.davis.problems
| filter display_id == "P-<id>"
| sort timestamp desc
| limit 1
```

## Mean time to resolve over time

Goal: average resolution time in hours of closed problems, excluding frequent, duplicate, and maintenance-window problems.

```dql
fetch dt.davis.problems, from:now()-7d
| filter event.status == "CLOSED"
| filter dt.davis.is_frequent_event == false
    and dt.davis.is_duplicate == false
    and maintenance.is_under_maintenance == false
| makeTimeseries `AVG Problem duration in hours` = avg(toLong(resolved_problem_duration) / 3600000000000.0),
    time: event.end
```

- `toLong(duration)` yields nanoseconds; dividing by `3600000000000.0` (a double) gives hours as a `double`.
- `time: event.end` places each problem in the slot of its end time instead of the default `timestamp`.

## Concurrently open problems

Goal: number of problems open at each point in time.

```dql
fetch dt.davis.problems
| dedup event.id, sort:{timestamp desc}
| makeTimeseries count = count(), spread: timeframe(from: event.start, to: coalesce(event.end, now()))
```

- `spread:` counts a record in every slot its timeframe overlaps (allowed only with `count`/`countIf`, instead of `time:`).
- `coalesce(event.end, now())` treats still-open problems as lasting until now.
- `dedup` prevents a problem with several update records from being counted several times.

## Davis events over time

Goal: chart CPU-saturation and high-memory events over 7 days.

```dql
fetch dt.davis.events, from:now()-7d, to:now()
| filter event.kind == "DAVIS_EVENT"
| filter in(event.type, array("OSI_HIGH_CPU", "OSI_HIGH_MEMORY"))
| makeTimeseries count = count(default: 0), by:{event.type}
```

- `in(value, array(...))` is a compact alternative to chained `or` comparisons.
- `by:{event.type}` gives one series per event type; drop it for a single total.

## Common mistakes

- `filter event.status == "ACTIVE"` on raw problem records -> `dedup event.id, sort:{timestamp desc}` first, then filter.
- `count()` for number of problems -> `countDistinctExact(event.id)`.
- Comparing a boolean field to a string (`dt.davis.is_duplicate == "true"`) -> compare with `true`/`false`.
- `sort count, direction:"descending"` -> `sort problem_count desc`.
- `spread:` with `avg`/`sum` -> `spread` only works with `count` or `countIf`.
