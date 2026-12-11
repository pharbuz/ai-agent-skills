# DQL in workflows

DQL shows up in three places. Write general DQL with the `dynatrace-dql` / `dt-dql-essentials`
skills; this file covers only the workflow-specific rules.

| Place | Syntax | Rules |
|---|---|---|
| Execute DQL Query task (`query` input) | Full DQL query (`fetch …` pipeline) | Jinja allowed inside the query. Default timeframe 2 h, default 1,000 records. Runs as the actor. |
| Event trigger `query` / problem & Davis `customFilter` | DQL **matcher** expression (boolean condition only) | No `fetch`, no pipes. Compiled matcher ≤ 1,000 chars. |
| Run JavaScript | `@dynatrace-sdk/client-query` (`queryExecutionClient`) | Poll for results within the 120 s runtime. |

## Query task patterns

Explicit timeframe and limit:

```dql
fetch logs, from:now()-30m
| filter loglevel == "ERROR" and k8s.namespace.name == "{{ input()['namespace'] }}"
| summarize errors = count(), by:{k8s.workload.name}
| sort errors desc
| limit 20
```

`input()['namespace']` reads a workflow input (define it in the workflow `input` defaults or pass
it at run time). For event fields, inspect a sample result first — field names differ per event kind.

Query the triggering event without waiting for Grail ingestion:

```dql
data json:"""{{ event() | to_json }}"""
| fields display_id, event.name, event.category
```

Look up an earlier record with a time window around the event:

```dql
fetch dt.davis.problems, from:now()-2h
| filter display_id == "{{ event()['display_id'] }}"
| limit 1
```

If the record must come from Grail, set `waitBefore` 30–45 s on this task — the triggering
record may not be queryable yet.

## Using results

- `result('task')['records']` — list of row dicts; keys are field names (`'count()'` when unnamed —
  name your aggregations).
- `result('task')['types']`, `['metadata']` — schema and query metadata.
- Condition: `{{ result('task')['records'] | length > 0 }}`.
- Message table: `{{ result('task') | md_table }}`.
- Loop: `withItems: "row in {{ result('task')['records'] }}"`.
- **Fail on empty result** (UI option) turns an empty result into a task error.

## Inputs beyond `query`

UI also offers Filter segment and Timezone (UTC default — notebooks/dashboards use browser or
user time zone, so the same query can bucket differently in a workflow). Their JSON keys are
not documented; copy from an export.

## Audit and monitoring queries

```dql
fetch dt.system.events
| filter event.kind == "WORKFLOW_EVENT" and event.provider == "AUTOMATION_ENGINE"
```

Requires `storage:system:read` (optionally restricted with
`storage:event.provider = "AUTOMATION_ENGINE"` and `storage:table-name = "dt.system.events"`).
Task tests from the editor are marked with `dt.automation_engine.is_task_test`.
