# Patterns and examples

All examples are API-style payloads with `"isDeployed": false`. They were checked statically
(JSON syntax, documented field names and identifiers); none was executed. Identifiers marked
`<..._ACTION_ID_FROM_EXPORT>` are not documented — build that task in the UI once and copy the
identifier and input keys from the export.

## Pattern catalog

| Use case | Trigger | Tasks |
|---|---|---|
| Problem notification | Problem trigger, `triggerOn: open`, `analysisReady: true` | DQL enrichment → Slack/Teams/Email |
| Ticket lifecycle | Problem trigger `open-and-close` | Custom conditions on the problem state field (inspect a sample event) → create / resolve (PagerDuty dedup key, JSM alias) |
| Scheduled report | Fixed time + scheduling rule with business calendar (or cron without rule) | DQL → `md_table` → email |
| Remediation with approval | Problem/Davis event trigger | Diagnose (DQL) → Approval → K8s rollout restart / Ansible job → verify (DQL) |
| Business event reaction | Event trigger on `bizevents` | Loop over items → HTTP |
| Security finding routing | Event trigger on `security.events` | Filter by risk → Jira/ServiceNow |
| Release validation | API run from CI (`uniqueQualifier`) | SRG validate guardian → condition on `validation_status` |
| AI triage | Problem trigger + `dt.davis.is_duplicate == false` | Run agent (SRE Agent) → annotate / notify |
| Reusable step | Run workflow | Parent passes input, child returns `result` |

## Example 1 — problem → enrich → notify, with error branch

```json
{
  "title": "Problem notification with error context",
  "type": "STANDARD",
  "isDeployed": false,
  "isPrivate": true,
  "actor": "<SERVICE_USER_ID>",
  "trigger": {
    "eventTrigger": {
      "isActive": true,
      "triggerConfiguration": {
        "type": "davis-problem",
        "value": {
          "triggerOn": "open",
          "analysisReady": true,
          "severityThreshold": 2,
          "categories": { "monitoringUnavailable": false, "availability": true, "error": true, "slowdown": true,
                          "resource": true, "custom": false, "info": false },
          "entityTags": { "env": ["prod"] },
          "entityTagsMatch": "all",
          "customFilter": "dt.davis.is_duplicate == false"
        }
      }
    }
  },
  "tasks": {
    "get_error_logs": {
      "name": "get_error_logs",
      "action": "dynatrace.automations:execute-dql-query",
      "waitBefore": 30,
      "input": {
        "query": "fetch logs, from:now()-30m\n| filter loglevel == \"ERROR\"\n| summarize errors = count(), by:{k8s.workload.name}\n| sort errors desc\n| limit 10"
      },
      "position": { "x": 0, "y": 1 },
      "predecessors": []
    },
    "notify_team": {
      "name": "notify_team",
      "action": "<SLACK_SEND_MESSAGE_ACTION_ID_FROM_EXPORT>",
      "input": {
        "connection": "<SLACK_CONNECTION_ID>",
        "channel": "<SLACK_CHANNEL>",
        "message": "*{{ event()['display_id'] }}* {{ event()['event.name'] }}\n{{ problem_link() }}\n{{ result('get_error_logs') | md_table }}"
      },
      "conditions": { "states": { "get_error_logs": "OK" } },
      "position": { "x": 0, "y": 2 },
      "predecessors": ["get_error_logs"]
    },
    "notify_fallback": {
      "name": "notify_fallback",
      "action": "<SLACK_SEND_MESSAGE_ACTION_ID_FROM_EXPORT>",
      "input": {
        "connection": "<SLACK_CONNECTION_ID>",
        "channel": "<SLACK_CHANNEL>",
        "message": "{{ event()['display_id'] }}: enrichment query failed — {{ problem_link() }}"
      },
      "conditions": { "states": { "get_error_logs": "NOK" } },
      "position": { "x": 1, "y": 2 },
      "predecessors": ["get_error_logs"]
    }
  }
}
```

