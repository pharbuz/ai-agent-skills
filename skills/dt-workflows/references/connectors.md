# Connectors

Connectors are Hub apps whose actions appear in the task action picker. Most need a
**connection** (Settings > Connections > connector) holding the third-party credentials, so
workflows never contain secrets. Action identifiers and JSON input keys are mostly **not
documented**: build the task in the UI, then copy from the export. UI labels below are documented.

## Common setup checklist

1. Install the connector app from Hub (`app-engine:apps:install`).
2. Add the target host to Settings > General > External requests (host pattern).
3. Optionally deploy EdgeConnect for private networks (documented for Jira, Kubernetes, Red Hat Ansible).
4. Grant Workflows the permissions in **Workflows > Settings > Authorization settings** (table below).
5. Create the connection; share it with the actor (user, group, or service user) as **Can view** at least.
6. Reference the connection in the task (connection ID; Jinja `connection('<schema>', '<name>')` resolves by name).

## Connection access control

| Permission | Allows |
|---|---|
| `app-settings:objects:read` | Use/view connections shared with you |
| `app-settings:objects:write` | Create connections, edit own/shared-with-edit |
| `app-settings:objects:admin` | Connection administrator: view/edit all connections |

Connections are private to the owner by default (older ones stay environment-shared). Changing
any field requires re-entering the secret. Owner cannot be changed. Share with a service user
when the workflow actor is a service user.

## Catalog

| Connector | Documented actions (UI) | Extra Workflows permissions | Connection schema (where documented) |
|---|---|---|---|
| Email (Dynatrace app) | Send email (To/Cc/Bcc ≤ 10 each, Subject, Message in Markdown, ≤ 256 KiB; from `no-reply@apps.dynatrace.com`; not in trial environments) | `email:emails:send` | — |
| Slack | Send message (`messageFormat`: `slack_format` \| `dynatrace_markdown`; channel, reactions, `appendToThread`, `replyBroadcast`, attachment csv/json/markdown/text/xml/yaml); Request approval | `app-settings:objects:read/write`, `state:app-states:read/write/delete` | `app:dynatrace.slack:connection` |
| Microsoft Teams | Send message (Power Automate webhook; `messageFormat`: `msteams_format` \| `dynatrace_markdown`; Adaptive Card JSON; templates for problem/security triggers) | — documented: allow `*.api.powerplatform.com` (example) in External requests | — |
| Microsoft 365 | Send email via Graph (`Mail.Send`, app access policy recommended, client secret) | `app-settings:objects:read` | `dynatrace.microsoft365.connector:connection` |
| Microsoft Entra ID | Get groups (`$select` must include `id`, `displayName`; imports Ownership teams) | `app-settings:objects:read` | `dynatrace.azure.connector:microsoft-entra-identity-developer-connection` |
| Jira | Create, transition, comment on, assign issues (`dynatrace.jira:jira-create-issue`) | `app-settings:objects:read` | `dynatrace.jira:connection` |
| Jira Service Management | Send alert (Message, Priority P1–P5, State CREATE/UPDATE/ACKNOWLEDGE/CLOSE, Alias, Tags, Responders) | — | `dynatrace.jsm:connection` |
| ServiceNow | ITSM: Comment on incident, Create vulnerability item, Create comment, Create incident, Create record, Get groups, Resolve incident, Search, Search incidents, Update record. ITOM: Send ITOM event | `app-settings:objects:read` | `dynatrace.servicenow:connection`, `dynatrace.servicenow:itom-event.connection` |
| PagerDuty | Send event (Events API: `trigger`/`acknowledge`/`resolve`, dedup key), Create incident, List on-calls/escalation policies/priorities/services/users | `app-settings:objects:read`, `state:app-states:read/write/delete` | `dynatrace.pagerduty:connection`, `dynatrace.pagerduty:events-connection` |
| GitHub | Get content, Create or replace file, Delete file, Create/Get/List/Merge pull request, Create/Update issue, Create comment, Trigger workflow run, Get latest workflow run, Assign issue to Copilot | (token permissions per action) | — |
| GitLab | Create/Get/Update/Delete file, Create/Get/List/Merge/Update merge request, Create MR note, Create/Edit/List issues, Get pipeline status, Trigger pipeline | — | — |
| Jenkins | Trigger builds, query build status | `app-settings:objects:read` | — |
| Kubernetes | Apply configurations, Delete resources, Get logs, Get/List/Patch resource, Rollout restart resource, Wait (Restart deployment **deprecated**) | `app-settings:objects:read`, `state:app-states:read/write` | `dynatrace.kubernetes.connector:connection` (requires EdgeConnect in cluster) |
| AWS | EC2, S3, SSM, Lambda, IAM, Auto Scaling, EventBridge actions | `hyperscaler-authentication:aws:authenticate`, `settings:objects:read` | IAM role trust; legacy connections deprecated 2026-03-31 → migrate to enhanced schema |
| Microsoft Azure | Compute (VMs, scale sets, disks, snapshots), network, resources/deployments/tags, locks, storage, role assignments | `hyperscaler-authentication:azure:authenticate`, `settings:objects:read` | Federated identity app registration |
| Red Hat Ansible | Launch job template (TemplateId, ExtraVars), List job status, Relaunch job | `app-settings:objects:read`, `state:app-states:read/write/delete` | — |
| Snowflake | Execute statement; Store statement result in Grail (bizevents need `storage:buckets:read`, `storage:events:write`; lookup tables need `storage:files:write`) | — | `dynatrace.snowflake.connector:connection` |
| Text Processing | Set/Get JSON value, Set/Get YAML value (path ≤ 4,000 chars / 100 segments; JSON depth 1,000, YAML 500) | — | — |
| Ownership | Get owners (from Smartscape ownership), Import teams | — | — |
| Site Reliability Guardian | Validate guardian (`dynatrace.site.reliability.guardian:validate-guardian-action`) | Many `storage:*:read`, `davis:analyzers:execute`, etc. | — |
| Synthetic for Workflows | Run synthetic monitors on demand (`synthetic_for_workflows`) | `environment:roles:manage-settings`, `storage:buckets:read`, `storage:events:read` | — |

