# Execution, monitoring, and troubleshooting

## Where to look

| Need | Where |
|---|---|
| Past runs of live workflows | Workflows > Executions (draft and simple-workflow runs are not listed) |
| Per-task input, result, log | Execution view > task > Input / Result / Log tabs; API `/executions/{id}/tasks/{task}/input|result|log` |
| Whole log | `GET /executions/{id}/log`, `GET /executions/{id}/all-event-logs` |
| Audit / system events | `fetch dt.system.events \| filter event.kind == "WORKFLOW_EVENT" and event.provider == "AUTOMATION_ENGINE"` |
| Schedule health | Workflow list filter `trigger__schedule__isFaulty`; skipped schedule acknowledgement |
| Throttling | `throttle.isLimitHit`, `throttle.limitEvents` on the workflow; reset via `POST /workflows/{id}/reset-throttles` |

Execution state is retained 30 days (implicit maximum execution duration).

## Controls

- **Re-run** an execution: reuses the original input, params, and event.
- **Cancel** execution: cancels sub-workflows recursively. **Cancel task**: the running iteration
  finishes, then the task is Cancelled.
- **Pause / resume** execution exist in the API (`/executions/{id}/pause`, `/resume`).
- These change live state — ask the user before doing any of them.

## Symptom → cause → fix

| Symptom | Likely causes | Confirm | Fix |
|---|---|---|---|
| Never triggers | Not deployed (draft); trigger `isActive` false; actor cannot read the event type; matcher wrong or > 1,000 chars; `dt.system.events` not via OpenPipeline; problem filters too narrow (severity, categories, tags, duration, maintenance) | Check state Live; run the matcher logic as DQL filter over the event table; check actor permissions | Deploy; fix permissions; broaden form fields, refine in custom filter |
| Triggers too often | Generic event trigger (no dedup); `triggerOnUpdateFields` too broad; `open-and-close` | Count executions per hour | Use problem trigger; tighten matcher; lower `hourlyExecutionLimit` |
| Throttled | > `hourlyExecutionLimit` (default 1,000) event executions per hour | `throttle` fields | Fix storm source; reset throttles after fixing |
| Task Error "Undefined variables" | `result()` of non-predecessor; misspelled key | Task input tab shows failing expression | Add predecessor; use `.get()` / `default` |
| "Error evaluating input" | Jinja syntax / filter error | Task log | Simplify expression; test in a single-task run |
| 403 / insufficient permissions | Missing IAM permission or Workflows authorization setting; connection not shared with actor | Task log | Add permission in both layers; share connection |
| Task timed out | Task timeout reached (default 3600 s) or 120 s action runtime exceeded | Task log / duration | Reduce work per invocation; loop; raise task timeout (not runtime) |
| Empty DQL result in event workflow | Triggering record not yet in Grail; wrong timeframe (default 2 h); timezone UTC | Re-run later returns data | `waitBefore` 30–45 s; explicit `from:`; use `event()` data |
| HTTP/JS external call fails | Host not in External requests; private network | Error message | Add host pattern; EdgeConnect-capable connector |
| Successor did not run | Condition `SUCCESS` but predecessor Skipped; `else: STOP` → Discarded | Task states | Use `OK`, or `else: SKIP` |
| Workflow result fails execution | `result` expression not a JSON object or > 10 MB | Execution error | Return a dict, trim size |
| Actor changed unexpectedly | Edit by another user reassigns actor | Workflow details | Service-user actor; admin mode edits |
| Approval task Error | Declined or 24 h timeout | Task log | Expected; handle with `NOK` branch |
| Sub-workflow Error | Target not live/standard, trashed, recursion, missing `automation:workflows:run` | Task log | Deploy target; permissions |
| Teams/Slack message not delivered | Retired O365 webhook, `logic.azure.com` URL, missing Slack scopes, bot not in private channel | Task log | See [connectors.md](connectors.md) |
| Email 403 | `email:emails:send` missing or trial environment | Task log | Grant permission |

## Safe diagnostic steps to propose

1. Read the failing task's input and log (no state change).
2. Reproduce the expression or query in a draft copy with a single-task run on read-only tasks.
3. Query `dt.system.events` for the workflow's events.
4. Only with explicit user approval: re-run, cancel, reset throttles, deploy fixes.
