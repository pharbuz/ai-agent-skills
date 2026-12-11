# Tasks and control flow

## Graph basics

- Tasks run when all predecessors have finished and their state conditions match.
- Tasks with no predecessors start right after the trigger.
- A task can read `result()` only of its **direct** predecessors. Reading another task gives
  "Undefined variables". Add the task as a predecessor (state `ANY` if it must not gate execution)
  or pass data through an intermediate task.
- Inactive tasks (`"active": false`) are skipped.

## State conditions

| UI label | JSON value | Matches predecessor state |
|---|---|---|
| success or skipped (UI default) | `OK` | Success, Skipped |
| success | `SUCCESS` | Success |
| error or cancelled | `NOK` | Error, Cancelled |
| error | `ERROR` | Error |
| any | `ANY` | Any final state |

```json
{
  "conditions": {
    "states": { "check_status": "SUCCESS", "fetch_owner": "OK" },
    "custom": "{{ result('check_status')['records'] | length > 0 }}",
    "else": "SKIP"
  }
}
```

- `custom` is a Jinja expression that must render a boolean; evaluated only after predecessors
  finished and states matched.
- `else`: `STOP` (UI default "stop here") marks the task **Discarded** and the branch does not
  continue; `SKIP` marks it **Skipped**, so successors with the default `OK` condition still run.
- The first task can have a custom condition on the trigger event, but no state condition.
- Error-handling branch pattern: a task with `{"states": {"main_task": "NOK"}}` that notifies,
  next to the happy path with `{"states": {"main_task": "SUCCESS"}}`.

## Task options

| Option | JSON | Default | Limits / behavior |
|---|---|---|---|
| Wait before | `waitBefore` (s) | 0 | Max 86,400 s. Jinja allowed, e.g. `{{ seconds_before('08:00:00', 'Europe/Vienna') }}`. |
| Loop | `withItems: "item in <list>"`, `concurrency` | concurrency 1 | Access `{{ _.item }}` (variable name as declared). Result is always a list in item order; logs concatenated. |
| Retry on error | `retry: {count, delay, failedLoopIterationsOnly}` | UI: 2 retries, 30 s, only failed iterations | See contradiction below. |
| Timeout | `timeout` (s) | 3600 | Up to 7 days (604,800 s). Covers the whole task including retries and loop iterations. |
| Action runtime | — | 120 s | Per single action invocation; cannot be increased. Split work across loop iterations or tasks. |

Contradiction: Terraform provider docs state retry `count` default 1 and `delay` default 1
(range 1–3600 s) and task timeout default 15 minutes; the Workflows UI/API documents 2 retries,
30 s delay, and 3600 s timeout. Always set these explicitly in as-code definitions.

Loop sizing: the DQL task returns at most 1,000 records by default — a loop never sees more
unless the query sets a higher `limit`. Size the task timeout roughly as
(items ÷ concurrency) × per-item duration × (1 + retries) (recommendation).

Loop example (iterate DQL records):

```json
{
  "notify_each_owner": {
    "name": "notify_each_owner",
    "action": "dynatrace.automations:http-function",
    "predecessors": ["get_owners"],
    "conditions": { "states": { "get_owners": "SUCCESS" } },
    "withItems": "owner in {{ result('get_owners')['records'] }}",
    "concurrency": 3,
    "input": {
      "method": "POST",
      "url": "https://<TICKET_SYSTEM_HOST>/api/notify",
      "payload": "{{ {'team': _.owner['team'], 'problem': event()['display_id']} | to_json }}"
    },
    "position": { "x": 0, "y": 3 }
  }
}
```

## Task states

| UI | API | Meaning |
|---|---|---|
| Idle | `IDLE` | Predecessors not completed yet |
| Running | `RUNNING` | At least one action execution running or waiting to start |
| Waiting for approval | `AWAITING_APPROVAL` | Paused until approved/declined or timed out |
| Success | `SUCCESS` | Last retry succeeded; for loops, all iterations succeeded |
| Error | `ERROR` | All retries failed, a loop iteration failed, input evaluation failed, or the task timed out |
| Skipped | `SKIPPED` | Conditions unmet with `else: SKIP`, or task disabled |
| Discarded | `DISCARDED` | Conditions unmet with `else: STOP` |
| Canceled | `CANCELLED` | Cancelled by user; running action executions complete first |
|  | `WAITING`, `POST_PROCESSING`, `UNKNOWN` | Additional API enum values (not described further) |

Timeout always applies: when it fires, the task fails; a still-running action execution completes
but its outcome no longer changes the task state. Execution state is purged after 30 days, which
is also the implicit maximum execution duration.

Execution states: Running, Success, Error, Cancelled (API also `PAUSED`, `UNKNOWN`).

## Sub-workflows (Run workflow action)

- Calls any live **standard** workflow; recursion is not allowed.
- Input is merged with the sub-workflow's default input; the task result is the sub-workflow's
  `result` expression output.
- Cancelling the parent recursively cancels sub-workflows. A trashed sub-workflow → task Error.
- The **parent's actor** needs `automation:workflows:run` and access to the sub-workflow.
  Whose permissions the child's tasks use (parent actor or child actor) is not documented —
  verify with a test run before relying on it.

## Testing tasks safely

- **Run single task** (editor): runs only that task with sample/previous data; ignores retry,
  waitBefore, and conditions; a looped task runs the first item only. It performs the real
  action — it is not a dry run. Requires write permission and being the actor or
  `iam:service-users:use` for the actor.
- **Draft run**: full run of the draft version; not shown in the Executions list.
- Prefer read-only tasks (DQL, GET) when testing; disable (`active: false`) side-effecting tasks.
