---
name: dt-workflows
description: >-
  Design, review, and troubleshoot Dynatrace Workflows (AutomationEngine). USE FOR: workflow
  JSON, template, or API payload; problem, Davis event, event (DQL matcher), cron, fixed-time,
  interval triggers; scheduling rules and business calendars; task conditions
  (OK/SUCCESS/NOK/ERROR/ANY), withItems loops, retry, timeout, waitBefore; Jinja such as
  event(), result(), execution(); run-javascript with the Dynatrace SDK; execute-dql-query;
  http-function; approvals; Run workflow sub-workflows; Slack, Teams, Email, Jira, ServiceNow,
  PagerDuty, Kubernetes connector tasks; Dynatrace Intelligence agent actions; actor, service
  user, and IAM permissions; failed or throttled executions, "Undefined variables", 403;
  /platform/automation/v1 API; Monaco or Terraform workflows. DO NOT USE FOR: standalone DQL
  (dynatrace-dql, dt-dql-essentials), AppEngine JS outside workflows (dt-js-runtime), dtctl
  usage (dtctl), alerting profiles (dt-alerting), problem root-cause analysis (dt-obs-problems),
  workflow costs (dt-platform-costs).
---

# Dynatrace Workflows (AutomationEngine)

Produce correct, deployable-by-the-user Dynatrace workflow designs and definitions: the right
workflow type, trigger, task graph, action identifiers, Jinja expressions, JavaScript, DQL,
connections, and permissions — with every claim traceable to documented behavior. The skill
writes and reviews definitions; it never deploys, runs, updates, or deletes live workflows unless
the user explicitly authorizes that specific action.

## When to Use

- Build or modify a workflow (UI steps, exported JSON, API payload, template YAML, Monaco, Terraform).
- Choose and configure a trigger: on demand, problem, Davis event, event (events, bizevents,
  security.events, dt.system.events), fixed time, interval, cron, once, scheduling rules, calendars.
- Wire tasks: predecessors, state conditions, custom conditions, loops, retries, timeouts, wait.
- Write Jinja expressions, Run JavaScript code, DQL query tasks, HTTP requests, approvals, sub-workflows.
- Configure connector or Dynatrace Intelligence tasks and their connections/permissions.
- Diagnose failed, skipped, throttled, or never-triggered executions; review a workflow for security.
- Call the Automation API (`/platform/automation/v1`) or manage workflows as code.

## When Not to Use

- Pure DQL authoring or optimization not tied to a workflow — use `dynatrace-dql` / `dt-dql-essentials`.
- AppEngine app functions or JS runtime questions outside workflows — use `dt-js-runtime`.
- Operating a tenant through the dtctl CLI — use `dtctl`.
- Root-cause analysis of a Davis problem itself — use `dt-obs-problems`.
- Billing analysis of workflow hours — use `dt-platform-costs` (this skill only explains the model).

## Inputs

| Input | Required | Notes |
|---|---|---|
| Goal / use case | Yes | What should happen, for whom, how often. |
| Trigger source | Ask if unclear | Problem, event, schedule, on demand, API, other workflow. |
| Target output format | No | Default: UI steps + API-style JSON. Alternatives: export JSON, template YAML, Monaco, Terraform. |
| Environment facts | No | Connection names, service user, owner, time zone. Use placeholders when unknown; never ask for secrets. |
| Existing workflow JSON / error text | For reviews and troubleshooting | Read it fully before changing anything. |

## Core decision procedure

Follow these 13 steps in order. Each step has a checkpoint; do not skip one silently.

1. **Classify the request** — new design, change, review, troubleshooting, API/as-code, or
   explanation. Checkpoint: state the classification in one line.
2. **Check authorization boundaries** — if the request involves deploying, running, updating,
   deleting, restoring, or cancelling a live workflow, stop and get explicit user confirmation
   for that exact action. Producing JSON is fine; calling the API is not, without approval.
   Even "deploy it now" gets a one-line confirmation naming the endpoint, target, and effect
   (e.g. triggers go live). If no credentials are available, hand over the exact command reading
   the token from an environment variable — never ask the user for a token.
3. **Pick the workflow type** — simple (one task, no conditions/options/result, no workflow
   hours; excludes Run JavaScript, Run workflow, Approval request; cannot be a sub-workflow) or
   standard. See [references/concepts.md](references/concepts.md). Checkpoint: name the type and why.
