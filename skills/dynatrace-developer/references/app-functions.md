# App functions

How to write, call, limit and debug the backend of a Dynatrace app: TypeScript functions in `api/` that run in the Dynatrace JavaScript runtime. For calls to third-party systems, continue with [external-integrations](external-integrations.md).

## Contents

- [When to use one](#when-to-use-one)
- [Create a function](#create-a-function)
- [Signature, input and output](#signature-input-and-output)
- [Share types with the UI](#share-types-with-the-ui)
- [Validate input and report errors](#validate-input-and-report-errors)
- [Call from the UI](#call-from-the-ui)
- [Call from elsewhere](#call-from-elsewhere)
- [HTTP status codes](#http-status-codes)
- [JavaScript runtime](#javascript-runtime)
- [Limits](#limits)
- [Long or heavy work](#long-or-heavy-work)
- [Scheduling](#scheduling)
- [Function executor](#function-executor)
- [Logs, traces and debugging](#logs-traces-and-debugging)
- [Common failures](#common-failures)
- [Sources](#sources)

## When to use one

| Need | Where |
| --- | --- |
| DQL query, documents, app state, settings | UI code with `@dynatrace-sdk/react-hooks` or the SDK clients. No function needed. |
| HTTP call to a non-Dynatrace host | Function. The browser blocks it, because `connect-src` cannot be extended. |
| Anything that reads a secret | Function. Never return the secret to the UI. |
| Heavy processing or joining several sources | Function, if the data fits the limits below. |
| Logic that workflows, agents or API callers must share with the UI | Function. |

A function is not a privilege boundary against the user. It runs with the calling user's permissions intersected with the app's scopes, and that user can call it directly with any payload.

## Create a function

```bash
npx dt-app function create list-tickets
```

| Rule | Detail |
| --- | --- |
| File name | `api/<name>.function.ts`. dt-app 1.24.0 collects only `api/**/*.function.ts`. The docs say "every TypeScript file", but a file without the `.function.ts` suffix is not deployed. |
| Test files | `*.test.ts` and `*.spec.ts` are ignored. |
| URL | `/api/<name>`. Subfolders become part of the name: `api/tickets/list.function.ts` is `/api/tickets/list`. Create these by hand, because `dt-app function create` rejects a slash. |
| Allowed names | ASCII letters, digits, `_`, `.`, `-`. Start with a letter or `_`. Do not end with `-` or `.`. |
| Name clashes | A function and a workflow action cannot share a name. The build fails. |
| Helpers | Put them in `shared/` or any file without the suffix, and import them. Everything is bundled. |
| Registration | None. Functions are found on disk. Only `scopes` go into `app.config.json`. |

## Signature, input and output

Export one default function, sync or async. Its only parameter is the parsed request body.

```ts
// api/hello.function.ts
export default async function (payload: unknown = undefined) {
  return { message: 'Hello world' };
}
```

- Query string parameters and request headers never reach the function. Put all input in the body.
- Calls use `GET` (no body, `payload` is `undefined`) or `POST` (JSON body). The local server answers other methods with 405.
- The return value goes through `JSON.stringify`. Circular references and `BigInt` fail with "Failed to serialize result to JSON". `Date` becomes a string, `undefined` arrives as `null`.
- Return plain data. A returned `Response` object is not unwrapped: in the local runtime it arrives as `{}`, so you cannot set a status code or headers this way.
- Strings, numbers and booleans are sent as `text/plain`. Read strings with `responseType: 'text'`.
- Binary responses are not supported. Base64 inside JSON works, within the size limit.

## Share types with the UI

Two layouts work. For types only, put the file in `ui/` and use `import type` in the function; no configuration change is needed (the reference app does this). For code that both sides run, such as validation, use a root `shared/` folder. The scaffolded `ui/tsconfig.json` has `"rootDir": "."`, so a UI import from `../shared` fails `dt-app build` with TS6059. Change this one option (fragment):

```json
{
  "compilerOptions": { "rootDir": ".." }
}
```

The linter also needs a `tsconfig.json` in `shared/`, otherwise it reports that the files were "not found by the project service":

```json
{
  "extends": "../api/tsconfig.json"
}
```

Types do not validate anything at runtime. The function must still check its payload.

## Validate input and report errors

A thrown error always reaches the caller as HTTP 540 with the generic message "Execution crashed". The caller cannot see your message. So return expected failures as data, and let only bugs throw.

```ts
// shared/result.ts
export type ErrorCode =
  | 'INVALID_INPUT'
  | 'NOT_CONFIGURED'
  | 'UNAUTHORIZED'
  | 'NOT_FOUND'
  | 'RATE_LIMITED'
  | 'TIMEOUT'
  | 'UPSTREAM_ERROR';

export interface AppError {
  code: ErrorCode;
  message: string; // safe to show to the user
  retryAfterSeconds?: number;
}

export type Result<T> = { ok: true; data: T } | { ok: false; error: AppError };

export class FunctionError extends Error {
  constructor(readonly detail: AppError) {
    super(detail.message);
    this.name = 'FunctionError';
  }
}

/** Runs the handler and turns expected failures into data. Unexpected errors still crash with 540. */
export async function toResult<T>(handler: () => Promise<T>): Promise<Result<T>> {
  try {
    return { ok: true, data: await handler() };
  } catch (error) {
    if (error instanceof FunctionError) {
      return { ok: false, error: error.detail };
    }
    throw error;
  }
}
```

Usage (fragment):

```ts
// api/get-ticket.function.ts
export default async function (payload: unknown): Promise<Result<Ticket>> {
  return toResult(async () => {
    const { id } = (payload ?? {}) as { id?: unknown };
    if (typeof id !== 'string' || !/^[A-Z]+-\d+$/.test(id)) {
      throw new FunctionError({ code: 'INVALID_INPUT', message: 'id must look like OPS-12.' });
    }
    return loadTicket(id);
  });
}
```

- Accept `unknown`, then check type, length and format. A schema library such as `zod` is fine if you add it as a dependency yourself.
- Keep messages safe to display: no tokens, URLs with query strings, stack traces or raw upstream bodies.
- A complete function with settings, pagination and retries is in [external-integrations](external-integrations.md#recipe-secure-rest-integration).

## Call from the UI

### Hook

`useAppFunction` from `@dynatrace-sdk/react-hooks` is the default for reads.

```tsx
// ui/app/components/Tickets.tsx
import React from 'react';
import { useAppFunction } from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { MessageContainer, ProgressCircle } from '@dynatrace/strato-components/content';
import { List } from '@dynatrace/strato-components/typography';
import type { Result } from '../../../shared/result';
import type { ListTicketsInput, TicketList } from '../../../shared/tickets';

export const Tickets = (input: ListTicketsInput) => {
  const { data, error, isLoading, refetch } = useAppFunction<Result<TicketList>>({
    name: 'list-tickets',
    data: input,
  });

  if (isLoading) return <ProgressCircle aria-label="Loading tickets" />;

  const message = error ? 'The app function failed.' : data && !data.ok ? data.error.message : undefined;
  if (message) {
    return (
      <MessageContainer variant="critical">
        <MessageContainer.Title>Tickets could not be loaded</MessageContainer.Title>
        <MessageContainer.Description>{message}</MessageContainer.Description>
        <MessageContainer.Actions>
          <Button onClick={() => refetch().catch(() => undefined)}>Retry</Button>
        </MessageContainer.Actions>
      </MessageContainer>
    );
  }
  if (!data?.ok) return null;

  return (
    <List>
      {data.data.tickets.map((ticket) => (
        <React.Fragment key={ticket.id}>{ticket.title}</React.Fragment>
      ))}
    </List>
  );
};
```

| Parameter or result | Meaning |
| --- | --- |
| `name` | Path below `/api/`, without a suffix |
| `data` | Payload. Falsy values send a `GET` without a body, so `0`, `''` and `false` are lost. Wrap them in an object. |
| `responseType` | `'json'` (default) or `'text'` |
| Second argument | `{ autoFetch, autoFetchOnUpdate, onError? }`. Both flags default to `true`; pass both when you pass the object. |
| Result | `data`, `error`, `isLoading`, `isError`, `isSuccess`, `status`, `refetch`, `cancel` |

- `refetch()` returns a promise that **rejects** when the call fails, in addition to setting `error`. Add `.catch(() => undefined)`, because `void refetch()` leaves an unhandled rejection. `refetch` of `useDql` does not reject.
- The hook refetches when `JSON.stringify(data)` changes, so inline objects are safe. It does not refetch when only `name` changes.
- `isSuccess` is false when the function returns a falsy value such as `0`, `''` or `null`.
- For a click handler or any write, pass `{ autoFetch: false, autoFetchOnUpdate: false }` and call `refetch()`, or use `functions.call`.

### Imperative call

```ts
// ui/app/api/create-ticket.ts
import { functions } from '@dynatrace-sdk/app-utils';

export async function createTicket(title: string, abortSignal?: AbortSignal): Promise<unknown> {
  try {
    const response = await functions.call('create-ticket', { data: { title }, abortSignal });
    return await response.json();
  } catch (error) {
    if (error instanceof Error && error.cause instanceof Response) {
      const { status } = error.cause;
      if (status === 429) throw new Error('Too many requests. Try again in a moment.', { cause: error });
      if (status === 541) throw new Error('The function ran out of time or memory.', { cause: error });
    }
    throw error;
  }
}
```

`functions.call(name, { data, abortSignal })` returns a `Response`. It throws for every status outside 2xx, with the original `Response` in `error.cause`.

## Call from elsewhere

| Caller | How |
| --- | --- |
| Run JavaScript task in Workflows, code in Notebooks | `functions.call('<app-id>', '<name>', data)` from `@dynatrace-sdk/adhoc-utils`, or `fetch('/apps/<app-id>/api/<name>')` |
| Another function of the same app | Import the shared code. Do not make an HTTP call. |
| A function of another app | Not possible. Use an intent or a workflow. |
| Outside the platform | `https://abc12345.apps.dynatrace.com/platform/app-engine/app-functions/v1/apps/<app-id>/api/<name>` with a bearer token |

An external caller needs an OAuth client (client credentials flow) or a platform token. `app-engine:apps:run` is always required, plus every scope that the function uses.

```bash
curl --request POST 'https://abc12345.apps.dynatrace.com/platform/app-engine/app-functions/v1/apps/my.ref.app/api/list-tickets' \
  --header "Authorization: Bearer $DT_TOKEN" \
  --header 'Content-Type: application/json' \
  --data '{"connectionId":"<object-id>","project":"OPS"}'
```

Get `$DT_TOKEN` from `https://sso.dynatrace.com/sso/oauth2/token` with `grant_type=client_credentials`, `client_id`, `client_secret` and a space-separated `scope`. The token in the documented example expires after 300 seconds.

## HTTP status codes

| Code | Meaning | React by |
| --- | --- | --- |
| 200 | The function returned, including failures you return as data | Check `ok` in your result type |
| 400 | Request rejected | Fix the request |
| 404 | App or function not found | Check name, suffix and deployment |
| 409 | Backend is still being deployed | Retry after a short wait |
| 429 | Too many concurrent requests | Back off, reduce parallel calls |
| 500 | Platform error | Retry once, then report |
| 540 | Uncaught error, unserializable result or event loop error | Read the function logs |
| 541 | Runtime error: timeout or memory exceeded | Split the work |

The error body looks like `{ "error": { "code": 540, "message": "Execution crashed", "details": { "message", "type" } } }`.

## JavaScript runtime

It is neither Node.js nor a browser. All standard JavaScript built-ins and `Intl` exist.

| Area | Available |
| --- | --- |
| Network | `fetch`, `Request`, `Response`, `Headers`, `FormData`, `URL`, `URLSearchParams`, `URLPattern`, `AbortController`, `AbortSignal` |
| Data | `Blob`, `File`, `FileReader`, `atob`, `btoa`, `TextEncoder`, `TextDecoder` and their stream versions, `structuredClone` |
| Streams | `ReadableStream`, `WritableStream`, `TransformStream`. `CompressionStream` and `DecompressionStream` work only in deployed apps, not locally. |
| Crypto | `crypto`, `crypto.subtle` |
| Other | `console`, timers, `performance`, `Event`, `EventTarget`, `reportError` |
| Missing | WebSocket, sockets (TCP or UDP), file system, DOM |

A relative `fetch` URL such as `/platform/...` goes to the Dynatrace platform, which adds authentication. An absolute URL leaves the platform and needs the [allowlist](external-integrations.md#allow-the-host).

### Node.js compatibility

| Status | Modules |
| --- | --- |
| Usable | `assert`, `assert/strict`, `buffer`, `console`, `events`, `path`, `querystring`, `stream`, `stream/consumers`, `stream/promises`, `stream/web`, `timers`, `timers/promises`, `url`, `util` |
| Partly usable | `crypto` (some algorithms, custom certificates and Diffie-Hellman missing), `http` and `https` (client only), `perf_hooks` (no `timerify`, `eventLoopUtilization`, `monitorEventLoopDelay`), `string_decoder` (no `ascii`, `utf16le`, `latin1`), `zlib` (no Brotli) |
| Stubs that throw when called | `process`, `fs`, `fs/promises` |
| Not available | Everything else, for example `net`, `tls`, `dns`, `child_process`, `worker_threads` |

Prefer Web APIs. Before you add an npm package, check that it needs no sockets or file access.

### Deprecated, will be removed

| Deprecated | Replacement |
| --- | --- |
| `window` | `globalThis`. A dependency that touches `window` logs a warning. |
| `eval()`, `new Function()` | Real code. An app can still opt in with `app.functionSandbox["unsafe-eval"] = { "value": true, "comment": "..." }`, which opens the door to remote code execution. |
| Globals `appId`, `tenantId`, `environmentUrl` | `getAppId()`, `getEnvironmentId()`, `getEnvironmentUrl()` from `@dynatrace-sdk/app-environment` |

## Limits

| Limit | Value |
| --- | --- |
| Execution time | 120 seconds |
| Memory | 256 MB |
| Input size | 5 MB |
| Output size | 5 MB |
| Concurrent requests | Limited, number not published. Excess calls get 429. |
| Binary response | Not supported |
| WebSocket | Not supported |
| Calls to functions of other apps | Not supported |
| Calls to the function executor from a function | Not supported |

The local runtime stops after 60 seconds by default (`timeoutSeconds` of `@dynatrace/js-runtime`, which dt-app 1.24.0 does not set). A function that needs 60 to 120 seconds can therefore fail only on your machine.

The function ends when the event loop is empty, not when it returns. An open timer, an unresolved promise or a background task of a library keeps it running until the timeout. Clear intervals and close clients.

## Long or heavy work

1. **Do less.** Aggregate in DQL, select only needed fields, filter at the remote API.
2. **Limit parallel calls.** Unbounded `Promise.all` causes 429 and the DNS error `Device or resource busy (os error 16)`. Use batches of about 5.
3. **Split into steps.** Return a cursor and let the UI call again. Each call has its own 120 seconds.
4. **Use a workflow** for work that must finish without an open browser tab. A task can loop over items and retry. See [workflow-actions](workflow-actions.md).
5. **Cache results** in app state. See [storage-and-state](storage-and-state.md).

Processing in batches:

```ts
// shared/in-batches.ts
export async function inBatches<T, R>(items: T[], size: number, task: (item: T) => Promise<R>): Promise<R[]> {
  const results: R[] = [];
  for (let i = 0; i < items.length; i += size) {
    results.push(...(await Promise.all(items.slice(i, i + size).map(task))));
  }
  return results;
}
```

Functions have no memory between calls that you can rely on. Store progress in app state, documents or Grail.

dt-app and the runtime types also know "resumable" functions (`*.resumable.function.ts` that return `new Resumable(payload)`). The public docs do not describe them. Do not build on them.

## Scheduling

Functions have no built-in schedule. Create a workflow with a time trigger and a Run JavaScript task:

```ts
// Script of a "Run JavaScript" task in Workflows, not an app file
export default async function () {
  const response = await fetch('/apps/my.ref.app/api/sync-tickets');
  if (!response.ok) {
    throw new Error(`sync-tickets failed: HTTP ${response.status}`);
  }
  return response.json();
}
```

- If the function returns failures as data, check `ok` in the script and throw. Otherwise the task stays green.
- The workflow runs as its actor. That user needs the permissions that the function uses.
- Make the function idempotent, because tasks can be retried.
- To offer this from your UI, prefill the workflow with an intent. See [workflow-actions](workflow-actions.md#workflow-intents).

## Function executor

The function executor runs source code that is not part of an app. Notebooks, Dashboards and Workflows use it. Apps rarely need it.

| Item | Value |
| --- | --- |
| Endpoint | `POST /platform/app-engine/function-executor/v1/executions` |
| Scope | `app-engine:functions:run` |
| Body | `sourceCode` (required), `payload` (string), `sdkMajorVersions` (map of package name to major version) |
| Success | 200 with `result`, `logs`, `packageVersions` |
| Failure | 400, 540, 541 |

Never build `sourceCode` from user input. That is remote code execution with the user's permissions.

## Logs, traces and debugging

- `console.log`, `info`, `warn` and `error` print to the terminal in `dt-app dev`. In a deployed app they go to Grail.
- Never log secrets, `Authorization` headers, full payloads or personal data. Everyone with log access can read them.

```dql
fetch logs
| filter dt.app.id == "my.ref.app"
| sort timestamp desc
| limit 100
```

- Traces: open Distributed Tracing and filter `Service` by the app ID and `Endpoint` by the function name. They show outgoing requests and their status.
- Log level and trace reporting: Settings, General, App Monitoring Settings, globally or per app.
- Local test: open `http://localhost:3000/api/<name>` for a `GET`. Restart `dt-app dev` after you change `app.config.json`.
- Unit tests: import the default export and mock `fetch`. See [testing](testing.md).

## Common failures

| Symptom | Cause and fix |
| --- | --- |
| "Refused to connect ... Content Security Policy" | UI code calls an external host. Move the call into a function. |
| 404 for an existing file | The suffix `.function.ts` is missing, or the app was not redeployed. |
| TS6059 "is not under 'rootDir'" | See [Share types with the UI](#share-types-with-the-ui). |
| 540 "Execution crashed" | Uncaught error. Read the logs and return expected failures as data. |
| 540 "Failed to serialize result to JSON" | `BigInt` or a circular reference in the result. |
| 541 although the work is done | Something keeps the event loop alive. |
| `dns error: Device or resource busy (os error 16)` | Host does not exist, or too many parallel requests. |
| 403 from an SDK call | The scope is missing in `app.config.json`, or the user lacks the permission. See [permissions-and-security](permissions-and-security.md). |
| JSON parse error in `useAppFunction` | The function returns a string. Set `responseType: 'text'`. |

## Sources

- https://developer.dynatrace.com/develop/guides/app-functions/ and its subpages
- https://developer.dynatrace.com/develop/reference/javascript-runtime/
- https://developer.dynatrace.com/develop/platform-services/services/app-engine/
- https://developer.dynatrace.com/develop/test-and-troubleshoot/troubleshoot/troubleshoot-app-functions/
- https://developer.dynatrace.com/develop/test-and-troubleshoot/troubleshoot/monitor-dynatrace-apps/
- https://developer.dynatrace.com/develop/guides/access-platform-apis-from-outside/
- https://docs.dynatrace.com/latest/reference/app-development/platform-app-engine-function-executor-v1/function-execution-post

Verified 2026-12-28 against dt-app 1.24.0, `@dynatrace/js-runtime` 1.134.0 (local runs), `@dynatrace-sdk/react-hooks` 1.15.4, `@dynatrace-sdk/app-utils` 1.0.2.