Slack input keys (`connection`, `channel`, `message`) mirror the UI labels and are not
documented as JSON keys — confirm them in an export. Permissions: actor needs `storage:events:read`, `storage:logs:read`, `storage:buckets:read`;
Slack connection shared with the actor; Slack permissions from [connectors.md](connectors.md).

## Example 2 — weekday report, only when there is something to report

```json
{
  "title": "Weekday error report",
  "type": "STANDARD",
  "isDeployed": false,
  "trigger": {
    "schedule": {
      "isActive": true,
      "trigger": { "type": "cron", "cron": "15 7 * * 1-5" },
      "timezone": "Europe/Vienna"
    }
  },
  "tasks": {
    "count_errors": {
      "name": "count_errors",
      "action": "dynatrace.automations:execute-dql-query",
      "input": {
        "query": "fetch logs, from:now()-24h\n| filter loglevel == \"ERROR\"\n| summarize errors = count(), by:{dt.entity.service}\n| filter errors > 100\n| sort errors desc"
      },
      "position": { "x": 0, "y": 1 },
      "predecessors": []
    },
    "summarize": {
      "name": "summarize",
      "action": "dynatrace.automations:run-javascript",
      "input": {
        "script": "import { result } from '@dynatrace-sdk/automation-utils';\n\nexport default async function () {\n  const res = await result('count_errors');\n  const rows = res?.records ?? [];\n  return { services: rows.length, total: rows.reduce((s, r) => s + Number(r.errors ?? 0), 0) };\n}"
      },
      "conditions": {
        "states": { "count_errors": "SUCCESS" },
        "custom": "{{ result('count_errors')['records'] | length > 0 }}",
        "else": "SKIP"
      },
      "retry": { "count": 2, "delay": 30, "failedLoopIterationsOnly": true },
      "timeout": 300,
      "position": { "x": 0, "y": 2 },
      "predecessors": ["count_errors"]
    }
  }
}
```

Add a notification task after `summarize` (condition `SUCCESS`) to deliver the report. If you add
a workflow `result` expression, it must always evaluate to a JSON object — also when
`summarize` is skipped.

## Example 3 — business event loop with bounded concurrency

```json
{
  "title": "Forward failed orders",
  "type": "STANDARD",
  "isDeployed": false,
  "hourlyExecutionLimit": 200,
  "trigger": {
    "eventTrigger": {
      "isActive": true,
      "triggerConfiguration": {
        "type": "event",
        "value": { "eventType": "bizevents", "query": "event.type == \"<ORDER_FAILED_EVENT_TYPE>\"" }
      }
    }
  },
  "tasks": {
    "forward": {
      "name": "forward",
      "action": "dynatrace.automations:http-function",
      "input": {
        "method": "POST",
        "url": "https://<TARGET_HOST>/orders/failed",
        "headers": { "Content-Type": "application/json" },
        "payload": "{{ event() | to_json }}"
      },
      "retry": { "count": 3, "delay": 60, "failedLoopIterationsOnly": true },
      "position": { "x": 0, "y": 1 },
      "predecessors": []
    }
  }
}
```

Requirements: `<TARGET_HOST>` in External requests; authentication via credential vault
selected in the UI; actor has `storage:bizevents:read`. The generic event trigger has no
deduplication — the target must be idempotent.

## Example 4 — sub-workflow contract

Child (reusable): input defaults `{"namespace": ""}`, tasks read `{{ input()['namespace'] }}`,
`result` returns `{"restarted": ...}`. Parent: Run workflow task (identifier from export) passing
`{"namespace": "{{ event()['k8s.namespace.name'] }}"}`; successors read
`{{ result('run_child')['restarted'] }}`. Parent needs `automation:workflows:run`; child must be
live and standard. Verify the event field name in a sample event first.

## Anti-patterns

- Event trigger on `events` with `event.kind == "DAVIS_PROBLEM"` to notify on problems → use the problem trigger.
- One workflow per team copy-pasted → one workflow with an Ownership "Get owners" task and a loop.
- Approval after the destructive action → approval must precede it.
- Long-running polling inside one JS task → loop with `waitBefore`, or split tasks (120 s limit).