4. **Pick exactly one trigger** — see [references/triggers.md](references/triggers.md) and
   [references/scheduling.md](references/scheduling.md). Prefer problem trigger over event
   trigger for Davis problems (deduplicated across lifecycle). For schedules always set an IANA
   `timezone`. Checkpoint: trigger JSON shape matches the documented schema.
5. **Identify the actor and permissions** — tasks run with the actor's permissions; event
   triggers only see events the actor can read. Recommend a service user actor for production.
   List the needed IAM permissions from
   [references/security-and-permissions.md](references/security-and-permissions.md).
6. **Design the task graph** — name tasks in snake_case, set `predecessors`, state conditions
   (`OK`, `SUCCESS`, `NOK`, `ERROR`, `ANY`), custom conditions, `else` (`SKIP`/`STOP`). A task can
   only reference results of its direct predecessors. See
   [references/tasks-and-control-flow.md](references/tasks-and-control-flow.md).
7. **Choose actions with documented identifiers only** — see
   [references/default-actions.md](references/default-actions.md),
   [references/connectors.md](references/connectors.md),
   [references/intelligence-actions.md](references/intelligence-actions.md). If an identifier or
   input key is not documented, say so and tell the user to copy it from a UI-built task or an
   exported workflow. Never invent one.
8. **Write expressions** — Jinja `{{ }}` in any action input except Run JavaScript. Use
   `event()['dotted.key']` bracket access, `result('task')`, `execution()`, `environment()`.
   See [references/jinja-expressions.md](references/jinja-expressions.md).
9. **Write code and queries** — Run JavaScript per
   [references/javascript-and-sdk.md](references/javascript-and-sdk.md) (no secrets in code,
   relative `/platform/...` fetch for Dynatrace APIs, external hosts need an allowlist entry).
   DQL per [references/dql-in-workflows.md](references/dql-in-workflows.md).
10. **Set operational options** — retry, timeout (default 3600 s, max 7 days), waitBefore (max
    86400 s), loop concurrency, `hourlyExecutionLimit`, workflow `result`. Check
    [references/limits.md](references/limits.md).
11. **Secure it** — secrets only in connections or the credential vault; least-privilege
    actor; private by default; group ownership for shared workflows. Checkpoint: no token,
    password, webhook secret, or tenant-specific secret appears in the output.
12. **Produce the artifact** — in the requested format
    ([references/workflow-definition-schema.md](references/workflow-definition-schema.md),
    [references/automation-api.md](references/automation-api.md),
    [references/configuration-as-code.md](references/configuration-as-code.md)). Use
    placeholders like `<ENVIRONMENT_ID>`, `<SLACK_CONNECTION_ID>`, `<SERVICE_USER_ID>`.
    When producing API JSON, set `"isDeployed": false` unless the user asked to deploy (the
    create endpoint defaults to deployed).
13. **Validate and hand over** — run the checklist below, state what is documented vs your
    engineering recommendation vs undocumented, and give the user safe test steps
    (draft run, Run single task, Executions view). State plainly that nothing was runtime-tested.

## Key facts the model usually gets wrong

| Topic | Correct behavior |
|---|---|
| Trigger count | Exactly one trigger per workflow. Any live workflow can also be run via API regardless of trigger. |
| Draft vs live | Triggers fire only for live (deployed) workflows. Draft runs are manual only and do not appear in the Executions list. |
| Condition default | UI default is "success or skipped" = `OK`; `SUCCESS` excludes skipped. `else` UI default is stop. |
| Result access | `result("task_name")` works only for direct predecessors; otherwise "Undefined variables". |
| Loops | `withItems: "item in <list or expression>"`, access `{{ _.item }}`; result is always a list; concurrency default 1. |
| Jinja in JavaScript | Not evaluated in Run JavaScript; use `@dynatrace-sdk/automation-utils` (`execution()`, `result()`, `actionExecution()`). |
| Dotted event keys | `{{ event()['event.id'] }}` — not `event().event.id`. |
| Triggering event in Grail | Event may not be queryable yet; use `waitBefore` 30–45 s or pass `{{ event() | to_json }}` into a DQL `data json:` command. |
| Action runtime | Single action invocation limit 120 s (cannot be raised); task timeout covers retries/loops. |
| Cron | 5-field Debian cron only; no Quartz seconds field, no `?`. |
| Event trigger dedup | Generic event trigger has no deduplication; problem/Davis event triggers fire once per lifecycle phase. |
| Throttling | Event-triggered executions per workflow per hour are capped by `hourlyExecutionLimit` (default 1000; settable per workflow, documented maximum not stated); excess is throttled (`throttle.isLimitHit`). |
| API create | `isDeployed` defaults to true — the workflow goes live (and triggers fire) on creation. |

