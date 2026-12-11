# Workflow concepts

## Glossary

| Term | Meaning |
|---|---|
| Workflow | A trigger plus a graph of tasks, run by AutomationEngine. |
| Trigger | What starts an execution. Exactly one per workflow (on demand, event-based, or schedule). Any live workflow can additionally be started via API. |
| Task | A node in the graph. Runs one action with an input, options, and conditions. Task names are the keys used in `result()` and `predecessors`. |
| Action | The implementation a task calls, identified as `<app-id>:<action-name>` (pattern `^[a-zA-Z_0-9.\-/\\]+:[a-zA-Z_0-9.\-/\\]+$`), e.g. `dynatrace.automations:run-javascript`. |
| Execution | One run of a workflow. Holds input, params, event context, and task executions. |
| Action execution | One invocation of an action (a looped task has several). |
| Actor | The user or service user whose permissions the tasks use. Defaults to the creator / last editor. |
| Owner | User or group that owns the workflow. Determines who can manage it. |
| Sample result | Saved result used for autocompletion when building expressions (max 10,000 characters when saved from a single-task run). |
| Sub-workflow | A live standard workflow called through the Run workflow action. |

## Workflow types

| | Simple | Standard |
|---|---|---|
| Tasks | Exactly 1 | Many |
| Conditions, task options, workflow result | No | Yes |
| Excluded actions | Run JavaScript, Run workflow, Approval request | — |
| Can be a sub-workflow | No | Yes |
| Logs | Metadata only | Full |
| Billing | No workflow hours (actions may still consume e.g. function calls, query usage) | Workflow hours for the lifetime of the workflow |
| IAM restriction | `automation:workflows:write WHERE automation:workflow-type = "SIMPLE"` | type `STANDARD` |

Converting simple → standard ("unlock full functionality", a UI operation; whether PATCHing `type`
via API is supported is not documented) is one-way. Editors whose policy only allows
`automation:workflow-type = "SIMPLE"` lose write access afterwards. To go back, create a new
simple workflow or restore an earlier version.

## States of a workflow definition

- **Draft only** — never deployed. Runs only manually from the editor (Run button). Draft runs
  are not listed in Executions and draft-only workflows do not consume workflow hours.
- **Live** — deployed version; triggers are active.
- **Live with draft** — a deployed version plus unsaved/undeployed edits. Triggers use the live version.
- **Deploy / Undeploy** — publish the draft as live, or take the workflow out of live mode.

## Workflow input and result

- Workflow `input` (defaults) ≤ 10 MB; merged with runtime input from API/Run workflow.
- Workflow `result`: an expression that must evaluate to a valid JSON object, ≤ 10 MB, otherwise
  the execution fails. Not available for simple workflows. Returned to parent workflows via Run workflow.

## Billing model (explanation only)

- Unit: workflow hours — hours a standard workflow exists since creation (regardless of runs).
- Simple and draft-only workflows consume no workflow hours.
- Each task execution triggers Standard Function Calls; DQL tasks consume query usage.
- Dynatrace Intelligence actions are billed separately (DPS with AI Units capability required).
- Consumption DQL (documented):

```dql
fetch dt.system.events, scanLimitGBytes: -1
| filter event.kind == "BILLING_USAGE_EVENT"
| filter event.type == "Automation Workflow"
| summarize takeAny(event.id), by:{timestamp=bin(timestamp, 1d),event.id}
| summarize WorkflowHours=count(), by:{timestamp}
| sort timestamp ASC
```

For tenant cost analysis use the `dt-platform-costs` skill.

## Lifecycle management

- Delete moves to trash for 30 days; restore as live (`isDeployed`) or draft-only; permanent
  delete is irreversible; a trashed workflow ID cannot be reused.
- Version history keeps previous versions; restore creates a new version.
- Download workflow = JSON with connections and users; Download template = YAML with connections
  cleared and app dependency metadata. Upload offers Replace or Keep both.
- Notifications: edits by others, failures after a first success (throttled).
