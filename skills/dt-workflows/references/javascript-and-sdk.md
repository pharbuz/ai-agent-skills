# Run JavaScript and the Dynatrace SDK

Action: `dynatrace.automations:run-javascript`, input key `script`. Not available in simple workflows.

## Contract

- The script must `export default` an (async) function. Its return value is the task result
  (JSON-serializable, ≤ 6 MB minus log size). `console.log` output goes to the task log.
- Runtime limits: 120 s per invocation, 256 MB memory (AppEngine function runtime). App function
  I/O is documented as 5 MB in the runtime reference vs 6 MB task result in Workflows — keep
  results well below 5 MB.
- No app context: `@dynatrace-sdk/platform/app-environment` and `@dynatrace-sdk/navigation` are
  not available.
- Jinja is **not** evaluated inside the script. Read context through the SDK.
- `ex.event()` is a method; `ex.params` / `ex.input` are properties (per SDK reference).
- Entry-point parameters documented on the Run JavaScript page: `{ executionId, actionExecutionId, loopItemValue }`.
  Some older examples (and Terraform docs) use `{ execution_id }`. Prefer calling `execution()`
  without arguments, which resolves the current execution.

## Workflow context (`@dynatrace-sdk/automation-utils`)

```javascript
import { execution, result, actionExecution } from '@dynatrace-sdk/automation-utils';

export default async function () {
  const ex = await execution();            // current workflow execution
  const event = ex.event();                // trigger event (event-triggered workflows)
  const params = ex.params;                // runtime params, if any
  const previous = await result('query_errors'); // a predecessor's result
  const { loopItem } = await actionExecution();  // current loop item, if looping
  return {
    problemId: event?.['display_id'] ?? null,
    errorCount: previous?.records?.length ?? 0,
    item: loopItem ?? null,
  };
}
```

Also exported: constants `executionId`, `actionExecutionId`, `taskName`, `workflowId`, and
helpers `getExecutionLink`, `getTaskExecutionLink`, `getWorkflowLink`.

Read any task result by ID (not only predecessors):

```javascript
import { executionsClient } from '@dynatrace-sdk/client-automation';

export default async function ({ executionId }) {
  return executionsClient.getTaskExecutionResult({ executionId, id: 'my_task' });
}
```

## Calling Dynatrace APIs

- Use SDK clients (`@dynatrace-sdk/client-*`) or `fetch` with a **relative** path such as
  `/platform/...` or `/api/v2/...`; authentication is attached automatically. Do not set an
  `Authorization` header yourself.
- Calls run with the actor's permissions; add the needed scopes to the actor and to Workflows
  authorization settings.

```javascript
import { eventsClient, EventIngestEventType } from '@dynatrace-sdk/client-classic-environment-v2';

export default async function () {
  await eventsClient.createEvent({
    body: {
      eventType: EventIngestEventType.CustomInfo,
      title: 'Workflow checkpoint reached',
      properties: { source: 'dt-workflows' },
    },
  });
  return { ingested: true };
}
```

## Calling external systems

- Absolute URLs require the host in Settings > General > External requests.
- Third-party ESM modules can be imported by URL (combined size ≤ 6 MB), e.g.
  `import xml2js from 'https://esm.sh/xml2js@0.6.2';` — the host must be allowed too.
- Hosts in private networks: some connectors (Jira, Kubernetes, Red Hat Ansible) document
  EdgeConnect; plain Run JavaScript needs a host reachable from Dynatrace SaaS.

## Secrets: credential vault only

```javascript
import { credentialVaultEntriesClient } from '@dynatrace-sdk/client-credential-vault';

export default async function () {
  const credential = await credentialVaultEntriesClient.getCredentialVaultEntryDetails({
    entryId: '<CREDENTIAL_VAULT_ENTRY_ID>',
  });
  const response = await fetch('https://<EXTERNAL_HOST>/api/status', {
    headers: { 'X-API-Key': credential.token },
  });
  // Never return or log the credential.
  return { status: response.status };
}
```

Requirements: actor has `credential-vault:entries:read` (and, if the actor is not a service
user, the same permission under **Secondary permissions** in Workflows authorization settings);
credential scope **AppEngine**; **Allow access without app context** on; actor has access to the
credential. `credentialVaultEntriesClient` replaces the older `credentialVaultClient`.

## Runtime environment

- Web APIs: `fetch`, `URL`, `crypto`, streams, `TextEncoder`/`TextDecoder`, timers, etc.
- Node compatibility modules: `assert`, `buffer`, `crypto` (partial), `events`, `http`/`https`
  (client only), `path`, `perf_hooks`, `querystring`, `stream`, `string_decoder`, `timers`,
  `url`, `util`, `zlib` (no brotli). `process` and `fs` are stubs that throw. No WebSocket.
  `eval` / `new Function` are deprecated.
- `sdkMajorVersions` (action input) pins SDK package major versions. Tasks that omit it default
  to the **oldest** available major version — set it explicitly in as-code definitions; copy the
  value structure from an exported task.

## SDK error handling

SDK clients throw `ClientRequestError` (base class for HTTP errors, also for unexpected
response codes). Each client package exports type guards, documented example:

```javascript
import { isClientRequestError } from '@dynatrace-sdk/client-document';
```

Catch, inspect, then either rethrow (task Error → `NOK` branch) or return a structured result
and let a successor's condition decide.

## Patterns

- Fail deliberately: `throw new Error('reason')` → task Error → `NOK` branch runs.
- Keep results small; return IDs and counts, not full payloads.
- Make scripts idempotent — retries rerun the whole function.
