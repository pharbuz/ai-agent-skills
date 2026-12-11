# Workflows as code

Options: REST API ([automation-api.md](automation-api.md)), Monaco (Dynatrace Configuration as
Code CLI), Terraform (`dynatrace` provider), templates (YAML download/upload), and the `dtctl` CLI.
Never deploy to a live environment as part of authoring; hand the user the files and commands.

## Monaco

- Config type `automation` with `resource: workflow` (calendars and scheduling rules are also
  supported via the Automation API; their `resource` values are not shown in the retrieved docs —
  run `monaco download` and copy what it generates).
- Requires Monaco 2.6.0+ and platform auth (platform token or OAuth client) with
  `automation:workflows:read/write` (`automation:calendars:*`, `automation:rules:*` as needed).
  `automation:workflows:admin` on an OAuth client requires a policy granting it bound to the
  creating user's group first.
- **Escape Jinja**: Monaco templates use Go templating with the same `{{ }}`. In the workflow
  JSON template, `{{` becomes ``{{`{{`}}`` and `}}` becomes ``{{`}}`}}``. `monaco download`
  escapes automatically.

`config.yaml`:

```yaml
configs:
  - id: problem-notification-workflow
    config:
      name: Problem notification
      template: problem-notification.json
      parameters:
        slack_channel:
          type: value
          value: "<SLACK_CHANNEL>"
    type:
      automation:
        resource: workflow
```

`problem-notification.json` (excerpt; Monaco parameters use `{{ .name }}`, workflow Jinja is escaped):

```json
{
  "title": "{{ .name }}",
  "isDeployed": false,
  "tasks": {
    "notify": {
      "name": "notify",
      "action": "<SLACK_SEND_MESSAGE_ACTION_ID_FROM_EXPORT>",
      "input": {
        "channel": "{{ .slack_channel }}",
        "message": "Problem {{`{{`}} event()['display_id'] {{`}}`}} opened"
      },
      "position": { "x": 0, "y": 1 },
      "predecessors": []
    }
  }
}
```

The Slack action identifier and input keys are placeholders — take them from an export.
Monaco `reference` parameters can inject IDs of other configs (documented example: a guardian ID
via `configType: app:dynatrace.site.reliability.guardian:guardians`, `property: id`).

## Terraform

Resource `dynatrace_automation_workflow` (SaaS only). Auth via `DT_CLIENT_ID`,
`DT_CLIENT_SECRET`, `DT_ACCOUNT_ID` (OAuth client with `automation:workflows:read`, `:write`;
`:admin` to manage all workflows). Excluded from the export utility by default. Related:
`dynatrace_automation_business_calendar`, `dynatrace_automation_scheduling_rule`.

```hcl
resource "dynatrace_automation_workflow" "error_digest" {
  title       = "Daily error digest"
  is_deployed = false # provider default is true (goes live on apply)
  description = "Counts error logs every weekday morning"
  actor       = "<SERVICE_USER_ID>"
  owner       = "<OWNER_USER_OR_GROUP_ID>"
  private     = false

  tasks {
    task {
      name   = "count_errors"
      action = "dynatrace.automations:execute-dql-query"
      active = true
      input = jsonencode({
        query = "fetch logs, from:now()-24h | filter loglevel == \"ERROR\" | summarize errors = count()"
      })
      timeout = 3600
      retry {
        count = 2
        delay = 30
        failed_loop_iterations_only = true
      }
      position {
        x = 0
        y = 1
      }
    }
  }

  trigger {
    schedule {
      active    = true
      time_zone = "Europe/Vienna"
      trigger {
        cron = "0 7 * * 1-5"
      }
    }
  }
}
```

Provider configuration (environment URL and auth variables) follows the provider's own setup
docs; only the OAuth variables above are stated on the resource page. Field names follow the provider schema (`tasks.task`, `retry.failed_loop_iterations_only`,
`trigger.schedule.trigger.cron`, `time_zone`, `private`). Statically written against the
provider docs; run `terraform validate` / `plan` before any `apply`. Notes:

- Provider docs state `is_deployed` defaults to true and schedule `active` defaults to false.
- Provider defaults differ from the UI (retry count 1, delay 1, task timeout 15 min) — set them explicitly.
- `owner` can only be changed when the workflow is public (`private = false`).
- Conditions: `conditions { states = { count_errors = "SUCCESS" } custom = "..." else = "SKIP" }`.
  The provider docs list state values `SUCCESS`, `ERROR`, `ANY`, `OK` — `NOK` is not listed there.
- Schedule `time_zone` falls back to the Dynatrace server location when unset — always set it.

Business calendar (`dynatrace_automation_business_calendar`): `title` (required), `week_days`
(1–7), `week_start`, `valid_from`, `valid_to`, `holidays { holiday { date, title } }`.
Scheduling rule (`dynatrace_automation_scheduling_rule`): `title`, `business_calendar`, and one
of `recurrence { frequency, datestart, interval, weekdays, workdays, days_in_month, months, weeks, days_in_year, easter }`,
`fixed_offset { rule, offset }`, `relative_offset { source_rule, target_rule, direction }`,
`grouping { combine, intersect, subtract }`.

## Templates

- Download template → YAML without connections, actor, owner, ID; inputs describe required
  connections. Upload → choose connections. Good for sharing across tenants.
- Download workflow → JSON including connection and user IDs (tenant-specific). Upload offers
  Replace or Keep both.

## Promotion workflow (recommendation)

1. Author in a non-production tenant as draft; test with read-only tasks.
2. Export / `monaco download`; parameterize tenant-specific IDs (connections, service users,
   calendars) per environment.
3. Review in a pull request (no secrets; escaped Jinja; explicit retry/timeout).
4. Deploy with the pipeline using a service-account OAuth client — only after approval.
