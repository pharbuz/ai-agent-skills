# Workflow definition schema

Source of truth: Automation API v1 workflow create/update schema (`POST /workflows`). The UI
export JSON, the API payload, and the template YAML are related but not identical.

## Four representations

| Representation | How produced | Notable differences |
|---|---|---|
| API payload | You send it to `POST/PUT /platform/automation/v1/workflows` | Fields below. `isDeployed` defaults to `true`. |
| API response | Returned by `GET /workflows/{id}` | Adds read-only fields: `lastExecution`, `triggerType`, `modificationInfo`, `version`, `workflowLimit`, `throttle.isLimitHit`, `throttle.limitEvents`, `schedule.isFaulty`, `schedule.nextExecution`, `eventTrigger.filterQuery`, `eventTrigger.uniqueExpression`. Strip them before re-sending. |
| UI download (JSON) | Workflows > Download | Includes connections and user references. Some doc examples show extra keys (`taskDefaults`, `triggerType: "Manual"`, `schemaVersion: 3`, empty `trigger: {}` for on demand) — these are not in the REST request schema; treat as export artifacts. |
| Template (YAML) | Download template / `GET /workflows/{id}/template` | `{metadata: {version, dependencies: {apps: [{id, version}]}, inputs: [...]}, workflow: {...}}`. Connections cleared; no `id`, `actor`, `owner`. Inputs list connection placeholders (`type`, `schema`, `connectionFilter`, `targets`). |

## Workflow object (request)

| Field | Type | Notes |
|---|---|---|
| `id` | uuid | Optional on create. Trashed IDs cannot be reused. |
| `title` | string | Required. |
| `description` | string | |
| `isDeployed` | boolean | Default `true` — creates a live workflow. Set `false` for review drafts. |
| `type` | `STANDARD` \| `SIMPLE` | |
| `tasks` | map name → Task | Key must equal task `name`. |
| `trigger` | object | `{}`/omitted = on demand; `{"schedule": {...}}` or `{"eventTrigger": {...}}`. |
| `actor` | string | User or service-user ID. |
| `owner` / `ownerType` | string / `USER` \| `GROUP` | |
| `isPrivate` | boolean | Default `true`. |
| `input` | object | Default workflow input (≤10 MB). |
| `result` | string | Expression evaluating to a JSON object (standard only). |
| `hourlyExecutionLimit` | integer | Default 1000. |
| `guide` | string | Markdown guide shown with the workflow. |
| `schemaVersion` | integer | Set by server/export. |
| `basedOnTemplate` | object | `trackingId`, `originAppId`, `version`, `title`. |
| `throttle`, `unacknowledgedSkippedScheduleAt` | | Server-managed state. |

## Task object

| Field | Type | Default / notes |
|---|---|---|
| `name` | string | Required, equals the map key. |
| `action` | string | Required, `<app>:<action>`. |
| `description` | string | |
| `input` | object | Action-specific; Jinja allowed except in Run JavaScript `script`. |
| `active` | boolean | Default `true`; inactive tasks are skipped. |
| `position` | `{x, y}` | Grid coordinates; x ≥ -1000 (0 = center), y ≥ 1. |
| `predecessors` | string[] | Task names. |
| `conditions` | `{states, custom, else}` | `states`: map predecessor → `OK`\|`SUCCESS`\|`NOK`\|`ERROR`\|`ANY`; `custom`: Jinja boolean; `else`: `SKIP`\|`STOP`. |
| `withItems` | string | `"item in [1, 2, 3]"` or `"item in {{ result('t')['records'] }}"`. |
| `concurrency` | int/string | Loop parallelism, default 1. |
| `retry` | `{count, delay, failedLoopIterationsOnly}` | `count` required; `delay` seconds; `failedLoopIterationsOnly` default true. |
| `timeout` | int/string (s) | Default 3600; max 604800 (7 days). |
| `waitBefore` | int/string (s) | Default 0; max 86400. |
| `customSampleResult` | any | Sample used in the editor. |

## Trigger objects

Schedule:

```json
{
  "schedule": {
    "isActive": true,
    "trigger": { "type": "cron", "cron": "0 8 * * 1-5" },
    "timezone": "Europe/Vienna",
    "rule": "<SCHEDULING_RULE_ID>",
    "filterParameters": {
      "earliestStart": "2026-01-05",
      "earliestStartTime": "00:00",
      "until": "2026-12-31",
      "count": 10,
      "includeDates": [],
      "excludeDates": []
    }
  }
}
```

Other schedule trigger shapes: `{"type": "time", "time": "08:30"}`,
`{"type": "interval", "intervalMinutes": 30, "betweenStart": "08:00", "betweenEnd": "18:00"}`,
`{"type": "once", "at": "2026-12-25T14:30:00"}` (ISO without time zone).

Event trigger:

```json
{
  "eventTrigger": {
    "isActive": true,
    "triggerConfiguration": {
      "type": "event",
      "value": { "eventType": "bizevents", "query": "event.type == \"<EVENT_TYPE>\"" }
    }
  }
}
```

`type` is `event`, `davis-problem`, or `davis-event`; see [triggers.md](triggers.md).

## Minimal valid standard workflow (API payload)

```json
{
  "title": "<WORKFLOW_TITLE>",
  "type": "STANDARD",
  "isDeployed": false,
  "isPrivate": true,
  "trigger": {},
  "tasks": {
    "query_errors": {
      "name": "query_errors",
      "action": "dynatrace.automations:execute-dql-query",
      "input": { "query": "fetch logs, from:now()-1h | filter loglevel == \"ERROR\" | summarize count()" },
      "position": { "x": 0, "y": 1 },
      "predecessors": []
    }
  }
}
```

Statically checked only (JSON syntax and documented field names); not executed.