## Connector-specific traps

- **Slack**: needed bot scopes — `chat:write`, `channels:read`, `groups:read`, optional
  `chat:write.public`, `channels:join`, `files:write`/`files:read`, `reactions:write`. After
  scope changes reinstall the Slack app and update the token. In-Slack approval buttons need the
  signing secret, "Accept external approvals", the generated webhook URL as Interactivity
  Request URL, and Settings > General > Workflow approval requests > Allow external approvers;
  otherwise Slack shows an approval link.
- **Teams**: Office 365 incoming webhooks are retired → use Power Automate "Send webhook alerts
  to a channel". Webhook URLs containing `logic.azure.com` must be updated. Teams Adaptive Card
  templating (`$data`, `${}`) is not supported — use Jinja loops instead. Send test message does
  not resolve expressions.
- **Email**: no HTML, no images; send objects as `{{ result('t') | to_json }}`; 403 = missing
  `email:emails:send` or trial environment.
- **PagerDuty** Send event UI fields: Summary, Severity (`critical`/`error`/`warning`/`info`), Event
  action (`trigger`/`acknowledge`/`resolve`), Deduplication key, Source, Class, Client, Links,
  Timestamp; JSON keys: copy from export. Use the same dedup key (e.g. `{{ environment()['id'] }}: {{ event()['display_id'] }}`)
  for trigger and resolve so a problem-close run resolves the same alert.
- **JSM**: Alias groups repeated events with the same alias and state.
- **ServiceNow ITOM**: event URL includes `source=dynatrace&sys_id=...`; severity 0–4; time
  format `YYYY-MM-DD HH:MM:SS` (UTC).
- **Kubernetes / AWS / Azure**: follow least privilege (separate roles per use case, separate
  EdgeConnects, minimal ClusterRole), prefer group ownership for shared workflows.
