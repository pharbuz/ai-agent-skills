# Triggers

A workflow has exactly one trigger. Triggers fire only for live (deployed) workflows whose
trigger is active. Independently of the trigger, any live workflow can be started with
`POST /workflows/{id}/run` (also when its trigger is switched off).

| Category | Trigger | API `type` |
|---|---|---|
| On demand | Manual run / API | (empty trigger) |
| Event | Problem trigger | `davis-problem` |
| Event | Davis event trigger | `davis-event` |
| Event | Event trigger (generic) | `event` |
| Schedule | Fixed time, Time interval, Cron, Once | `time`, `interval`, `cron`, `once` — see [scheduling.md](scheduling.md) |

## Choosing an event trigger

| Need | Use | Why |
|---|---|---|
| React to Davis problems | Problem trigger | Deduplicated across the problem lifecycle; fires once per selected phase. |
| React to a specific Davis event (not a problem) | Davis event trigger | Deduplicated per event lifecycle; filter by event name. |
| Business events, security events, custom events, system events | Event trigger | DQL matcher on one event type; **no deduplication** — fires on every matching record. |
| Site Reliability Guardian validation from CI/CD | Event trigger on the delivery event, or an API run | API run needs a platform token with `automation:workflows:run`. |

## Problem trigger (`davis-problem`)

```json
{
  "eventTrigger": {
    "isActive": true,
    "triggerConfiguration": {
      "type": "davis-problem",
      "value": {
        "triggerOn": "open",
        "categories": { "availability": true, "error": true, "slowdown": true, "resource": true,
                        "custom": false, "info": false, "monitoringUnavailable": false },
        "severityThreshold": 2,
        "analysisReady": true,
        "problemOpenDuration": 15,
        "entityTags": { "<TAG_KEY>": ["<TAG_VALUE>"] },
        "entityTagsMatch": "all",
        "maintenanceWindowTriggerBehavior": "outside",
        "triggerOnUpdateFields": ["event.severity", "root_cause_entity_id"],
        "customFilter": "dt.davis.is_duplicate == false"
      }
    }
  }
}
```

| Field | Values / notes |
|---|---|
| `triggerOn` | `open`, `open-and-close`, `close`. Replaces deprecated `onProblemClose`. |
| `categories` | Booleans: `monitoringUnavailable`, `availability`, `error`, `slowdown`, `resource`, `custom`, `info`. Required. |
| `severityThreshold` | ITIL severity: 1 Critical, 2 Major, 3 Minor, 4 Warning, 5 Informational; matches that value or more severe (3 → 1, 2, 3). Independent of the `error` **category** (problem type). A problem's severity can only increase. |
| `analysisReady` | Fire only after the first root-cause analysis finished (recommended when tasks use root cause). |
| `problemOpenDuration` | Minimum open duration in minutes: 5, 10, 15, 30, 60, 120, 240, 1440, 10080. |
| `triggerOnUpdateFields` | Re-trigger when these change: `dt.davis.affected_users_count`, `dt.davis.impact_level`, `event.category`, `event.severity`, `root_cause_entity_id`, `smartscape.affected_entities`. |
| `entityTags` | Map key → value or list, e.g. `{"env": ["prod"], "team": []}` (empty list = key only). |
| `entityTagsMatch` | `all` or `any`. |
| `maintenanceWindowTriggerBehavior` | `always`, `inside`, `outside`. |
| `customFilter` | Additional DQL matcher expression. |

Inside tasks, `problem_link()` (Jinja) returns a link to the problem — only for problem triggers.

## Davis event trigger (`davis-event`)

Same `triggerOn`, `entityTags`, `entityTagsMatch`, `customFilter`, `maintenanceWindowTriggerBehavior`
fields, plus `names: [{"match": "equals"|"contains", "name": "<EVENT_NAME>"}]`. `types` is deprecated.

## Event trigger (`event`)

```json
{ "type": "event",
  "value": { "eventType": "events", "query": "event.type == \"CUSTOM_DEPLOYMENT\"" } }
```

- `eventType`: `events`, `bizevents`, `security.events`, `dt.system.events`.
- `query` is a **DQL matcher** (the boolean expression used in OpenPipeline/`filter`), not a full DQL query — no `fetch`, no pipes.
- `dt.system.events` only trigger when ingested through OpenPipeline (`isNotNull(dt.openpipeline.pipelines)`).
- No deduplication. Guard against storms with a precise matcher and `hourlyExecutionLimit`.

## Limits and behavior (all event triggers)

- Compiled matcher (form fields + custom filter) ≤ 1,000 characters. Keep form fields broad and
  put detail in the custom filter if you approach the limit.
- Event-triggered executions per workflow per hour are capped by `hourlyExecutionLimit` (default 1,000);
  excess events are throttled (HTTP 429 internally) for up to an hour. Reset with
  `POST /workflows/{id}/reset-throttles`.
- The actor must be able to read the event type: `storage:events:read` (problems, Davis events,
  events), `storage:bizevents:read`, `storage:security.events:read`, `storage:system:read`, plus
  bucket access (`storage:buckets:read`, optionally restricted).
- The triggering record may not yet be queryable in Grail when the first task starts. Add
  `waitBefore: 30`–`45` on the first DQL task, or work on `event()` directly.

## Inspect candidate events before configuring

```dql
fetch dt.davis.problems
```

```dql
fetch dt.davis.events
```

```dql
fetch events | filter event.kind == "DAVIS_PROBLEM"
```

Preview a matcher via `POST /event-triggers/filter-preview`.

## First-task conditions on event data

The first task has no predecessor state, but it can have a custom condition, e.g.
`{{ event()['event.category'] == 'AVAILABILITY' }}`.
