# Default workflow actions

| UI action | Identifier | Documented JSON input keys | Simple workflow |
|---|---|---|---|
| Run JavaScript | `dynatrace.automations:run-javascript` | `script` | Not allowed |
| Execute DQL Query | `dynatrace.automations:execute-dql-query` | `query` | Allowed |
| HTTP Request | `dynatrace.automations:http-function` | `method`, `url`, `headers`, `payload` | Allowed |
| Approval request | Not documented in retrieved sources | UI: Send request to (`{"userIds": [], "groupIds": []}` in expression mode), Message | Not allowed |
| Run workflow | Not documented in retrieved sources | UI: workflow, input | Not allowed |

For undocumented identifiers or input keys: build the task once in the UI, then copy the
identifier and input structure from the downloaded workflow JSON or `GET /workflows/{id}`.
Never guess them.

## Execute DQL Query

- Inputs (UI): DQL query, Filter segment, Timezone (default UTC), Fail on empty result.
  Only `query` is a documented JSON key; copy the others from an export.
- Default query timeframe: last 2 hours; default 1,000 records (use explicit `from:` and `limit`).
- Result: `{ "records": [...], "types": [...], "metadata": {...} }`.
- Typical condition: `{{ result("dql_task")["records"] | length > 0 }}`.
- To query the triggering event without waiting for Grail ingestion:
  `data json:"""{{ event() | to_json }}"""`.
- Actor needs the `storage:*:read` permissions for the queried data plus bucket access.

## HTTP Request

- Inputs: Method, URL, Authentication (credential vault: Basic or Token), Payload, Headers,
  error handling (HTTP status codes treated as failure).
- Credentials must come from the credential vault. Requirements: credential scope **AppEngine**,
  app access **Workflows**, and the actor must have access. Never put tokens in headers — header
  values are visible in the execution monitor to anyone with workflow access.
- Target hosts must be allowed in Settings > General > External requests.
- Result: `status_code`, `headers`, `body`, `json` (only for JSON responses).

```json
{
  "call_api": {
    "name": "call_api",
    "action": "dynatrace.automations:http-function",
    "input": {
      "method": "POST",
      "url": "https://<TARGET_HOST>/api/v1/events",
      "headers": { "Content-Type": "application/json" },
      "payload": "{{ {'problem': event()['display_id'], 'title': event()['event.name']} | to_json }}"
    },
    "position": { "x": 0, "y": 1 },
    "predecessors": []
  }
}
```

How a vault Token credential is placed in the request (e.g. as `Bearer`) is not documented. If
the target needs a specific header format, use Run JavaScript with the credential vault pattern
(set `Authorization: Bearer ${credential.token}` yourself). Actor requirements for vault
credentials: see [javascript-and-sdk.md](javascript-and-sdk.md#secrets-credential-vault-only).

Authentication is configured through the credential-vault field of the action; the JSON key
for it is not documented — select the credential in the UI and copy from the export.

## Run JavaScript

See [javascript-and-sdk.md](javascript-and-sdk.md). Key points: default-exported async function;
return value is the task result (≤ 6 MB); 120 s runtime; 256 MB memory; Jinja is not evaluated.

## Approval request

- Sends an email (from `no-reply@dynatrace.com`) to listed users/groups with a link to approve
  or decline. Inputs: recipients, message.
- Timeout 24 hours. Decline or timeout → task Error. No task result.
- Slack Connector also offers a "Request approval" action with Approve/Decline buttons in Slack
  (requires signing secret and "Allow external approvers"; see [connectors.md](connectors.md)).

## Run workflow

- Starts a live standard workflow as a sub-workflow; see
  [tasks-and-control-flow.md](tasks-and-control-flow.md#sub-workflows-run-workflow-action).
- Permission: `automation:workflows:run` (one doc page spells it `automation:workflow:run`;
  the IAM reference uses `automation:workflows:run`).

## Dynatrace app actions frequently used in workflows

| App | Action | Identifier |
|---|---|---|
| Site Reliability Guardian | Validate guardian | `dynatrace.site.reliability.guardian:validate-guardian-action` |
| Jira | Create issue | `dynatrace.jira:jira-create-issue` |
| Email | Send email | Not documented; result `requestId`, `clientRequestId` |

SRG validation result: `guardian_id`, `guardian_name`, `guardian_tags`, `execution_context`,
`validation_id`, `validation_url`, `validation_status` (`info`, `pass`, `warning`, `fail`,
`error`), `validation_summary`.

## Custom actions

Apps built with the Dynatrace App Toolkit can ship their own workflow actions (app function plus
action widget). Their identifiers follow `<app-id>:<action-name>`. Building them is out of scope
here; use the developer documentation and the `dynatrace-developer` skill if available.
