# External integrations

How to connect a Dynatrace app to a third-party or private REST API: allow the host, store credentials, call the API safely from an app function, and offer reusable connections to workflows. Function basics are in [app-functions](app-functions.md).

## Contents

- [Decisions](#decisions)
- [Allow the host](#allow-the-host)
- [Recipe: secure REST integration](#recipe-secure-rest-integration)
- [Credential vault variant](#credential-vault-variant)
- [Timeouts, retries, pagination](#timeouts-retries-pagination)
- [Error mapping](#error-mapping)
- [Private networks with EdgeConnect](#private-networks-with-edgeconnect)
- [Connections for workflows](#connections-for-workflows)
- [Sources](#sources)

## Decisions

All external calls go through an app function. `connect-src` cannot be configured, so the browser blocks direct calls.

| Where to keep the credential | Use when | Read with | Scope |
| --- | --- | --- | --- |
| App settings, `secret` property, `ownerBasedAccessControl: true` | Default for connections. Users create, own and share them. Works with the workflow connection picker. | `appSettingsObjectsClient.getAppSettingsObjectByObjectId` | `app-settings:objects:read` |
| App settings, `secret` property, one shared object | One admin configures the integration for everybody | `appSettingsObjectsClient.getEffectiveAppSettingsValues` | `app-settings:objects:read` |
| Credential vault | Credentials already live there, are synchronized from an external vault, or are certificates | `credentialVaultEntriesClient.getCredentialVaultEntryDetails` | `credential-vault:entries:read` |

Never put credentials in source code, `app.config.json`, app state, documents, notebooks or intent payloads. Anyone who can read the bundle can read them.

Properties of `secret` settings:

- Only app functions get the plain value. The UI gets a masked value.
- Without owner-based access control, every user of the app can read the settings object, and a function that runs for that user can use the secret.
- Reading with `adminAccess: true` hides secret values, so it cannot be used to borrow someone's connection.

## Allow the host

Functions cannot reach any external host until an administrator allows it: **Settings > General > Environment management > External requests**. A change takes up to 10 seconds. Document the required host in your app's setup instructions.

| Entry | Valid | Reason |
| --- | --- | --- |
| `api.example.com`, `123.123.123.123` | yes | Exact host or IP address |
| `*.example.com`, `*.api.example.com` | yes | Leading wildcard, at least three segments |
| `https://example.com`, `example.com/api` | no | No protocol, no path |
| `*.com` | no | Fewer than three segments |
| `*api.example.com`, `api.*.example.com` | no | The wildcard must be a whole segment at the start |
| `123.*.123.123` | no | No wildcards in IP addresses |

Settings object:

| Item | Value |
| --- | --- |
| Schema ID | `builtin:dt-javascript-runtime.allowed-outbound-connections` |
| Scope | `environment` |
| `allowedOutboundConnections.enforced` | boolean, `true` limits connections to the list |
| `allowedOutboundConnections.hostList` | set of strings |

Never recommend `enforced: false`. It opens every host for every app, notebook and workflow.

To show a setup hint before the first call, read the object with `settingsObjectsClient.listEffectiveSettingsValues({ schemaId, scope: 'environment' })` from `@dynatrace-sdk/client-settings` (scope `settings:objects:read`) and look at `items[0].value`. Whether `*.example.com` also covers `a.b.example.com` is not documented, so do not block the user because of this check.

If your app offers to add the host (scope `settings:objects:write`), ask the user first. The object holds the whole list: read it, append the host, and write the full value back. Writing only your host removes everyone else's.

## Recipe: secure REST integration

The files `shared/result.ts` and `ui/app/components/Tickets.tsx` are in [app-functions](app-functions.md#validate-input-and-report-errors).

### 1. Scopes

Add `app-settings:objects:read` (read the connection) and `app-settings:objects:write` (create and edit connections) to `app.scopes`, each with a `comment`.

### 2. Connection schema

`settings/schemas/ticket-connection.schema.json`:

```json
{
  "$schema": "https://developer.dynatrace.com/docs-assets/schema_strict_apps.json",
  "dynatrace": "1", "schemaId": "ticket-connection", "version": "1.0.0",
  "displayName": "Ticket system connections", "description": "Credentials for the ticket system",
  "summaryPattern": "{name}",
  "multiObject": true, "maxObjects": 100, "ordered": false, "ownerBasedAccessControl": true,
  "properties": {
    "name": {
      "displayName": "Connection name", "description": "A unique name for this connection", "type": "text",
      "nullable": false, "default": "", "forceSecretResubmission": false,
      "constraints": [{"type": "LENGTH", "minLength": 1, "maxLength": 50, "customMessage": "Use 1 to 50 characters"}]
    },
    "url": {
      "displayName": "URL", "description": "Base URL of the ticket system", "type": "text",
      "subType": "url", "nullable": false, "default": "", "forceSecretResubmission": true,
      "constraints": [{"type": "PATTERN", "pattern": "^https://.*[^/]$", "customMessage": "The URL must start with https:// and must not end with a slash"}]
    },
    "token": {
      "displayName": "API token", "description": "Token with read access to tickets", "type": "secret",
      "nullable": false, "default": ""
    }
  },
  "constraints": [
    {"type": "SECRET_RESUBMISSION", "checkAllProperties": false, "customMessage": "Enter the token again to save the changed URL."}
  ],
  "schemaConstraints": [
    {"type": "UNIQUE", "uniqueProperties": ["name"], "customMessage": "A connection with this name already exists."}
  ]
}
```

- `ownerBasedAccessControl: true` gives each connection an owner, who can share it.
- `forceSecretResubmission: true` on `url` stops an editor from pointing a stored token at another host. It needs the `SECRET_RESUBMISSION` constraint, otherwise the schema is rejected. Set it on every field that decides where or how the secret is sent.
- Without your own constraint, every property change asks for the secret again. Limits: 100 KiB per schema, 1 MiB for the `settings` folder.

Local development needs mock data and a plugin. See [storage-and-state](storage-and-state.md).

### 3. Shared types and HTTP helper

Import the types in the UI only after you set `rootDir` as described in [app-functions](app-functions.md#share-types-with-the-ui).

```ts
// shared/tickets.ts
export type ListTicketsInput = { connectionId: string; project: string };
export type Ticket = { id: string; title: string; status: string };
export type TicketList = { tickets: Ticket[]; truncated: boolean };
```

```ts
// shared/request-json.ts
import { FunctionError } from './result';

interface RequestJsonOptions {
  headers?: Record<string, string>;
  /** Epoch milliseconds after which no further attempt starts. */
  deadline: number;
  timeoutMs?: number;
  maxAttempts?: number;
}

const RETRYABLE = new Set([429, 502, 503, 504]);
const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

function retryAfterMs(response: Response): number | undefined {
  const header = response.headers.get('retry-after');
  if (!header) return undefined;
  const seconds = Number(header);
  if (Number.isFinite(seconds)) return Math.max(0, seconds * 1000);
  const date = Date.parse(header);
  return Number.isNaN(date) ? undefined : Math.max(0, date - Date.now());
}

const timeoutError = () => new FunctionError({ code: 'TIMEOUT', message: 'The external service did not answer in time.' });

function toFunctionError(response: Response): FunctionError {
  const { status } = response;
  if (status === 401 || status === 403) {
    return new FunctionError({ code: 'UNAUTHORIZED', message: 'The external service rejected the stored credentials.' });
  }
  if (status === 404) return new FunctionError({ code: 'NOT_FOUND', message: 'The external service does not know this resource.' });
  if (status !== 429) return new FunctionError({ code: 'UPSTREAM_ERROR', message: `The external service answered with HTTP ${status}.` });
  const retryAfterSeconds = Math.ceil((retryAfterMs(response) ?? 60_000) / 1000);
  return new FunctionError({ code: 'RATE_LIMITED', message: 'The external service is rate limiting requests.', retryAfterSeconds });
}

async function parseJson(response: Response, host: string): Promise<unknown> {
  const text = await response.text(); // a timeout while reading stays retryable
  try {
    return JSON.parse(text) as unknown;
  } catch {
    throw new FunctionError({ code: 'UPSTREAM_ERROR', message: `${host} did not answer with JSON.` });
  }
}

/** GET with timeout, bounded retries and error mapping. Use it for idempotent requests only. */
export async function requestJson(url: URL, options: RequestJsonOptions): Promise<unknown> {
  const { headers, deadline, timeoutMs = 10_000, maxAttempts = 3 } = options;

  for (let attempt = 1; ; attempt++) {
    const remaining = deadline - Date.now();
    if (remaining <= 0) throw timeoutError();

    let response: Response | undefined;
    try {
      response = await fetch(url, {
        headers: { accept: 'application/json', ...headers },
        redirect: 'error', // never replay credentials against another host
        signal: AbortSignal.timeout(Math.min(timeoutMs, remaining)),
      });
      if (response.ok) return await parseJson(response, url.host);
    } catch (error) {
      if (error instanceof FunctionError) throw error;
      // Timeout, DNS failure, host not on the allowlist or TLS error. Log the host, not the full URL.
      console.warn(`GET ${url.host} attempt ${attempt} failed: ${error instanceof Error ? error.name : 'unknown'}`);
      if (attempt >= maxAttempts) {
        if (error instanceof Error && error.name === 'TimeoutError') throw timeoutError();
        throw new FunctionError({
          code: 'UPSTREAM_ERROR',
          message: `Could not reach ${url.host}. Check that the host is allowed under External requests.`,
        });
      }
    }

    if (response && !response.ok) {
      await response.body?.cancel();
      if (!RETRYABLE.has(response.status) || attempt >= maxAttempts) throw toFunctionError(response);
    }

    const backoff = Math.min(1000 * 2 ** (attempt - 1), 8000) * (0.5 + Math.random() / 2);
    const wait = (response && retryAfterMs(response)) ?? backoff;
    if (Date.now() + wait >= deadline) throw response ? toFunctionError(response) : timeoutError();
    await sleep(wait);
  }
}
```

### 4. Function

```ts
// api/list-tickets.function.ts
import { appSettingsObjectsClient, isErrorResponseError } from '@dynatrace-sdk/client-app-settings-v2';
import { requestJson } from '../shared/request-json';
import { FunctionError, toResult, type Result } from '../shared/result';
import type { ListTicketsInput, Ticket, TicketList } from '../shared/tickets';

const MAX_PAGES = 20;
const BUDGET_MS = 45_000; // well below the 120 s platform limit and the 60 s local default

function parseInput(payload: unknown): ListTicketsInput {
  const { connectionId, project } = (payload ?? {}) as Partial<Record<keyof ListTicketsInput, unknown>>;
  if (typeof connectionId !== 'string' || connectionId === '' || connectionId.length > 1000) {
    throw new FunctionError({ code: 'INVALID_INPUT', message: 'connectionId is required.' });
  }
  if (typeof project !== 'string' || !/^[A-Z][A-Z0-9]{1,9}$/.test(project)) {
    throw new FunctionError({ code: 'INVALID_INPUT', message: 'project must be a project key such as OPS.' });
  }
  return { connectionId, project };
}

async function loadConnection(objectId: string): Promise<{ url: string; token: string }> {
  try {
    const { value } = await appSettingsObjectsClient.getAppSettingsObjectByObjectId({ objectId });
    const url: unknown = value?.url;
    const token: unknown = value?.token;
    if (typeof url === 'string' && url.startsWith('https://') && typeof token === 'string') {
      return { url, token };
    }
  } catch (error) {
    if (!isErrorResponseError(error)) throw error;
  }
  throw new FunctionError({ code: 'NOT_CONFIGURED', message: 'The connection does not exist or is not shared with you.' });
}

function parsePage(body: unknown): { items: Ticket[]; nextCursor?: string } {
  const { items, nextCursor } = (body ?? {}) as { items?: unknown; nextCursor?: unknown };
  if (!Array.isArray(items)) {
    throw new FunctionError({ code: 'UPSTREAM_ERROR', message: 'The external service returned an unexpected format.' });
  }
  return {
    // Pick the fields the UI needs. Do not pass the raw answer through.
    items: (items as Record<string, unknown>[]).map(({ id, title, status }) => ({
      id: String(id), title: String(title), status: String(status),
    })),
    nextCursor: typeof nextCursor === 'string' && nextCursor !== '' ? nextCursor : undefined,
  };
}

export default async function (payload: unknown): Promise<Result<TicketList>> {
  return toResult(async () => {
    const { connectionId, project } = parseInput(payload);
    const connection = await loadConnection(connectionId);
    const deadline = Date.now() + BUDGET_MS;

    const tickets: Ticket[] = [];
    let cursor: string | undefined;
    for (let page = 0; page < MAX_PAGES; page++) {
      const url = new URL(`${connection.url}/api/v1/tickets`);
      url.searchParams.set('project', project);
      url.searchParams.set('limit', '100');
      if (cursor) url.searchParams.set('cursor', cursor);

      const body = await requestJson(url, { headers: { authorization: `Bearer ${connection.token}` }, deadline });
      const { items, nextCursor } = parsePage(body);
      tickets.push(...items);
      cursor = nextCursor;
      if (!cursor) break;
    }
    return { tickets, truncated: cursor !== undefined };
  });
}
```

Why it is built this way:

- The UI sends only the connection ID. URL and token never pass through the browser.
- The target host comes from the stored connection, never from the payload. A URL in the payload would let a caller send the token anywhere.
- Every user value goes through `URLSearchParams` or `encodeURIComponent`.
- The function returns selected fields, not the raw upstream body. `truncated` tells the UI that more data exists.

Call it with the `Tickets` component from [app-functions](app-functions.md#hook).

## Credential vault variant

Scope: `credential-vault:entries:read`.

```ts
// api/ping-service.function.ts
import {
  credentialVaultEntriesClient,
  type CredentialsDetailsTokenResponseElement,
} from '@dynatrace-sdk/client-credential-vault';

export default async function (payload: { credentialId?: unknown } = {}) {
  const { credentialId } = payload;
  if (typeof credentialId !== 'string' || !/^CREDENTIALS_VAULT-[A-Z0-9]{16}$/.test(credentialId)) {
    return { ok: false, message: 'Select a credential.' };
  }
  const entry: CredentialsDetailsTokenResponseElement =
    await credentialVaultEntriesClient.getCredentialVaultEntryDetails({ entryId: credentialId });
  if (!entry.token) {
    return { ok: false, message: 'The selected credential is not a token.' };
  }
  const response = await fetch('https://api.example.com/v1/ping', {
    headers: { authorization: `Bearer ${entry.token}` },
    signal: AbortSignal.timeout(10_000),
  });
  return { ok: response.ok, message: `HTTP ${response.status}` };
}
```

- The vault entry must have the `AppEngine` scope (`APP_ENGINE` in the API). Ad hoc code in Workflows or Notebooks additionally needs `allowContextlessRequests` on the entry.
- `ownerAccessOnly: true` limits an entry to its owner. Other users of your app then get an error.
- Response types: `CredentialsDetailsTokenResponseElement` (`token`), `CredentialsDetailsUsernamePasswordResponseElement` (`username`, `password`), `CredentialsDetailsCertificateResponseElement`.
- Use `@dynatrace-sdk/client-credential-vault`, as the current docs do, not the classic environment client. Store the entry ID in app settings, not in code.

## Timeouts, retries, pagination

| Topic | Rule |
| --- | --- |
| Timeout | Always pass `signal: AbortSignal.timeout(ms)`. `fetch` has no useful default, and a hanging call uses up the 120 seconds. |
| Total budget | Track a deadline across all pages and retries. Stay well below 120 seconds so that you can still return a clear error. |
| Retry | Only idempotent requests, only 429, 502, 503, 504 and network errors, at most 3 attempts, exponential backoff with jitter |
| `POST` | Do not retry, unless the API supports an idempotency key |
| 429 | Honor `Retry-After` (seconds or HTTP date). If the wait exceeds the budget, return `RATE_LIMITED` with `retryAfterSeconds` and let the UI offer a retry. |
| Pagination | Cap the pages. Build the next URL from a cursor. If the API returns a full `next` URL, check that its origin equals the connection's origin before you send the token. |
| Parallel calls | Batches of about 5. More causes DNS errors and 429. |
| Redirects | `redirect: 'error'` for requests with credentials |

Dynatrace platform APIs also answer 429 (caused by the client) and 503 (overload) with a `retry-after` header and `error.retryAfterSeconds` in the body.

## Error mapping

`requestJson` and `loadConnection` above map upstream failures to the codes of `Result`. Turn each code into an instruction in the UI:

- `NOT_CONFIGURED`: create the connection, or ask its owner to share it.
- `UNAUTHORIZED` (upstream 401 or 403): check the token in the connection.
- `RATE_LIMITED`: try again after `retryAfterSeconds`.
- `TIMEOUT`, `UPSTREAM_ERROR`: the service is slow, broken or unreachable. A host that is missing on the allowlist surfaces as a failed `fetch`, not as an HTTP status, so name the host for the administrator.

## Private networks with EdgeConnect

EdgeConnect is a container that you run inside a private network. It forwards requests from the Dynatrace runtime to internal hosts.

1. Create an EdgeConnect configuration with a name (RFC 1123, at most 50 characters) and host patterns.
2. Deploy the container with the OAuth client ID, secret and resource from step 1. The secret is shown only once.
3. Call the internal host with a normal `fetch('https://tickets.internal.example.com/...')`. The function code does not change.

A host pattern is an IP address or a domain name. A wildcard is allowed only as the leftmost label, followed by at least two labels. The most specific matching pattern wins.

To diagnose routing, call `edgeConnectClient.getMatchedEdgeConnects({ url })` from `@dynatrace-sdk/client-app-engine-edge-connect` (scope `app-engine:edge-connects:read`). `matched` is undefined when no EdgeConnect serves the URL.

Creating one through the API needs `app-engine:edge-connects:write`. If Dynatrace should generate the OAuth client, it also needs `oauth2:clients:manage`. Most apps should link to the administrator documentation (https://dt-url.net/edge-connect) instead. All methods are in `sdk-api/client-app-engine-edge-connect.md`.

The developer docs do not say whether hosts behind EdgeConnect must also be on the allowlist. Test this in the target environment.

## Connections for workflows

A **connector** is the integration type. A **connection** is one named object of its settings schema. Workflow actions store only the connection's object ID. The package `@dynatrace/connectors-management` provides the management UI. The template does not include it: run `npm install @dynatrace/connectors-management @dynatrace-sdk/addons react-hook-form`.

Schema requirements: `multiObject: true`, `ordered: false`, `ownerBasedAccessControl: true`, and a schema-level `UNIQUE` constraint on `name`. The schema above meets them.

### Manifest

The Workflows app opens your form through two reserved add-on intents. Merge this into `app` in `app.config.json`, and add `create-connection` in the same way without `dt.settings.object_id` (fragment):

```json
{
  "intents": {
    "edit-connection": {
      "addonMode": "overlay",
      "description": "Edit a ticket system connection", "addonConfig": { "size": { "height": 520 } },
      "properties": {
        "dt.settings.schema": { "required": false, "schema": { "type": "string" } },
        "dt.settings.object_id": { "required": true, "schema": { "type": "string" } }
      }
    }
  },
  "settings": {
    "ticket-connections": { "name": "Ticket system connections", "schemaIds": ["ticket-connection"] }
  }
}
```

Scopes for the management UI: `app-settings:objects:read`, `app-settings:objects:write`, `app-settings:objects:admin`, `iam:users:read` and `iam:groups:read`.

### Intent routes

Register `/intent/create-connection` and `/intent/edit-connection` in the router. Both render the same form. The create route is this component without `connectionId` (fragment, adapted from the docs):

```tsx
// ui/app/intents/EditConnectionIntent.tsx
import React from 'react';
import { ConnectionSettingFormIntent } from '@dynatrace/connectors-management';
import { resolveAddon } from '@dynatrace-sdk/addons';
import { getIntent } from '@dynatrace-sdk/navigation';
import { TicketConnectionForm } from '../components/TicketConnectionForm';

export const EditConnectionIntent = () => {
  const objectId: unknown = getIntent()?.getProperty('dt.settings.object_id');
  if (typeof objectId !== 'string' || !objectId) return null;
  return (
    <ConnectionSettingFormIntent onClose={resolveAddon} schemaId="ticket-connection" connectionId={objectId}>
      {({ mode }) => <TicketConnectionForm mode={mode} />}
    </ConnectionSettingFormIntent>
  );
};
```

### Form contract

`TicketConnectionForm` renders the fields only. The wrapper owns the form state, saving and closing.

- `mode` is `'CREATE' | 'EDIT' | 'VIEW'`. The package exports no type for it. Make fields read-only in `VIEW`.
- Get `control` with `useFormContext()` from `react-hook-form` and wrap each field in `Controller`.
- Repeat the schema constraints as rules.
- Use `SecretInput` for the token. In `EDIT`, pass `value={null}` until the user changes it, so that an existing secret is kept.
- If `url` changed in `EDIT`, require the token again. Otherwise saving fails because of the resubmission constraint.
- Strato inputs need `ref={(rf) => ref(rf?.inputRef)}` for focus handling. See [forms](forms.md).

### Overview in Settings

Show a table with create, edit and delete actions in a settings widget, for example `settings/ticket-connections.widget.tsx`. Inside `<AppRoot>`, render `<ToastContainer />` and `<ConnectionOverview schemaId="ticket-connection" defaultValues={{ url: '...' }}>` with the same `({ mode }) => <TicketConnectionForm mode={mode} />` child. The table needs a full-height layout: make `main` and its parent flex columns, and give the parent `height: 100vh`.

### Connection problems

| Symptom | Fix |
| --- | --- |
| "Connections cannot be displayed: owner is missing" | Add `"ownerBasedAccessControl": true` and redeploy |
| Saving asks to re-enter the token | Expected after a URL change. Match the rule in the form. |
| "You'll need some additional permissions to create connections" | The user lacks `app-settings:objects:write` for the schema, or a scope is missing in the manifest |
| The edit overlay is empty | `dt.settings.object_id` is not declared as required, or the caller did not pass it |

How an action uses the connection is described in [workflow-actions](workflow-actions.md).

## Sources

- https://developer.dynatrace.com/develop/guides/app-functions/allow-outbound-connections/
- https://developer.dynatrace.com/develop/guides/data/access-external-apis/ and `store-app-settings/`
- https://developer.dynatrace.com/develop/guides/security/manage-secrets/
- https://developer.dynatrace.com/develop/guides/workflows/manage-connections/
- https://developer.dynatrace.com/develop/platform-services/core-concepts/error-handling/
- https://developer.dynatrace.com/develop/sdks/client-app-engine-edge-connect/
- https://docs.dynatrace.com/docs/dynatrace-api/environment-api/settings/schemas/builtin-dt-javascript-runtime-allowed-outbound-connections (schema version 1.0.6)

Verified 2026-12-28 against `@dynatrace-sdk/client-app-settings-v2` 1.3.2, `client-credential-vault` 1.1.1, `client-settings` 2.0.1, `client-app-engine-edge-connect` 1.7.1. `@dynatrace/connectors-management` 1.0.0: the snippets were type-checked, not run.
