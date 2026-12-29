# Permissions and security

Which scopes an app needs, how they combine with user permissions, how to check and explain missing permissions, and how to keep an app safe: CSP, secrets, untrusted input, dependencies and personal data.

## Contents

- [Permission model](#permission-model)
- [Declare scopes](#declare-scopes)
- [Find the scope for a task](#find-the-scope-for-a-task)
- [Check user permissions](#check-user-permissions)
- [Handle missing permissions in the UI](#handle-missing-permissions-in-the-ui)
- [Content Security Policy](#content-security-policy)
- [Secrets](#secrets)
- [Untrusted input](#untrusted-input)
- [Dependencies](#dependencies)
- [Privacy](#privacy)
- [Common mistakes](#common-mistakes)
- [Sources](#sources)

## Permission model

Effective access = scopes in `app.config.json` ∩ permissions of the current user.

- The app never has more rights than the user. There is no app-level service account in the UI or in app functions.
- A user with every permission still gets 403 if the app does not declare the scope.
- In `dt-app dev`, your own permissions apply. An app that works for you as an administrator can fail for everyone else. Test with a restricted user.
- In a workflow, the permissions of the workflow's actor apply.
- Permissions are named `<service>:<resource>:<action>`. Administrators grant them through IAM policies, often with conditions such as `ALLOW storage:logs:read WHERE storage:bucket-name = "default_logs"`.

Grail filters instead of failing. A query over records that the user may not read can return fewer rows or none, without an error. Do not interpret an empty result as "nothing exists".

## Declare scopes

```json
{
  "environmentUrl": "https://abc12345.apps.dynatrace.com/",
  "app": {
    "id": "my.ref.app",
    "name": "Log explorer",
    "version": "0.0.1",
    "description": "Explores logs and saves user filters",
    "scopes": [
      { "name": "storage:logs:read", "comment": "Query logs shown in the main table" },
      { "name": "storage:buckets:read", "comment": "Required to read any Grail table" },
      { "name": "state:user-app-states:read", "comment": "Load the filters a user saved" },
      { "name": "state:user-app-states:write", "comment": "Save the filters of a user" }
    ]
  }
}
```

- `name` and `comment` are both required. Administrators read the comment before they install the app, so state the feature, not the API.
- Restart `dt-app dev` after a change. Redeploy for deployed apps.
- Request the minimum. Remove scopes when you remove a feature.
- Avoid `*:admin`, `*:delete` and `truncate` scopes unless the feature needs them.
- Permissions that you only check also have to be declared.

## Find the scope for a task

Each method in `sdk-api/<package>.md` and in the SDK type declarations states its "Required scope". Use that text as the source of truth. The full list is in the [IAM policy reference](https://docs.dynatrace.com/docs/shortlink/iam-policystatements).

### Grail data

Reading a table always needs its table scope **and** `storage:buckets:read`.

| Data | Table scope |
| --- | --- |
| `fetch logs` | `storage:logs:read` |
| `fetch events` | `storage:events:read` |
| `fetch bizevents` | `storage:bizevents:read` |
| `fetch spans` | `storage:spans:read` |
| `timeseries`, metrics | `storage:metrics:read` |
| `fetch dt.entity.*` (classic entities) | `storage:entities:read` |
| Smartscape nodes and edges | `storage:smartscape:read` |
| Tables `user.events` / `user.sessions` / `user.replays` | `storage:user.events:read` / `storage:user.sessions:read` / `storage:user.replays:read` |
| `fetch security.events` | `storage:security.events:read` |
| Table `application.snapshots` | `storage:application.snapshots:read` |
| `fetch dt.system.*` | `storage:system:read` (`dt.system.data_objects` needs none) |
| Lookup files | `storage:files:read` |
| Fields hidden by a fieldset (sensitive data) | additionally `storage:fieldsets:read` |

Queries that touch several tables, for example through `join` or `lookup`, need every table scope.

### Write and manage Grail

| Task | Scope |
| --- | --- |
| Ingest logs, metrics, events | `storage:logs:write`, `storage:metrics:write`, `storage:events:write` |
| Upload or delete lookup files | `storage:files:write`, `storage:files:delete` |
| Buckets: read, create or change, delete, empty | `storage:bucket-definitions:read`, `:write`, `:delete`, `:truncate` |
| Segments: read, write, share, delete | `storage:filter-segments:read`, `:write`, `:share`, `:delete` |
| Delete records | `storage:records:delete` |

`storage:buckets:read` reads data in buckets. `storage:bucket-definitions:read` reads the bucket configuration. They are not interchangeable.

### Platform services

| Task | Scope |
| --- | --- |
| Read, write, delete documents | `document:documents:read`, `:write`, `:delete` |
| Share with everybody in the environment | `document:environment-shares:read`, `:write`, `:claim`, `:delete` |
| Share with specific users or groups | `document:direct-shares:read`, `:write`, `:delete` |
| Trash | `document:trash.documents:read`, `:restore`, `:delete` |
| State shared by all users of the app | `state:app-states:read`, `:write`, `:delete` |
| State per user | `state:user-app-states:read`, `:write`, `:delete` |
| App settings, including connections | `app-settings:objects:read`, `:write`; `:admin` only for administration UI |
| Dynatrace settings | `settings:objects:read`, `:write`, `:admin`; `settings:schemas:read` |
| Credential vault | `credential-vault:entries:read`, `:write`, `:admin` |
| Workflows and executions | `automation:workflows:read`, `:write`, `:run`; `:admin` for other users' workflows |
| Scheduling rules, business calendars | `automation:rules:read`, `:write`; `automation:calendars:read`, `:write` |
| User and group names | `iam:users:read`, `iam:groups:read` |
| Act as a service user | `iam:service-users:use` |
| Own notifications of the user | `notification:self-notifications:read`, `:write` |
| Event notification configurations | `notification:notifications:read`, `:write` |
| Send email | `email:emails:send` |
| Dynatrace Intelligence analyzers | `davis:analyzers:read`, `davis:analyzers:execute`, plus the Grail scopes of the data |
| Davis CoPilot chat, DQL generation, DQL explanation, document search | `davis-copilot:conversations:execute`, `davis-copilot:nl2dql:execute`, `davis-copilot:dql2nl:execute`, `davis-copilot:document-search:execute` |
| SLOs | `slo:slos:read`, `slo:slos:write`, `slo:objective-templates:read` |
| Hub catalog | `hub:catalog:read` |
| List apps, call app functions from outside | `app-engine:apps:run` |
| Install, uninstall apps | `app-engine:apps:install`, `app-engine:apps:delete` |
| EdgeConnect | `app-engine:edge-connects:read`, `:write`, `:delete` |
| Classic environment API v2 | `environment-api:<resource>:<action>`, see `sdk-api/client-classic-environment-v2.md` |

A cell such as `state:app-states:read`, `:write` means `state:app-states:read` and `state:app-states:write`. Always write the full name in `app.config.json`.

## Check user permissions

Use `usePermissions` from `@dynatrace/strato-components/core`. It returns `{ isAllowed, isLoading, details }`, where `details` lists `{ permission, granted }`. It calls the effective-permissions endpoint, which needs one of the scopes `app-engine:apps:run`, `app-engine:functions:run` or `platform-management:effective-permissions:resolve`. Declare every permission that you check.

- `isAllowed` is also `false` when the check itself fails, and the hook exposes no error. So block the page only when `details` contains a `'false'`, and otherwise let the request decide.
- `'condition'` counts as allowed.
- Outside React, or with a context, call `effectivePermissionsClient` from `@dynatrace-sdk/client-platform-management-service` directly (below).

| `granted` (a string, not a boolean) | Meaning | UI |
| --- | --- | --- |
| `'true'` | Unconditional | Show the feature |
| `'false'` | Not granted | Block and explain |
| `'condition'` | Depends on a condition that your request did not resolve | Allow, then handle 403 or an empty result |

Resolve a condition by passing its context (fragment):

```ts
// ui/app/api/metric-permission.ts
import { effectivePermissionsClient } from '@dynatrace-sdk/client-platform-management-service';

const [permission] = await effectivePermissionsClient.resolveEffectivePermissions({
  body: {
    permissions: [
      {
        permission: 'storage:metrics:read',
        context: [{ key: 'storage:metric.key', value: 'dt.host.cpu.usage' }],
      },
    ],
  },
});
```

| Object type | Use instead |
| --- | --- |
| App settings per schema | `useEffectivePermissionsV2` with `context: { schemaId }` (an object, not an array) |
| Dynatrace settings | `settingsPermissionsClient.resolveEffectivePermissions` from `@dynatrace-sdk/client-settings`. The general endpoint always answers `'condition'` for `settings:*`. |

The check only improves the UI. The platform enforces permissions on each request, so always handle 403 too. Its body names the missing scopes in `error.details.missingScopes`.

## Handle missing permissions in the UI

| Situation | Pattern |
| --- | --- |
| No access to the core data or function | Full-page `EmptyState` with the `no-permission` preset |
| One action is not allowed | Keep the control visible but disabled. Explain in a tooltip and a modal with the same snippet. |
| Important optional permission missing | One `MessageContainer` with `variant="warning"`, without `onDismiss`, listing all missing permissions |
| Records hidden by a policy condition | Neutral empty state such as "No logs available." |

Never reveal that data exists but is hidden, and never mention policy conditions or boundaries. "No data", "no permission by policy" and "hidden by condition" must look the same for data.

```tsx
// ui/app/components/RequirePermissions.tsx
import React, { type ReactNode } from 'react';
import { EmptyState, SkeletonText } from '@dynatrace/strato-components/content';
import { usePermissions } from '@dynatrace/strato-components/core';

/** Pass a constant permission array defined outside the component. */
export const RequirePermissions = ({ permissions, children }: { permissions: string[]; children: ReactNode }) => {
  const { isLoading, details } = usePermissions(permissions);
  if (isLoading) return <SkeletonText lines={3} />;
  const missingPermissions = details.filter((d) => d.granted === 'false').map((d) => d.permission);
  if (missingPermissions.length === 0) return <>{children}</>;
  return <EmptyState preset={{ reason: 'no-permission', missingPermissions }} />;
};
```

The preset renders the standard title, the copyable list of missing permissions with environment and user details, and the Playground link. Do not rebuild it by hand. For denied single actions and optional permissions, see [ux-standards](ux-standards.md#missing-permissions).

## Content Security Policy

The platform blocks external resources by default. You can extend five directives in `app.csp`:

| Directive | Allowed values |
| --- | --- |
| `font-src` | `https://host`, `data:`, `sha*-*` hash |
| `img-src` | `https://host`, `data:`, `blob:`, `sha*-*` hash |
| `media-src` | `https://host`, `sha*-*` hash |
| `script-src` | `https://host`, `sha*-*` hash |
| `style-src` | `https://host`, `'unsafe-inline'`, `sha*-*` hash |

```json
{
  "environmentUrl": "https://abc12345.apps.dynatrace.com/",
  "app": {
    "id": "my.ref.app",
    "name": "Tickets",
    "version": "0.0.1",
    "description": "Shows tickets",
    "scopes": [],
    "csp": {
      "img-src": [{ "value": "https://images.example.com", "comment": "Product images in the ticket list" }]
    }
  }
}
```

- `https` only, no trailing slash. `value` and `comment` are required.
- `connect-src` is not configurable. Use an [app function](app-functions.md) for external data.
- `unsafe-eval` is forbidden in every directive.
- Prefer bundling fonts, images and libraries. An external script runs with the user's session, so avoid `script-src` exceptions.
- The dev server also sends CSP headers (`server.enableCSP`, default `true`). Leave it on, otherwise violations appear only after deployment.

## Secrets

- Store them in app settings (`"type": "secret"`) or the credential vault. The comparison and code are in [external-integrations](external-integrations.md#decisions).
- Read them only in app functions, and never return, log or put them into error messages.
- Use a separate secret per integration, with minimum rights, and rotate it. Reading it at runtime means rotation needs no redeployment.
- The scaffolded ESLint config includes `eslint-plugin-no-secrets` and a pattern for Dynatrace tokens. Do not disable them.
- Do not commit `settings/local-mock-data/secrets.json`. Add it to `.gitignore`.

## Untrusted input

Treat these as untrusted: form fields, URL and route parameters, intent payloads, function payloads, documents shared by other users, answers of external APIs, and Grail data itself. Log content is often written by attackers.

### DQL injection

DQL strings are built by concatenation, and the query API has no bind parameters. An unescaped value can end the literal and add commands such as another `fetch` or `lookup`.

```ts
// shared/dql.ts
/** Renders a value as a DQL string literal, including the quotes. */
export function dqlString(value: string): string {
  const escaped = value
    .replace(/\\/g, '\\\\')
    .replace(/"/g, '\\"')
    .replace(/\n/g, '\\n')
    .replace(/\r/g, '\\r')
    .replace(/\t/g, '\\t');
  return `"${escaped}"`;
}

/** Renders a field name. Backticks and backslashes are escaped. */
export function dqlField(name: string): string {
  return `\`${name.replace(/\\/g, '\\\\').replace(/`/g, '\\`')}\``;
}

export function dqlNumber(value: number): string {
  if (!Number.isFinite(value)) throw new Error('Expected a finite number');
  return String(value);
}

const SORT_FIELDS = { newest: 'timestamp desc', oldest: 'timestamp asc' } as const;

export function buildLogQuery(input: { service: string; text: string; sort: keyof typeof SORT_FIELDS; limit: number }) {
  if (!Object.hasOwn(SORT_FIELDS, input.sort)) throw new Error('Unknown sort order');
  return [
    'fetch logs',
    `| filter service.name == ${dqlString(input.service)}`,
    `| filter contains(content, ${dqlString(input.text)}, caseSensitive: false)`,
    `| sort ${SORT_FIELDS[input.sort]}`,
    `| limit ${dqlNumber(Math.min(input.limit, 1000))}`,
  ].join('\n');
}
```

| Value | Rule |
| --- | --- |
| String | `dqlString()`. Escape the backslash first, then quotes and control characters. |
| Number, duration, limit | Convert and check, never interpolate raw text |
| Field name | Prefer an allowlist. Otherwise `dqlField()`. |
| Command, sort order, function | Map from a fixed set of options |
| DPL pattern, whole query | Only if the feature is a query editor. The user then runs it with their own permissions. |
| Intent payload `dt.query` | Show it to the user before you run it |

Triple-quoted strings (`"""..."""`) are not a safe alternative, because the value can contain `"""`. For filters typed by users, prefer `FilterField` and its conversion to DQL. See [filters](filters.md).

### Other sinks

| Sink | Rule |
| --- | --- |
| HTML | Render through React. Avoid `dangerouslySetInnerHTML` and `innerHTML`. |
| Links | Accept only `https:` URLs from data. Block `javascript:`. |
| URLs in functions | Fixed or configured host. Encode parts with `encodeURIComponent` or `URLSearchParams`. |
| Code | No `eval`, no `new Function`, no function executor with user input |
| Workflow action input | Validate in the action and with `expressionValidation`. See [workflow-actions](workflow-actions.md#validate-input). |
| Intents | Check type and format of each property from `getIntent()`. Never perform a write directly on open. Ask first. |

An app function must validate its payload even if your UI already did, because every user of the app can call it directly.

## Dependencies

Third-party code in the bundle can use the whole session of the user.

- Add a package only if it saves real work. Strato, the SDKs and Web APIs cover most needs.
- Check maintainers, recent releases and security history before you add one.
- Commit `package-lock.json` and use `npm ci` in CI.
- Run `npm audit` and `npx dt-app analyze` in CI. `analyze` checks the app configuration, security issues and bundle statistics.
- Update regularly with `npx dt-app update` for Dynatrace packages, and Renovate for the rest.

## Privacy

Personal data (PII) is everything that relates to a person, directly or indirectly: names, email addresses, IP addresses, cookie and device identifiers, usage data, comments. Reading, displaying, forwarding and storing it all count as processing, even if the app never saves it.

| Principle | In an app |
| --- | --- |
| Minimize | Select only needed fields in DQL. Do not send personal data to third parties without need. Offer a setting to switch off sensitive data types. |
| Limit storage | Set an expiry on app state. Offer configurable retention. Do not copy Grail data into documents, because that bypasses the customer's retention settings. |
| Erase | Provide a way to delete the stored data of one person |
| Pseudonymize | Hashing or tokenization reduces risk, but the result is still personal data. Only irreversible anonymization or aggregation removes it from scope. |
| Logs | No personal data in `console.*`. Function logs are stored in the customer's Grail. |
| Self-monitoring | If you set `app.selfMonitoringAgent` for Real User Monitoring, configure masking first |

## Common mistakes

| Mistake | Prevention |
| --- | --- |
| Table scope without `storage:buckets:read` | Always declare both |
| Scope changed, still 403 | Restart the dev server or redeploy. Then check the user's policy. |
| `if (permission.granted)` | `granted` is a string. `'false'` is truthy. Compare with `=== 'false'`. |
| `'condition'` treated as denied | Let the request decide |
| Tested only as administrator | Test with a user that has only the documented permissions |
| Empty table shown as "Everything is fine" | Word it neutrally: "No logs available." |
| Permission check as the only protection | The check is for the UI. Validate and authorize in the request. |
| Secret returned by a function "for the UI" | Do the call in the function and return only the result |
| `app-settings:objects:admin` to read other users' connections | Secrets stay hidden with admin access. Ask the owner to share the connection. |
| User text in a DQL template string | `dqlString()` |
| URL taken from the payload | Read it from the stored connection |
| Outbound allowlist switched off | Add the single host |
| Policy not documented | List the required permissions in the README and Hub description so that administrators can grant them |

## Sources

- https://developer.dynatrace.com/develop/guides/security/ and its subpages
- https://developer.dynatrace.com/develop/guides/privacy/ and its subpages
- https://developer.dynatrace.com/develop/platform-services/core-concepts/authentication/
- https://developer.dynatrace.com/develop/platform-services/core-concepts/error-handling/
- https://developer.dynatrace.com/develop/platform-services/services/grail-service/
- https://docs.dynatrace.com/docs/shortlink/iam-policystatements
- Missing Permissions experience standard, `@dynatrace/dt-app-mcp` 0.5.1

Verified 2026-12-28 against dt-app 1.24.0, `@dynatrace-sdk/client-platform-management-service` 1.9.2, `@dynatrace-sdk/react-hooks` 1.15.4, `@dynatrace/strato-components` 3.20.0. Scope names come from the installed SDK types and the IAM policy reference.
