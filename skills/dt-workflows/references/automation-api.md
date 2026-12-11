# Automation API (AutomationEngine REST API v1)

Base URL: `https://<ENVIRONMENT_ID>.apps.dynatrace.com/platform/automation/v1`
Auth: `Authorization: Bearer <PLATFORM_TOKEN_OR_OAUTH_ACCESS_TOKEN>` — a platform token or OAuth
client token with the scopes below. Keep tokens in a secret store or environment variable.

**Safety:** `POST/PUT/PATCH/DELETE` calls and `/run`, `/cancel`, `/pause`, `/resume`,
`/restore`, `/reset-throttles` change live state. Prepare them for the user; execute only with
explicit authorization for that exact call.

## Endpoints

| Area | Endpoints | Scopes |
|---|---|---|
| Workflows | `GET/POST /workflows`, `GET/PUT/PATCH/DELETE /workflows/{id}` (`DELETE ?trash=true` → trash), `POST /workflows/{id}/duplicate`, `GET /workflows/{id}/export`, `GET /workflows/{id}/template`, `GET /workflows/{id}/tasks`, `GET /workflows/{workflowId}/tasks/{id}`, `GET /workflows/{id}/actions` | `automation:workflows:read` / `:write` |
| History | `GET /workflows/{id}/history[/{version}]`, `.../{version}/export`, `.../{version}/template`, `POST .../{version}/restore` | read / write |
| Run | `POST /workflows/{id}/run` | `automation:workflows:run` |
| Throttle | `POST /workflows/{id}/reset-throttles` | write |
| Executions | `GET /executions`, `GET /executions/{id}`, `/log`, `/all-event-logs`, `/actions`, `/transitions`; `POST /executions/{id}/cancel`, `/pause`, `/resume` | read / run |
| Task executions | `GET /executions/{executionId}/tasks[/{id}]`, `/input`, `/result`, `/log`; `POST .../{id}/cancel` | read / run |
| Action executions | `GET /action-executions/{id}`, `/log`; `GET /actions-sample-result/{actionIdentifier}` | read |
| Business calendars | `GET/POST /business-calendars`, `GET/PUT/PATCH/DELETE /business-calendars/{id}`, `/duplicate`, `/history[/{version}]`, `/restore` | `automation:calendars:read/write` |
| Scheduling rules | same pattern under `/scheduling-rules`, plus `POST /scheduling-rules/preview` | `automation:rules:read/write` |
| Schedules | `POST /schedules/preview`, `GET /schedules/timezones`, `GET /schedules/holiday-calendars[/{key}]` | read |
| Event triggers | `POST /event-triggers/filter-preview` | read |
| Settings | `GET /settings`, `/settings/user`, `/settings/user-permissions`, `/settings/service-users`, `POST /settings/authorizations-update` | read / write / admin |
| Trash | `GET /trash/workflows[/{id}]`, `DELETE /trash/workflows/{id}` (permanent), `POST /trash/workflows/{id}/restore` (`isDeployed`) | write |
| Webhook handlers | `GET/PUT/DELETE /webhook-handlers[/{connectionId}]` (`validationMethod`: `slack`, `static`, `hmac-sha256`) | `automation:webhookhandlers:read/write` |
| Version | `GET /version` | — |

`adminAccess=true` query parameter applies admin mode (requires `automation:workflows:admin`).

## Run a workflow

```http
POST /platform/automation/v1/workflows/<WORKFLOW_ID>/run
Content-Type: application/json
Authorization: Bearer <TOKEN>

{
  "input": { "namespace": "<K8S_NAMESPACE>" },
  "params": { "requestedBy": "<CALLER_NAME>" },
  "uniqueQualifier": "<IDEMPOTENCY_KEY>"
}
```

- 201 = execution created; 202 = an execution with the same `uniqueQualifier` already exists
  (idempotency). Use a stable ID per logical run (pipeline run ID, not per-attempt ID). How long
  a qualifier is remembered is not documented.
- Works for any live workflow regardless of its trigger. For SIMPLE workflows, `?monitor=true` keeps
  execution data available for monitoring until the execution completes.
- Read `input()` / `execution().params` in tasks.

## List and filter executions

`GET /executions?workflow=<WORKFLOW_ID>&state=ERROR&startedAt__gte=<ISO_TIME>&limit=20`

(`ordering` takes a field name; accepted values are not enumerated in the docs.)

Filters: `workflow`, `state`, `trigger`, `triggerType`, `user`, `parentExecution`,
`parentWorkflow`, `schedule`, `startedAt__gte`, `startedAt__lte`, `subworkflowOfTask`, `search`,
`limit`, `offset`, `ordering`. Draft runs and simple-workflow executions are not listed.

Workflow list filters: `id`, `isDeployed`, `lastExecution__state__in`,
`modificationInfo__lastModifiedBy`, `owner`, `ownerType`, `search`, `triggerType`,
`trigger__schedule__isFaulty`, `type`, `unacknowledgedSkippedScheduleAt__gte/__lte`.

## Create a workflow safely

- Send the payload with `"isDeployed": false` to create a draft for review; the default `true`
  deploys immediately and activates triggers.
- Strip response-only fields (`lastExecution`, `modificationInfo`, `version`, `throttle`, etc.)
  before `PUT`.
- `PATCH` updates only the given fields.

## Errors

Envelope: `{"error": {"message": "...", "code": 400, "details": {"errorCode": "...", "errorRef": "..."}}}`.
401 = token; 403 = scope/policy; 404 = ID or private workflow not visible to caller; 429 = throttling.

## SDK equivalent

`@dynatrace-sdk/client-automation` exposes `workflowsClient`, `executionsClient`,
`businessCalendarsClient`, `schedulingRulesClient` (and others) with the same operations, for
use inside Run JavaScript or Dynatrace apps.

## CLI

The `dtctl` skill covers command-line workflow management; prefer it when the user works in a terminal.
