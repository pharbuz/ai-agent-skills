# Schedules, scheduling rules, and business calendars

## Schedule trigger types

| UI name | API `trigger` | Key fields | Notes |
|---|---|---|---|
| Fixed time | `{"type": "time", "time": "HH:mm"}` | Run at | Daily by default; attach a rule to limit days. |
| Time interval | `{"type": "interval", "intervalMinutes": n, "betweenStart": "HH:mm", "betweenEnd": "HH:mm"}` | 1–720 minutes | Optional active window ("Don't run before/after"). |
| Cron | `{"type": "cron", "cron": "m h dom mon dow"}` | 5-field Debian cron | Supports `*` `,` `-` `*/n` `n/m`. No Quartz 6-field, no `?`. |
| Once | `{"type": "once", "at": "2026-12-25T14:30:00"}` | ISO 8601 without zone | Interpreted in the schedule `timezone`. |

Schedule-level fields: `timezone` (IANA; UI default UTC for fixed time/interval; cron UI defaults
to the browser locale — always set it explicitly in JSON), `isActive`, `rule` (scheduling rule
ID), `filterParameters`:

| filterParameters field | Meaning |
|---|---|
| `earliestStart` | Start date. |
| `earliestStartTime` | Time on the start date (default `"00:00"`). |
| `until` | End date ("After a date"). |
| `count` | Number of runs ("After number of runs"; API default 10, min 1; Terraform docs state max 10). |
| `includeDates` / `excludeDates` | Explicit date lists. |

The UI documents scheduling rules for fixed time and time interval triggers. The API sample also
shows `rule` next to a cron trigger; combining them is not further documented.

Verify with **Show next 10 runs** in the UI, or `POST /schedules/preview` via the API.
Stagger start times of workflows that hit the same system (e.g. `00:00`, `00:03`, `00:07`).

## Daylight saving time (documented)

| Trigger kind | Spring forward | Fall back |
|---|---|---|
| Interval-based (time interval; cron with wildcard in hour or minute) | No runs in the skipped hour | Extra runs in the repeated hour |
| Interval with active window | Window starting in skipped hour starts right after the change; window fully inside it → no run that day | Window in repeated hour runs once, in the second occurrence |
| Time-based (fixed time; cron without wildcard in hour/minute) | Fires at the first valid time after the change (02:30 → 03:00) | Fires once, in the first occurrence |

Recommendation (not a documented rule): for jobs that must run exactly once a day in a DST zone,
use a fixed time outside 01:00–03:59 local, or use `UTC`.

## Scheduling rules

Managed in Workflows > Settings > Rules or `/scheduling-rules`. Requires
`automation:rules:read` / `automation:rules:write`.

| `ruleType` | Payload | Purpose |
|---|---|---|
| `rrule` | `rrule: {freq, datestart, interval, byday, bymonth, bymonthday, bysetpos, byweekno, byyearday, byworkday, until, wkst}` | RFC 5545-style recurrence. `freq`: YEARLY…SECONDLY; `byday`: MO…SU; `byworkday`: `WORKING`, `HOLIDAYS`, `OFF`; `datestart` required; `interval` default 1. |
| `grouping` | `groupingRule: {combine: [ids], intersect: [ids], subtract: [ids]}` | Set algebra over other rules. |
| `fixed_offset` | `fixedOffsetRule: {rule: id, offset: days}` | Shift another rule by N days. |
| `relative_offset` | `relativeOffsetRule: {sourceRule, targetRule, direction: "next"\|"previous"}` | Pick next/previous day of a target rule relative to a source rule. |

Plus `title`, `description`, `businessCalendar` (calendar ID). Preview with
`POST /scheduling-rules/preview` (`dateTo` at most 182 days after `dateFrom`).

Example — every working day (use with a fixed time trigger):

```json
{
  "title": "Working days",
  "ruleType": "rrule",
  "businessCalendar": "<BUSINESS_CALENDAR_ID>",
  "rrule": { "freq": "DAILY", "datestart": "2026-01-01", "byworkday": "WORKING" }
}
```

Example — last working day of each month (rrule):

```json
{
  "title": "Last working day of month",
  "ruleType": "rrule",
  "businessCalendar": "<BUSINESS_CALENDAR_ID>",
  "rrule": { "freq": "MONTHLY", "datestart": "2026-01-01", "byworkday": "WORKING", "bysetpos": [-1] }
}
```

Field names and types (`bysetpos`, `bymonth`, `bymonthday`, `byweekno`, `byyearday` are number
arrays; `byday` is an array of `MO`…`SU`) match the SDK schema. Statically checked only — confirm
the produced dates with the rule preview endpoint or the UI preview.

## Business calendars

`/business-calendars`, permissions `automation:calendars:read` / `automation:calendars:write`.

```json
{
  "title": "<CALENDAR_TITLE>",
  "weekstart": 1,
  "weekdays": [1, 2, 3, 4, 5],
  "holidays": [{ "date": "2026-12-25", "title": "Christmas Day" }],
  "validFrom": "2026-01-01",
  "validTo": "2026-12-31",
  "description": "Working days for <TEAM>"
}
```

- `weekdays` accepts 1–7 (Monday = 1) or `"MO"`…`"SU"`.
- Public holiday sources: `GET /schedules/holiday-calendars` and `GET /schedules/holiday-calendars/{key}?from=&to=`.
- Each environment ships a default calendar; rules reference calendars by ID. Whether it
  contains public holidays, and behavior outside `validFrom`/`validTo`, is not documented —
  copy holidays from the holiday-calendar endpoints into `holidays` and check the preview.

## Jinja helpers for schedules

`calendars(id)`, `scheduling_rules()`, `scheduling_rules_includes(id, date)`,
`scheduling_rules_preview(id, start=..., count=...)`, `seconds_before('hh:mm:ss', 'TZ')`.
See [jinja-expressions.md](jinja-expressions.md). Note: the Jinja documentation shows calendar
and rule objects with snake_case keys (`rule_type`, `business_calendar`, `valid_from`) while the
REST API uses camelCase — use the casing of the interface you are calling.
