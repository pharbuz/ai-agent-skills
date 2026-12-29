# Storing data, state, and settings

Where a Dynatrace app should keep its data, and complete recipes for app state, documents, app settings, Dynatrace settings, Grail lookup tables, and data ingest.

## Contents

- [Choose a store](#choose-a-store), [Limits](#limits-at-a-glance), [Hook behavior](#how-the-storage-hooks-behave)
- State: [App state and user app state](#app-state-and-user-app-state), [Cache expensive results](#cache-expensive-results)
- [Documents](#documents), [Sharing, locking, and recovery](#sharing-locking-and-recovery)
- App settings: [Schema](#app-settings-schema), [Read and write](#read-and-write-app-settings), [Secrets](#secrets), [Settings widget](#settings-widget), [Local development](#local-development-of-settings)
- Platform data: [Dynatrace settings](#dynatrace-settings), [Lookup tables](#lookup-tables-in-grail), [Ingest](#ingest-data)

## Choose a store

| Data | Store | Why |
| --- | --- | --- |
| Per-user UI preferences, dismissed hints, last selection | User app state | Private to the user and the app |
| Cached query or API results shared by all users | App state with a TTL | Every app user can read it |
| Content users create, name, share, or export | Documents | Ownership, sharing, versions, trash; up to 50 MB |
| Admin configuration of the app, credentials for external APIs | App settings v2 | Schema validation, permissions, secrets, a place in the Settings app |
| Configuration of Dynatrace itself (`builtin:*` schemas) | Dynatrace settings (`client-settings`) | The platform's own configuration |
| Static reference data to join in DQL | Lookup table (resource store) | `load` and `lookup` in DQL |
| Observations over time: logs, metrics, events, business events | Ingest into Grail | Queryable with DQL, append-only |
| Filter, tab, or selection state worth sharing by link | URL search parameters | See [layout-and-navigation.md](layout-and-navigation.md) |

Do not use app state for secrets (every app user can read it), for user content (it cannot be shared or restored), or as a database. Do not use documents for access control between apps: any app can read a document that its user may read. Browser `localStorage` is not a substitute for any of these.

## Limits at a glance

| Store | Size | Lifetime | Optimistic locking | Scopes |
| --- | --- | --- | --- | --- |
| App state | 10 MB per value, 50 MB per app | No expiry, or TTL from 1 minute to 90 days | No, last write wins | `state:app-states:read`, `:write`, `:delete` |
| User app state | 1 MB in total per user and app | Same | No | `state:user-app-states:read`, `:write`, `:delete` |
| Document | 50 MB content | Until deleted, then trash | Required | `document:documents:read`, `:write`, `:delete` |
| App settings v2 | Schema file 100 KiB, `settings` folder 1 MiB | Until deleted | Required | `app-settings:objects:read`, `:write` |
| Dynatrace settings | Per schema | Until deleted | Required | `settings:objects:read`, `:write`, `settings:schemas:read` |
| Lookup table | 100 MB per file, 128 fields, 10,000 files per environment | Until deleted | No | `storage:files:read`, `:write`, `:delete` |

State keys are at most 200 characters.

## How the storage hooks behave

Hooks from `@dynatrace-sdk/react-hooks`, except `useDql` (see [dql-in-apps.md](dql-in-apps.md)), share these rules:

- Read hooks run on mount and when their parameters change. Options are `{ autoFetch, autoFetchOnUpdate, onError? }`. If you pass options, set **both** flags, because your object replaces the defaults.
- When an ID arrives later, pass `{ autoFetch: !!id, autoFetchOnUpdate: true }`.
- `data` becomes `undefined` during a `refetch()`. Keep previous values in local state if the UI must not flicker.
- Mutation hooks return `execute`. It **rejects** on failure, so wrap it in `try`/`catch`. For mutations without a response body, `isSuccess` stays falsy; check `status === 'success'`.
- There is no shared cache. Call `refetch()` after a mutation.

## App state and user app state

Values are strings, so serialize JSON yourself. State is isolated per app, survives app updates, and is separate between local development and the deployed app.

```ts
// ui/app/hooks/usePreferences.ts
// scopes: state:user-app-states:read, state:user-app-states:write
import { useSetUserAppState, useUserAppStates } from '@dynatrace-sdk/react-hooks';
import { useEffect, useState } from 'react';

const KEY = 'preferences';
const DEFAULTS = { version: 1, pageSize: 20 };
type Preferences = typeof DEFAULTS;

function parse(value: string | undefined): Preferences {
  try {
    const stored = JSON.parse(value ?? '') as Preferences;
    return stored.version === DEFAULTS.version ? { ...DEFAULTS, ...stored } : DEFAULTS;
  } catch {
    return DEFAULTS;
  }
}

export function usePreferences() {
  // The list hook returns [] for a missing key; useUserAppState would report a 404 error.
  const { data, isLoading, error } = useUserAppStates({ filter: `key = '${KEY}'`, addFields: 'value' });
  const { execute } = useSetUserAppState();
  const [preferences, setPreferences] = useState(DEFAULTS);

  useEffect(() => {
    if (data) setPreferences(parse(data[0]?.value));
  }, [data]);

  const save = async (next: Preferences) => {
    setPreferences(next);
    await execute({ key: KEY, body: { value: JSON.stringify(next) } });
  };

  return { preferences, save, isLoading, error };
}
```

- Store a `version` in the value and migrate or discard old shapes in code. An app update does not clear state.
- List calls return keys only unless you request `addFields: 'value,validUntilTime,modificationInfo.lastModifiedTime'`.
- `validUntilTime` is `now+10m` style (`s`, `m`, `h`, `d`) or an ISO timestamp.
- Two users writing the same app state key overwrite each other. Use one key per item, or a document, when that matters.
- Errors: `isNotFound`, `isAppStateLimitsExceeded`, `isUserAppStateLimitsExceeded` from `@dynatrace-sdk/client-state`.

### Cache expensive results

App state with a TTL lets the first user pay for a slow query or external call:

```ts
// api/get-report.function.ts
// scopes: state:app-states:read, state:app-states:write
import { isNotFound, stateClient } from '@dynatrace-sdk/client-state';

type Report = { generatedAt: string; total: number };

async function buildReport(): Promise<Report> {
  // Replace with the expensive query or external request.
  return { generatedAt: new Date().toISOString(), total: 0 };
}

export default async function (): Promise<Report> {
  const key = 'report-v1';
  try {
    const cached = await stateClient.getAppState({ key });
    return JSON.parse(cached.value) as Report;
  } catch (error) {
    if (!isNotFound(error)) throw error; // missing or expired: rebuild
  }

  const report = await buildReport();
  await stateClient.setAppState({ key, body: { value: JSON.stringify(report), validUntilTime: 'now+10m' } });
  return report;
}
```

The function runs with the calling user's permissions. **Never cache data that not every app user may see**, and never derive the cache key only from the query when results depend on the user's permissions.

## Documents

Documents hold user content of any format. They are private to the creator until shared. Content is not searchable, so put what you filter by in `name` or `type`. Other legal filter fields include `id`, `owner`, `isPrivate`, `labels` (operator `contains`, exact label), `modificationInfo.*`, and `userContext.isFavorite`. Any other field, `description` included, returns 400. Use a `type` prefixed with your app, for example `my-app:report`.

```ts
// ui/app/services/reports.ts
// scopes: document:documents:read, document:documents:write, document:documents:delete
import { documentsClient, isConflict } from '@dynatrace-sdk/client-document';

const TYPE = 'my-app:report';
export type ReportContent = { schemaVersion: 1; title: string; query: string };

const toBlob = (content: ReportContent) =>
  new Blob([JSON.stringify(content)], { type: 'application/json' });

export const listReports = () =>
  documentsClient.listDocuments({ filter: `type = '${TYPE}'`, sort: '-modificationInfo.lastModifiedTime' });

export const createReport = (name: string, content: ReportContent) =>
  documentsClient.createDocument({ body: { name, type: TYPE, content: toBlob(content) } });

export async function loadReport(id: string) {
  const { metadata, content } = await documentsClient.getDocument({ id });
  if (!metadata || !content) throw new Error('Document is incomplete');
  return { version: metadata.version, content: (await content.get('json')) as ReportContent };
}

/** Pass the version returned by the last load or save. Returns the new version. */
export async function saveReport(id: string, version: string, content: ReportContent): Promise<string> {
  try {
    const { documentMetadata } = await documentsClient.updateDocument({
      id,
      optimisticLockingVersion: version,
      body: { content: toBlob(content) },
    });
    return documentMetadata.version;
  } catch (error) {
    if (isConflict(error)) throw new Error('Someone else changed this report. Reload it before saving.');
    throw error;
  }
}

export const deleteReport = (id: string, version: string) =>
  documentsClient.deleteDocument({ id, optimisticLockingVersion: version });
```

- Hooks: `useListDocuments`, `useDocument` (metadata and content), `useDocumentMetaData`, `useDownloadDocument`, `useCreateDocument`, `useUpdateDocument`, `useUpdateDocumentMetadata`, `useDeleteDocument`.
- `updateDocumentContent` is Deprecated, although the documentation guide still uses it. Use `updateDocument`.
- `externalId` is Deprecated; use `id` (at most 100 characters from `A-Z a-z 0-9 -`, not a bare UUID). A custom ID makes creation idempotent.
- `name` and `type` are at most 128 characters, and `description` at most 256.
- List results omit `description` unless you pass `addFields: 'description'`.
- `listDocuments` returns 20 items by default and at most 1000 per page. Continue with `nextPageKey`.
- The service is eventually consistent, so a list may lag right after a write. Update the UI from the mutation response.
- Validate loaded content: another app or an older version may have written it.

### Sharing, locking, and recovery

| Need | API | Scope |
| --- | --- | --- |
| Share with users or groups, read or read-write | `directSharesClient` (at most 1000 recipients) | `document:direct-shares:read`, `:write`, `:delete` |
| Share by link; each user claims access | `environmentSharesClient` | `document:environment-shares:read`, `:write`, `:claim`, `:delete` |
| Read-only for everyone in the environment | `documentsClient.makePublic({ id })` / `makePrivate({ id })` | `document:documents:write` |
| Exclusive editing | `documentLockingClient`, up to 15 minutes, 5 documents per user | `document:documents:write` |
| Restore an earlier version | `createSnapshot: true` on update; at most 50 snapshots, 5 per 60 seconds | `document:documents:write` |
| Restore a deleted document | `trashClient` | `document:trash.documents:read`, `:restore`, `:delete` |

Rules for collaboration:

- A public document is read-only for others. To let people edit, create a share with `access: 'read-write'`; the other value is `'read'`. Recipients can never delete.
- A document has at most one share per access type and kind (direct, environment). To change recipients, update the existing share.
- Deleting a share revokes the access of everyone who has it. Owners cannot claim their own environment share.
- `metadata.access` lists what the current user may do: `'read'`, `'write'`, `'delete'`. Use it to hide Edit and Delete.
- A 409 on update means that the version is outdated **or** that another user holds a lock. Keep the user's input, load the current document, show the differences, and save again with the new version. Never retry with the new version without asking, because that overwrites the other change.

Setting `isPrivate` on update is Deprecated in favour of `makePublic` and `makePrivate`. Build the sharing UI yourself, for example with a `Modal` ([content-and-overlays.md](content-and-overlays.md)).

## App settings: schema

App settings v2 are defined by JSON schema files in `settings/schemas/*.schema.json` at the project root, next to `ui/` and `api/`. They apply to the whole environment; there is no per-entity scope.

```json
{
  "$schema": "https://developer.dynatrace.com/docs-assets/schema_strict_apps.json",
  "dynatrace": "1",
  "schemaId": "service-connection",
  "version": "1.0.0",
  "displayName": "Service connection",
  "description": "Connection to the external service.",
  "multiObject": false,
  "maxObjects": 1,
  "properties": {
    "url": {
      "displayName": "URL",
      "type": "text",
      "nullable": false,
      "default": "",
      "forceSecretResubmission": true,
      "constraints": [{ "type": "PATTERN", "pattern": "^https://.*[^/]$", "customMessage": "Enter an https URL without a trailing slash." }]
    },
    "token": { "displayName": "Token", "type": "secret", "nullable": false, "default": "" }
  },
  "constraints": [{ "type": "SECRET_RESUBMISSION", "checkAllProperties": false, "customMessage": "Enter the token again to save this change." }]
}
```

- Use `multiObject: true` with `maxObjects` and `summaryPattern` (for example `"{name}"`) for a list of connections. Add `ordered: true` if the order matters.
- `ownerBasedAccessControl: true` gives each object an owner. The owner shares it by granting `['r']` or `['r', 'w']` to a user, a group, or all users with `useCreatePermissionsV2`, and hands it over with `useTransferOwnershipV2`; an admin can do the same with `adminAccess: true`.
- `maturity`: `IN_DEVELOPMENT` hides the schema from the settings menu, then `EARLY_ADOPTER` and `GENERAL_AVAILABILITY`.
- Constraint types used by the official templates: `LENGTH`, `PATTERN`, `SECRET_RESUBMISSION`, and `UNIQUE` under `schemaConstraints`. Raise `version` with every schema change, and keep changes compatible with stored values.

## Read and write app settings

`useSettingsV2` returns **effective** values, including schema defaults when nothing is stored. `useSettingsObjectsV2` returns **stored** objects with the `objectId` and `version` that you need for updates. Request everything you need through `addFields`; the default is only `objectId` and `version`.

```tsx
// ui/app/SettingsForm.tsx
// scopes: app-settings:objects:read, app-settings:objects:write
import {
  useCreateSettingsV2,
  useEffectivePermissionsV2,
  useSettingsObjectsV2,
  useUpdateSettingsV2,
} from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { ProgressCircle } from '@dynatrace/strato-components/content';
import { FormField, Label, PasswordInput, TextInput } from '@dynatrace/strato-components/forms';
import { Flex } from '@dynatrace/strato-components/layouts';
import { Paragraph } from '@dynatrace/strato-components/typography';
import React, { useEffect, useState } from 'react';

const SCHEMA_ID = 'service-connection';

export const SettingsForm = () => {
  const { data, isLoading, error, refetch } = useSettingsObjectsV2({
    schemaId: SCHEMA_ID,
    addFields: 'value,resourceContext',
  });
  const { data: permissions } = useEffectivePermissionsV2({
    body: { permissions: [{ permission: 'app-settings:objects:write', context: { schemaId: SCHEMA_ID } }] },
  });
  const { execute: create } = useCreateSettingsV2();
  const { execute: update } = useUpdateSettingsV2();
  const [url, setUrl] = useState('');
  const [token, setToken] = useState('');
  const [saveError, setSaveError] = useState<string>();

  const stored = data?.items[0];
  useEffect(() => {
    setUrl(String(stored?.value?.url ?? ''));
    setToken(String(stored?.value?.token ?? '')); // masked, never the real secret
  }, [stored]);

  if (isLoading) return <ProgressCircle aria-label="Loading settings" />;
  if (error) return <Paragraph>Could not load settings: {error.message}</Paragraph>;

  // An existing object carries its own permissions; otherwise check the schema.
  const canWrite = stored
    ? stored.resourceContext?.operations.includes('write') ?? false
    : permissions?.[0]?.granted !== 'false';

  const save = async () => {
    setSaveError(undefined);
    // A write replaces the whole object. Sending the masked token back keeps the stored secret.
    const value = { url, token };
    try {
      if (stored) {
        await update({ objectId: stored.objectId, optimisticLockingVersion: stored.version, body: { value } });
      } else {
        await create({ body: { schemaId: SCHEMA_ID, value } });
      }
      await refetch();
    } catch (e) {
      setSaveError(e instanceof Error ? e.message : 'Could not save the settings.');
    }
  };

  return (
    <Flex flexDirection="column" gap={16}>
      {!canWrite && <Paragraph>You have read-only access to these settings.</Paragraph>}
      <FormField>
        <Label>URL</Label>
        <TextInput value={url} onChange={setUrl} disabled={!canWrite} />
      </FormField>
      <FormField>
        <Label>Token</Label>
        <PasswordInput value={token} onChange={setToken} disabled={!canWrite} />
      </FormField>
      {saveError && <Paragraph>{saveError}</Paragraph>}
      <Button variant="accent" onClick={() => void save()} disabled={!canWrite}>
        Save
      </Button>
    </Flex>
  );
};
```

- A missing non-nullable property causes a 400. A stale version causes a 409 (`isConflictingResource`).
- Page size is 100 by default and at most 500. You can filter and sort only by fields listed in `addFields`.
- `adminAccess: true` also needs `app-settings:objects:admin`.
- `@dynatrace-sdk/client-app-settings` (v1) and the hooks without the `V2` suffix are Deprecated. Migrate to `client-app-settings-v2`: `schemaIds` becomes `schemaId`, and `AppSettingsErrorEnvelope` becomes `ErrorResponse`.
- `Schema '<id>' not found for app version '0.0.0'` means that the app with this schema is not deployed yet. Deploy it, or use the mock plugin below.

### Secrets

Properties of type `secret` arrive masked in the browser. Only app functions can read the plain value, so call external services from there:

```ts
// api/ping-service.function.ts
// scopes: app-settings:objects:read
import { appSettingsObjectsClient } from '@dynatrace-sdk/client-app-settings-v2';

export default async function (): Promise<{ ok: boolean }> {
  const { items } = await appSettingsObjectsClient.getEffectiveAppSettingsValues({
    schemaId: 'service-connection',
    addFields: 'value',
  });
  const value = items[0]?.value as { url?: string; token?: string } | undefined;
  if (!value?.url || !value.token) throw new Error('The service connection is not configured.');

  const response = await fetch(`${value.url}/health`, { headers: { Authorization: `Bearer ${value.token}` } });
  return { ok: response.ok }; // never return or log the token
}
```

- To keep a stored secret on update, send its masked value back unchanged. This is documented for the settings service and shown by the app settings examples; it is rejected when the schema requires resubmission.
- By default, any change to an object with a secret requires the secret again. To limit that to sensitive properties such as the URL, use the `SECRET_RESUBMISSION` constraint with `checkAllProperties: false` and `forceSecretResubmission: true`, as in the schema above.
- External hosts must also be allowed; see [external-integrations.md](external-integrations.md).

### Settings widget

A widget is optional. The platform generates a form for every deployed schema and masks `secret` properties, so admins can edit the values without any code. Write a widget when you want your own form in the Settings app, under Settings > Apps.

1. Register it in `app.config.json` under `app.settings`: `"connection": { "name": "Service connection", "description": "Configure the external service", "schemaIds": ["service-connection"] }`.
2. Create `settings/<widgetId>.widget.tsx`. The file name must match the key above:

```tsx
// settings/connection.widget.tsx
import { AppRoot } from '@dynatrace/strato-components/core';
import React from 'react';
import { createRoot } from 'react-dom/client';
import { SettingsForm } from '../ui/app/SettingsForm';

createRoot(document.getElementById('root')!).render(
  <AppRoot>
    <SettingsForm />
  </AppRoot>,
);
```

3. Accept the CLI's offer to create `tsconfig.widget.json`, then deploy. `npx dt-app setting --help` lists the scaffolding commands.

### Local development of settings

The plugin `@dynatrace-sdk/dt-app-plugin-client-app-settings-v2` (Experimental) serves settings from local files. Install it as a dev dependency and list it under `plugins` in `app.config.json`.

- It reads `values.json`, `secrets.json`, and `permissions.json` from `settings/local-mock-data/`. Refer to secrets as `{{secretName}}`, and keep `secrets.json` out of version control.
- Writes go to `persistence/values.shadow.json`; delete that file to reset.
- Values are not validated against the schema, and settings intents do not work locally.

## Dynatrace settings

Use `@dynatrace-sdk/client-settings` to read or change platform configuration. The `scope` is `environment` or a Smartscape node ID. Schema IDs look like `builtin:...` or `app:<app-id>:<schema-id>`.

```ts
// ui/app/services/platform-settings.ts
// scopes: settings:objects:read
import { settingsObjectsClient } from '@dynatrace-sdk/client-settings';

export const readEffectiveSettings = (schemaId: string) =>
  settingsObjectsClient.listEffectiveSettingsValues({ schemaId, scope: 'environment', addFields: 'value' });
```

- Prefer it over the settings clients in `client-classic-environment-v2` for new apps.
- Updates need `optimisticLockingVersion`. Do not use the value `override` (since 2.3.0), which skips the check. Secrets are always masked, also in app functions.
- Useful clients: `settingsSchemasClient`, `settingsPermissionsClient`, `settingsHistoryClient`, and `settingsInteractiveEditingSupportClient` (validation and default values for custom editors).
- Changing `builtin:*` settings affects the whole environment. Ask the user to confirm it.

## Lookup tables in Grail

Upload static data as a file and join it in DQL with `load` or `lookup` ([query example](dql-in-apps.md#dql-for-common-app-queries)).

```ts
// ui/app/services/lookup.ts
// scopes: storage:files:write
import { lookupDataClient } from '@dynatrace-sdk/client-resource-store';
import type { Binary } from '@dynatrace-sdk/http-client';

/** One JSON object per line, for example {"code":"E42","owner":"team-a"} */
export const uploadErrorCodes = (rows: { code: string; owner: string }[]) =>
  lookupDataClient.upload({
    body: {
      request: {
        filePath: '/lookups/my-app/error-codes',
        parsePattern: 'JSON:json',
        lookupField: 'code',
        overwrite: true,
      },
      // A Blob works at runtime, but the type only allows Binary.
      content: new Blob([rows.map((row) => JSON.stringify(row)).join('\n')]) as unknown as Binary,
    },
  });
```

- `filePath` starts with `/lookups/`, has at least two slashes, uses `a-z A-Z 0-9 - _ . /`, ends with a letter or digit, and is at most 500 characters. Let users choose the path, and do not use `/lookups/dt/`.
- `parsePattern` is Dynatrace Pattern Language. Check it with `uploadToTestPattern`, which parses the first 100 records.
- Rows with a duplicate `lookupField` value are dropped. `overwrite` is `false` by default, so a second upload then fails.
- A file is replaced as a whole. Use ingest for data that grows. Deleting a file cannot be undone.

## Ingest data

Ingest clients live in `@dynatrace-sdk/client-classic-environment-v2`.

| Data | Call | Scope |
| --- | --- | --- |
| Metric | `metricsClient.ingest({ body: 'my_app.queue_length,region=eu 55' })` | `storage:metrics:write` |
| Log | `logsClient.storeLog({ body, type: 'application/json; charset=utf-8' })` | `storage:logs:write` |
| Business event | `businessEventsClient.ingest({ body, type })` | `storage:events:write` |
| Event | `eventsClient.createEvent({ body: { eventType, title } })` | `storage:events:write` |

For business events, `type` is `application/cloudevent+json` with a CloudEvent body (`specversion: '1.0'`, `id`, `source`, `type`, `data`), `application/cloudevent-batch+json`, or `application/json; charset=utf-8`.

- Data becomes queryable after a short delay, so do not read it back immediately. `createEvent` with a problem-opening type such as `AVAILABILITY_EVENT` or `ERROR_EVENT` raises a real problem.

## Sources

- https://developer.dynatrace.com/develop/guides/data/ (`store-app-user-state`, `cache-data-using-app-state`, `store-user-generated-data`, `store-app-settings`, `build-app-settings-widget`, `store-dynatrace-settings`, `store-static-data-in-grail`, `ingest-data`)
- https://developer.dynatrace.com/develop/platform-services/services/ (`state-service`, `document-service`, `app-settings-service`, `settings-service`)
- https://developer.dynatrace.com/develop/platform-services/core-concepts/locking-strategies/

Verified 2026-12-28 against `client-state` 1.11.1, `client-document` 1.35.2, `client-app-settings-v2` 1.3.2, `client-settings` 2.0.1, `client-resource-store` 2.0.1, `client-classic-environment-v2` 11.0.0, and `react-hooks` 1.15.4 (all `@dynatrace-sdk`).