## Output contract

For a new or changed workflow, deliver, in this order:

1. One-paragraph design summary (type, trigger, actor, tasks).
2. Required permissions and connections (with placeholders).
3. The artifact (JSON/YAML/HCL) — valid syntax, documented identifiers only.
4. "Documented vs recommended vs undocumented" notes (short list).
5. Safe test plan (draft run, single-task run, expected task states).
6. A sentence that the definition was statically reviewed, not executed, unless the user ran it.

For troubleshooting, deliver: symptom → most likely cause → how to confirm (execution log,
task state, DQL on `dt.system.events`) → fix. Use
[references/execution-and-troubleshooting.md](references/execution-and-troubleshooting.md).

## Validation

- [ ] Exactly one trigger; schedule has `timezone`; cron has 5 fields.
- [ ] Every `predecessors` entry and `conditions.states` key names an existing task.
- [ ] Every `result('x')` references a direct predecessor.
- [ ] Every action identifier is documented or explicitly flagged as "copy from UI".
- [ ] Jinja is not used inside Run JavaScript scripts.
- [ ] No secrets; connections referenced by ID/placeholder; credential vault for HTTP auth.
- [ ] Actor has every permission the tasks need; trigger data permissions included.
- [ ] Limits respected (input/result ≤10 MB, action result ≤6 MB, runtime 120 s, wait ≤86400 s, timeout ≤7 days).
- [ ] JSON parses; `"isDeployed": false` unless deployment was requested.
- [ ] The answer distinguishes static review from runtime testing.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Event trigger used for problems → duplicate runs per update | Use the problem trigger (`davis-problem`) with `triggerOn` and `analysisReady`. |
| Workflow never fires | Not deployed, trigger inactive, actor lacks `storage:*:read` for the event type, matcher > 1,000 chars, or dt.system.events not from OpenPipeline. |
| `Undefined variables` | Referencing a non-predecessor task or a misspelled task name. |
| 403 in a task | Missing permission in Workflows authorization settings or actor's IAM policy. |
| External HTTP/JS call blocked | Add the host to Settings > General > External requests. |
| Approval request times out | 24 h limit; decline or timeout ends the task in Error. |
| Monaco breaks `{{ }}` | Escape as ``{{`{{`}}`` and ``{{`}}`}}`` in Monaco JSON templates. |
| Simple workflow needs JavaScript | Convert to standard (one-way) or create a new standard workflow. |
| Token pasted into script | Move it to the credential vault or a connection; never embed. |

## References

- [references/concepts.md](references/concepts.md) — glossary, types, states, live/draft, billing model
- [references/workflow-definition-schema.md](references/workflow-definition-schema.md) — JSON fields, export vs API vs template
- [references/triggers.md](references/triggers.md) — problem, Davis event, event triggers, matchers
- [references/scheduling.md](references/scheduling.md) — schedules, cron, rules, calendars, DST
- [references/tasks-and-control-flow.md](references/tasks-and-control-flow.md) — conditions, loops, retry, timeouts
- [references/default-actions.md](references/default-actions.md) — built-in actions and identifiers
- [references/jinja-expressions.md](references/jinja-expressions.md) — functions and filters
- [references/javascript-and-sdk.md](references/javascript-and-sdk.md) — Run JavaScript and SDK
- [references/dql-in-workflows.md](references/dql-in-workflows.md) — DQL tasks and trigger matchers
- [references/connectors.md](references/connectors.md) — connector catalog, setup, permissions
- [references/intelligence-actions.md](references/intelligence-actions.md) — generative/agentic AI actions
- [references/security-and-permissions.md](references/security-and-permissions.md) — IAM, actor, ownership
- [references/execution-and-troubleshooting.md](references/execution-and-troubleshooting.md) — states, monitoring, fixes
- [references/automation-api.md](references/automation-api.md) — REST endpoints and examples
- [references/configuration-as-code.md](references/configuration-as-code.md) — Monaco and Terraform
- [references/limits.md](references/limits.md) — all documented limits and contradictions
- [references/patterns-and-examples.md](references/patterns-and-examples.md) — verified example workflows

If a reference file is missing, list `references/` once, continue with what is available, and
tell the user which topic has reduced coverage. Do not guess the missing content.
