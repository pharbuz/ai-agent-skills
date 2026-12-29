# Platform services and SDKs

Which Dynatrace platform services exist, which SDK package to use for each, and the rules they share: authentication, versions, errors, filtering, pagination, and locking. Also covers calling the platform from outside, notifications, units, and the small runtime helper packages.

## Contents

- Choosing: [Selection rules](#selection-rules), [Services and client packages](#services-and-client-packages), [Utility packages](#utility-packages), [React hooks](#react-hooks)
- Shared rules: [Authentication](#authentication), [API versions](#api-versions), [Error handling](#error-handling), [Filtering and sorting](#filtering-and-sorting), [Pagination](#pagination), [Optimistic locking](#optimistic-locking)
- Tasks: [Check permissions](#check-permissions-and-environment-details), [Classic APIs](#classic-apis), [Call from outside](#call-platform-apis-from-outside), [Notifications](#notifications)
- Helpers: [Units and formatting](#units-and-formatting), [App, user, and environment context](#app-user-and-environment-context)

## Selection rules

1. In React components, use a hook from `@dynatrace-sdk/react-hooks` if one exists.
2. Otherwise use the client package of the service. Clients work in the UI, app functions, workflow actions, and ad-hoc functions.
3. Use raw `fetch('/platform/...')` only for services without an SDK. Relative URLs are authenticated for you.
4. Prefer Grail and platform services over classic environment APIs.

Install only the packages that you import. Every SDK call needs its scope in `app.config.json`; the reference of each client method names it. See [permissions-and-security.md](permissions-and-security.md).

## Services and client packages

All packages use the `@dynatrace-sdk/` prefix. **Version** is the newest one in the official changelogs on 2026-12-28. A number in parentheses is the newest version that npm offered on that day, and the one this skill was type-checked against; the higher version may not be installable yet (`npm view <package> version` tells you).

| Service | Package | Version | Main clients |
| --- | --- | --- | --- |
| Grail query | `client-query` | 1.30 (1.29) | `queryExecutionClient`, `queryAssistanceClient`; see [dql-in-apps.md](dql-in-apps.md) |
| Grail buckets | `client-bucket-management` | 4.0 (3.8) | `bucketDefinitionsClient` |
| Grail filter segments | `client-filter-segment-management` | 2.0 | `filterSegmentsClient` |
| Grail resource store | `client-resource-store` | 2.0 | `lookupDataClient` |
| Dynatrace Intelligence analyzers | `client-davis-analyzers` | 1.13 | `analyzersClient` |
| App and user state | `client-state` | 1.11 | `stateClient` |
| Documents | `client-document` | 1.36 (1.35) | `documentsClient`, `directSharesClient`, `environmentSharesClient`, `documentLockingClient`, `favoritesClient`, `trashClient` |
| App settings | `client-app-settings-v2` | 1.4 (1.3) | `appSettingsObjectsClient` |
| App settings v1, **Deprecated** | `client-app-settings` | 1.10 | Use `client-app-settings-v2` |
| Dynatrace settings | `client-settings` | 2.3 (2.0) | `settingsObjectsClient`, `settingsSchemasClient`, `settingsPermissionsClient`, `settingsHistoryClient` |
| Automation (workflows) | `client-automation` | 12.1 (8.10) | `workflowsClient`, `executionsClient`, `actionExecutionsClient`, `schedulesClient`, `businessCalendarsClient` |
| Notifications | `client-notification-v2` | 3.0 (2.5) | `eventNotificationsClient`, `resourceNotificationsClient` |
| Notifications v1, **Deprecated**, sunset 31 Dec 2026 | `client-notification` | 3.0 (2.7) | Use `client-notification-v2` |
| Platform management | `client-platform-management-service` | 1.9 | `effectivePermissionsClient`, `environmentInformationClient`, `environmentSettingsClient`, `licenseInformationClient` |
| Identity and access | `client-iam` | 1.1 | `usersAndGroupsClient` |
| App registry | `client-app-engine-registry` | 5.1 | `appEngineRegistryAppsClient`, `appEngineRegistryActionsClient` |
| EdgeConnect | `client-app-engine-edge-connect` | 1.7 | `edgeConnectClient`; see [external-integrations.md](external-integrations.md) |
| Hub catalog | `client-hub` | 2.1 | `appsClient`, `extensionsClient`, `categoriesClient`, `technologiesClient` |
| Extensions 2.0 | `client-extensions-v2` | 3.8 (3.6) | `extensionsClient`, `schemasClient`, `discoveryClient` |
| Credential vault | `client-credential-vault` | 1.2 (1.1) | `credentialVaultEntriesClient` |
| Service-level objectives | `client-service-level-objectives` | 1.1 | `serviceLevelObjectivesClient`, `serviceLevelObjectivesEvaluationClient`, `objectiveTemplatesClient` |
| Synthetic | `client-synthetic` | 5.0 (4.0) | `syntheticMonitorsClient`, `syntheticLocationsClient`, and others |
| Fleet management | `client-fleet-management` | 1.1 | See [sdk-api/client-fleet-management.md](sdk-api/client-fleet-management.md) |
| Classic Environment API v2 | `client-classic-environment-v2` | 12.1 (11.0) | `metricsClient`, `logsClient`, `eventsClient`, `businessEventsClient`, `problemsClient`, and others |
| Classic Environment API v1 | `client-classic-environment-v1` | 3.0 (2.1) | ActiveGate and OneAgent deployment data without a v2 equivalent |

Breaking changes between the npm version and the newest major version in the changelog:

- `client-automation` 9 to 12: `getWorkflows` takes `triggerType` as an array, response types were renamed, most response fields became required, and the `once` schedule trigger was removed.
- `client-notification-v2` 3: `EventNotificationRequest` is now `EventNotificationCreate`, and `ResourceNotificationRequest` is now `ResourceNotificationCreate`.
- `client-bucket-management` 4: unused optional properties were removed from `CreateBucket` and `UpdateBucket`.
- `client-synthetic` 5 and `client-classic-environment-v2` 12: `WEBFORM` authentication was removed, and `addLocation` has a new request type.
- `client-classic-environment-v1` 3: the `AMP_APPLICATION` session type was removed.

Signatures and scopes per method: `sdk-api/<package>.md`, for example [sdk-api/client-document.md](sdk-api/client-document.md). Services such as Email, OpenPipeline, Vulnerabilities, Davis CoPilot, Grail fieldsets, and Grail record deletion have an API but no package in the SDK list; look up their contract in Swagger and call them with `fetch`.

Swagger for every platform API: `https://abc12345.apps.dynatrace.com/platform/swagger-ui/index.html`.

## Utility packages

| Package | Version (checked) | Purpose |
| --- | --- | --- |
| `react-hooks` | 1.15 | Data hooks for React |
| `app-utils` | 1.0 | `functions.call()` to call app functions from the UI |
| `app-environment` | 1.1 | App, environment, and current user details |
| `user-preferences` | 1.1 | Theme, language, regional format, timezone |
| `navigation` | 2.4 (2.3) | Open apps and documents, send and read intents; see [intents.md](intents.md) |
| `units` | 1.6 (1.5) | Convert and format values |
| `segments-presets` | 1.4 | Read, pin, and reorder a user's segment presets |
| `automation-utils`, `automation-action-utils` | 2.5, 0.45 | Helpers for workflow code and custom actions; see [workflow-actions.md](workflow-actions.md) |
| `addons` | 1.0 | See [sdk-api/addons.md](sdk-api/addons.md) and [extensions.md](extensions.md) |
| `error-handlers` | 1.3 | `addGlobalErrorSerializer` for error reporting |
| `http-client`, `shared-errors` | 1.6, 1.1 | Transport and error base classes used by all clients |

## React hooks

| Area | Read | Write |
| --- | --- | --- |
| Grail | `useDql`, `useGrailFields` | |
| Analyzers | `useAnalyzer` | |
| App functions | `useAppFunction` | |
| State | `useAppState`, `useAppStates`, `useUserAppState`, `useUserAppStates` | `useSetAppState`, `useSetUserAppState`, `useDeleteAppState(s)`, `useDeleteUserAppState(s)` |
| Documents | `useListDocuments`, `useDocument`, `useDocumentMetaData`, `useDownloadDocument` | `useCreateDocument`, `useUpdateDocument`, `useUpdateDocumentMetadata`, `useDeleteDocument` |
| App settings v2 | `useSettingsV2`, `useSettingsObjectsV2` | `useCreateSettingsV2`, `useUpdateSettingsV2`, `useDeleteSettingsV2`, `useTransferOwnershipV2` |
| App settings permissions | `useEffectivePermissionsV2`, `usePermissionsV2`, `useAccessorPermissionsV2`, `useAllUsersPermissionsV2` | `useCreatePermissionsV2`, `useUpdate...PermissionsV2`, `useDelete...PermissionsV2` for `Accessor` and `AllUsers` |
| Users | `useUser`, `useUsers` (scope `iam:users:read`) | |

- Deprecated: `useDqlQuery` (use `useDql`), and the settings hooks without the `V2` suffix.
- `useDql`, `useUser`, and `useUsers` cache results. All other hooks do not; their shared behavior is described in [storage-and-state.md](storage-and-state.md#how-the-storage-hooks-behave).
- `useUsers` batches up to 100 IDs per request and returns `Map`s. Use it to turn user UUIDs in records or metadata into names.
- `useAppFunction({ name, data })` re-runs when `data` changes, but **not** when only `name` changes.

## Authentication

- **In an app**, requests run as the signed-in user. The effective permission is the intersection of the app's declared scopes and the user's IAM policies. There is no app-level superuser, and app functions called from the UI follow the same rule.
- **Never** put tokens in app code. Relative `/platform/...` URLs and SDK clients need none.
- **From outside**, use an OAuth client or a platform token; see [Call platform APIs from outside](#call-platform-apis-from-outside).

## API versions

- URL pattern: `https://<environment-id>.apps.dynatrace.com/platform/<namespace>/<service>/v<major>/<resource>`.
- Only the major version is in the URL. Minor changes add fields, optional parameters, and **enum values**, so ignore unknown fields and give every `switch` over an enum a default branch.
- A replaced version is announced with deprecation and sunset headers. SDK packages mark the affected methods with `@deprecated`, so keep that lint rule on.
- A new major version of an SDK package does not mean a new API version. Read the changelog before you upgrade; see [migration.md](migration.md).

## Error handling

Platform APIs return the same envelope:

```json
{
  "error": {
    "code": 403,
    "message": "Insufficient permissions",
    "details": {
      "missingScopes": ["document:documents:read"],
      "missingPermissions": [],
      "constraintViolations": [],
      "traceId": "..."
    },
    "retryAfterSeconds": 5
  }
}
```

SDK clients turn it into error classes. Every client package exports the guards, from general to specific:

| Guard | Meaning |
| --- | --- |
| `isApiClientError` | Any error from the client, including invalid parameters |
| `isClientRequestError` | The server answered with an error; has `response` and `body` |
| `isApiGatewayError` | Rejected before it reached the service, for example a missing scope |
| `isInvalidResponseError` | The response did not match the expected shape |
| `isErrorEnvelopeError` | Has `body.error` as shown above; exported by most platform clients |
| `isNotFound`, `isConflict`, `isDocumentNotFound`, ... | Specific to one service; see its `sdk-api` file |

```ts
// ui/app/errors/describe-error.ts
import {
  isClientRequestError,
  isErrorEnvelopeError,
  isInsufficientPermission,
  isTooManyRequests,
} from '@dynatrace-sdk/client-query';

/** Turns a query error into a message for the user. Other clients export similar guards. */
export function describeError(error: unknown): string {
  if (isInsufficientPermission(error)) {
    const details = error.body.error.details;
    const missing = [...(details?.missingScopes ?? []), ...(details?.missingPermissions ?? [])];
    return missing.length > 0 ? `Missing permissions: ${missing.join(', ')}` : 'You do not have access.';
  }
  if (isTooManyRequests(error)) return 'Too many requests. Try again shortly.';
  if (isErrorEnvelopeError(error)) return error.body.error.message;
  if (isClientRequestError(error)) return `Request failed with status ${error.response.status}`;
  return error instanceof Error ? error.message : 'Unknown error';
}
```

- Use the guards of the package that made the call, not `instanceof`, which breaks when a package is installed twice.
- Catch only what you can handle, and rethrow the rest. Uncaught errors reach the platform's monitoring.
- A successful response can carry `warnings`; do not treat them as failures.

| Status | React by |
| --- | --- |
| 400 | Showing `constraintViolations` next to the matching form fields |
| 401 | Treating the session as expired |
| 403 | Showing the missing scopes or permissions; see [ux-standards.md](ux-standards.md) |
| 404, 410 | Showing an empty or "no longer exists" state |
| 409 | Keeping the user's input, loading the current object, and letting the user merge. For documents, 409 can also mean that another user holds a lock |
| 429, 503 | Waiting for `retryAfterSeconds` or the `Retry-After` header, then retrying with a limit |

## Filtering and sorting

List operations of the platform services share one filter language. It is not DQL. Each operation documents which fields and operators it supports.

| Type | Operators | Example |
| --- | --- | --- |
| String | `=`, `!=`, `contains`, `starts-with`, `ends-with`, `in`, `exists` | `name contains 'report'` |
| Number | `=`, `!=`, `<`, `<=`, `>`, `>=`, `in` | `size > 100` |
| Boolean | `=`, `!=` | `isPrivate = true` |
| Date and time | `=`, `!=`, `<`, `<=`, `>`, `>=`, `in` | `modificationInfo.lastModifiedTime >= '2026-01-01T00:00:00Z'` |
| Array | `contains`, `is-empty` | `labels contains 'prod'` |

- Combine with `and`, `or`, `not`, and parentheses: `type in ('a', 'b') and not (name starts-with 'tmp')`.
- Strings use single quotes; escape a quote or backslash with `\`. `=` is case-sensitive, while `contains`, `starts-with`, and `ends-with` are not.
- Escape user input: `value.replace(/[\\']/g, '\\$&')`.
- Sort with a comma-separated list without blanks, and `-` for descending: `sort: '-modificationInfo.lastModifiedTime,name'`.
- Many responses omit fields by default. Request them with `addFields` (query parameter `add-fields`).

## Pagination

Read `nextPageKey` from the response and pass it as `pageKey` until it is missing.

```ts
// ui/app/services/list-all-documents.ts
// scopes: document:documents:read
import { documentsClient, type DocumentMetaData } from '@dynatrace-sdk/client-document';

export async function listAllDocuments(filter: string, max = 5_000): Promise<DocumentMetaData[]> {
  const all: DocumentMetaData[] = [];
  let pageKey: string | undefined;
  do {
    const page = await documentsClient.listDocuments({ filter, pageSize: 1_000, pageKey });
    all.push(...page.documents);
    pageKey = page.nextPageKey;
  } while (pageKey && all.length < max);
  return all;
}
```

Some settings operations reject other parameters together with `pageKey`; send only `pageKey` for later pages there. Keep an upper bound, as above, instead of loading an unlimited list.

## Optimistic locking

Objects that several users can edit carry a version. Read the version, send it back as `optimisticLockingVersion`, and expect 409 if someone else changed the object in between. Never fetch a fresh version just before writing to avoid the error: that silently overwrites the other change. App state and user app state have no locking. Recipe: [storage-and-state.md](storage-and-state.md#documents).

## Check permissions and environment details

Ask before you render an action that the user may not perform:

```ts
// ui/app/services/permissions.ts
// scopes: platform-management:effective-permissions:resolve
import { effectivePermissionsClient } from '@dynatrace-sdk/client-platform-management-service';

export async function missingPermissions(names: string[]): Promise<string[]> {
  const resolved = await effectivePermissionsClient.resolveEffectivePermissions({
    body: { permissions: names.map((permission) => ({ permission })) },
  });
  return resolved.filter((p) => p.granted === 'false').map((p) => p.permission);
}
```

- `granted` is a string: `'true'`, `'false'`, or `'condition'`. `'condition'` means "allowed for some resources", for example only certain buckets, so still handle a 403.
- `environmentInformationClient`, `environmentSettingsClient`, and `licenseInformationClient` return environment and license details. Environment information needs `platform-management:environments:read`.

## Classic APIs

Use `client-classic-environment-v2` when neither Grail nor a platform service covers the case, for example ingest endpoints, network zones, or ActiveGates.

- Every endpoint needs its own scope **and** the matching user permission in the classic environment.
- Prefer `client-settings` over its settings clients, DQL over `metricsClient.query` and `problemsClient`, and Smartscape DQL over `monitoredEntitiesClient`.
- Use `client-classic-environment-v1` only for deployment endpoints without a newer version. The Configuration API has no SDK package.

## Call platform APIs from outside

Scripts and backends use absolute URLs and a bearer token.

| Method | Use for |
| --- | --- |
| OAuth client credentials | Services and automation. Only account admins can create the client, under Account Management > Identity & access management > OAuth clients |
| Platform token | Personal scripts and internal tools; send it directly as the bearer token |

```bash
# ENVIRONMENT_URL=https://abc12345.apps.dynatrace.com; read the credentials from a secret store
TOKEN=$(curl --silent --fail --request POST 'https://sso.dynatrace.com/sso/oauth2/token' \
  --data-urlencode 'grant_type=client_credentials' \
  --data-urlencode "client_id=$DT_CLIENT_ID" \
  --data-urlencode "client_secret=$DT_CLIENT_SECRET" \
  --data-urlencode 'scope=app-engine:apps:run storage:buckets:read storage:logs:read' | jq -r .access_token)

curl --fail "$ENVIRONMENT_URL/platform/app-engine/app-functions/v1/apps/my.custom.app/api/calculate" \
  --header "Authorization: Bearer $TOKEN"
```

- App functions always need `app-engine:apps:run`, plus every scope that the function itself uses.
- The token expires after `expires_in` seconds (300 in the documented response). Request a new one instead of storing it.
- The documentation example puts `$ENVIRONMENT_URL` in single quotes, so the shell does not expand it. Use double quotes.

## Notifications

Notification v2 sends emails to users who subscribe themselves. `NotifyButton` provides the complete subscribe and unsubscribe UI.

| Type | Triggered by | Who defines the query |
| --- | --- | --- |
| Resource notification | Events about one resource | You, in the template |
| Event notification | Davis problems, Davis events, or an event query | The user or app, in `triggerConfiguration` |

```tsx
// ui/app/components/ProblemNotify.tsx
// scopes: notification:notifications:read, notification:notifications:write
import { NotifyButton } from '@dynatrace/strato-components/buttons';
import React from 'react';

export const ProblemNotify = ({ filterId }: { filterId: string }) => (
  <NotifyButton
    type="event"
    showLabel
    config={{
      resourceId: filterId,
      notificationType: 'problem-filter',
      triggerConfiguration: { type: 'davis-problem', value: { categories: { availability: true } } },
    }}
  />
);
```

For `type="resource"`, `config` holds only `resourceId` and `notificationType`. Email content comes from a template named `<notificationType>.notification.json` or `.yaml` in the app's static assets folder:

```yaml
event_type: dt.system.events
base_query: event.provider == "AUTOMATION_ENGINE" AND event.type == "WORKFLOW_DELETED"
resource_attribute: dt.automation_engine.workflow.id
subject: Workflow {{ event()["dt.automation_engine.workflow.title"] }} was deleted
content: Deleted by {{ user(event()["user.id"])["name"] }}.
```

- Event notification templates contain only `subject` and `content`.
- Template expressions: `event()`, `environment()`, `now()`, `timedelta()`, `owner()`, `user(id)`, `problem_link()`.
- Email limits per user and app: 30 per hour for event notifications, and 10 per hour and resource for resource notifications.
- Configuration limits per user and app: 30 event and 60 resource notifications.
- `onProblemClose` and `types` in trigger values are Deprecated; use `triggerOn` for the former.
- For messages inside the app use a toast instead; see [content-and-overlays.md](content-and-overlays.md).

## Units and formatting

`@dynatrace-sdk/units` formats values consistently with the platform and with the user's regional settings. Strato charts and tables accept the same unit definitions.

```ts
// ui/app/utils/format-values.ts
import { convert, format, formatCurrency, formatDate, mapGrailUnit, units } from '@dynatrace-sdk/units';

export const bytes = (v: number) =>
  format(v, { input: units.data.byte_binary, maximumFractionDigits: 2 }); // 1200 -> "1.17 KiB"

/** DQL durations arrive as strings of nanoseconds. */
export const duration = (ns: string) =>
  format(Number(ns), { input: units.time.nanosecond, maximumFractionDigits: 1 }); // "95000000" -> "95 ms"

export const uptime = (seconds: number) =>
  format(seconds, { input: units.time.second, cascade: 3 }); // 3723 -> "1 h 2 min 3 s"

export const percent = (v: number) =>
  format(v, { input: units.percentage.percent, maximumFractionDigits: 1 }); // 42.456 -> "42.5%"

export const price = (v: number) => formatCurrency(v, 'USD', { abbreviate: false });
export const day = (iso: string) => formatDate(new Date(iso), { dateStyle: 'medium', timeStyle: 'short' });
export const toKib = (v: number) => convert(v, units.data.byte, units.data.kibibyte);

/** Unit names from `enrich: 'metric-metadata'`, for example "MicroSecond" or "Percent". */
export const metricUnit = (grailUnit: string) => mapGrailUnit(grailUnit);
```

- **Bytes:** in version 1.5.0 `units.data.byte` scales in powers of 1000, so 1200 becomes "1 kB". The SDK overview shows "1.17 KiB" for it; use `units.data.byte_binary` to get that.
- The default is rounding to whole numbers, so set `maximumFractionDigits`.
- `mapGrailUnit` returns an `unspecified` unit for unknown names instead of throwing.
- `parseTimeAsTimeValue` replaces the Deprecated `parseTime`.
- When you write units yourself, follow the platform's symbols: `min` for minutes, `kB` with a lowercase k, `KiB` for powers of 1024, and `µs` for microseconds.

## App, user, and environment context

```ts
// ui/app/utils/context.ts
import {
  getAppId,
  getAppVersion,
  getCurrentUserDetails,
  getEnvironmentId,
  getEnvironmentUrl,
} from '@dynatrace-sdk/app-environment';
import { getLanguage, getRegionalFormat, getTheme, getTimezone } from '@dynatrace-sdk/user-preferences';

export const runtimeContext = () => ({
  app: { id: getAppId(), version: getAppVersion() },
  environment: { id: getEnvironmentId(), url: getEnvironmentUrl() },
  user: getCurrentUserDetails(), // { id, name, email }
  preferences: {
    theme: getTheme(), // 'light' | 'dark' | 'auto'
    language: getLanguage(),
    regionalFormat: getRegionalFormat(), // use it for numbers and dates, not the language
    timezone: getTimezone(),
  },
});
```

- No scope is needed. Outside the Dynatrace runtime, for example in unit tests, the values are `dt.missing.*` placeholders; mock them as in [testing.md](testing.md).
- `user-preferences` is read-only. Store your own preferences in user app state.
- `AppRoot` already applies the theme; read `getTheme()` only for third-party content.
- Call an app function without a hook: `functions.call('my-function', { data })` from `@dynatrace-sdk/app-utils` returns a `Response`; check `ok` before you read it. Pass only constant function names: encoding the name in the URL comes with 1.0.3, which is in the changelog but was not on npm (latest 1.0.2) when this was verified. See [app-functions.md](app-functions.md).

## Sources

- https://developer.dynatrace.com/develop/platform-services/ and its `core-concepts` pages (`about-platform-services`, `api-versions`, `authentication`, `error-handling`, `filtering-sorting`, `locking-strategies`)
- https://developer.dynatrace.com/develop/platform-services/services/ (`classic-environment-service`, `notification-service`, `platform-management-service`)
- https://developer.dynatrace.com/develop/guides/access-platform-apis-from-outside/
- https://developer.dynatrace.com/develop/reference/apis/ (`latest-apis`, `classic-apis`) and https://developer.dynatrace.com/develop/reference/metric-units/
- https://developer.dynatrace.com/develop/sdks/ and https://developer.dynatrace.com/develop/sdks/overview/
- https://developer.dynatrace.com/changelogs/sdks/ (newest package versions and breaking changes)

Verified 2026-12-28 against the package versions given in parentheses in the tables above, or the listed version where there are none. Unit outputs were produced by running `@dynatrace-sdk/units` 1.5.0.
