# Security and permissions

Two layers apply to every workflow:

1. **User / actor IAM policies** — what the person or service user may do.
2. **Workflows authorization settings** (Workflows > Settings > Authorization settings) — which
   permissions the Workflows app may use on the actor's behalf (primary permissions; secondary
   permissions for non-service-user actors, e.g. `credential-vault:entries:read`). A permission
   missing in either layer produces 403 / insufficient-permission errors.

## Role-style permission sets (documented)

| Role | Permissions |
|---|---|
| Workflow user (view, monitor) | `app-engine:apps:run`, `automation:workflows:read`, `storage:system:read` (optionally `WHERE storage:event.provider = "AUTOMATION_ENGINE"` and `storage:table-name = "dt.system.events"`) |
| Workflow writer | user + `app-engine:functions:run`, `automation:workflows:run`, `automation:workflows:write` |
| Workflow admin | writer + `automation:workflows:admin` (enables Workflow admin mode: manage all workflows) |
| Simple workflows only | `automation:workflows:write WHERE automation:workflow-type = "SIMPLE"` |
| Calendars / rules | `automation:calendars:read/write`, `automation:rules:read/write` |
| Webhook handlers | `automation:webhookhandlers:read/write` |

Other permissions commonly needed by tasks: `storage:logs:read`, `storage:events:read`,
`storage:bizevents:read`, `storage:security.events:read`, `storage:buckets:read`,
`storage:entities:read`, `storage:smartscape:read`, `storage:filter-segments:read`,
`storage:files:write`, `credential-vault:entries:read`, `settings:objects:read/write`,
`app-settings:objects:read`, `state:app-states:*`, `email:emails:send`,
`notification:notifications:read/write`, `document:documents:read`, `hub:catalog:read`,
`iam:service-users:use`. Grant only what the tasks use.

Example policy for a workflow writer (adapt; placeholders only):

```text
ALLOW app-engine:apps:run, app-engine:functions:run;
ALLOW automation:workflows:read, automation:workflows:write, automation:workflows:run;
ALLOW storage:system:read WHERE storage:table-name = "dt.system.events";
```

## Actor

- Tasks execute with the actor's permissions; event triggers only match events the actor can read.
- Default actor: creator, then whoever last updated the workflow. Updating a workflow sets the
  actor to the updater **unless** the update is done in admin mode or the actor is a service user.
  This is a frequent cause of "it worked until someone edited it".
- Recommended for production: a dedicated **service user** actor with least privilege. To assign
  or keep a service user as actor, editors need:

```text
ALLOW iam:service-users:use WHERE iam:service-user-email IN ("<SERVICE_USER_1_EMAIL>", "<SERVICE_USER_2_EMAIL>");
```

- Running a single task requires write permission, access to the workflow, and being the actor
  or having `iam:service-users:use` for the actor.

### Minimum actor permissions (worked example: query logs + send email)

Actor (service user) policy — what the tasks need:

```text
ALLOW storage:logs:read, storage:buckets:read;
ALLOW email:emails:send;
```

Plus the same permissions enabled in Workflows authorization settings. Editors who assign this
actor need `iam:service-users:use` for it. Whether the actor itself also needs
`app-engine:functions:run` is not stated in the docs — if tasks fail with 403, check it first.

## Ownership and visibility

- Owner: user or group (`ownerType` `USER` | `GROUP`). Private by default (`isPrivate: true`):
  only the owner (and admins) can see it. Public workflows are visible to users with
  `automation:workflows:*` permissions.
- Prefer group ownership for team workflows so access survives people leaving.
- Access to run is evaluated at execution start.

## Secrets

| Do | Never |
|---|---|
| Store third-party credentials in **connections** (connectors) | Put tokens in task inputs, headers, scripts, workflow input, or Jinja |
| Use the **credential vault** for HTTP Request auth and Run JavaScript | Return or log secrets from scripts |
| Restrict credential scope (AppEngine) and owner access | Share connections with "Anyone in your environment — Can edit" by default |
| Use platform tokens / OAuth clients with minimal scopes for API and as-code | Commit tokens to Monaco/Terraform repos |

HTTP header values and inputs are visible in the execution monitor to everyone with workflow
access. Sample results and logs are visible too.

## Outbound access

- Every external host must be allowed in Settings > General > External requests.
- Approval requests to external approvers require Settings > General > Workflow approval
  requests > Allow external approvers.

## Review checklist

- [ ] Actor is a service user with least privilege; `iam:service-users:use` restricted by email.
- [ ] Owner is a group; workflow private unless sharing is needed.
- [ ] No secrets anywhere in the definition; credentials via connections/vault.
- [ ] Destructive actions (delete, terminate, scale, merge) gated by conditions and/or approval.
- [ ] Event trigger matcher is precise; `hourlyExecutionLimit` set deliberately.
- [ ] External hosts allowlisted individually, not with broad wildcards.
