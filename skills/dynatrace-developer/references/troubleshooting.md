# Troubleshooting Dynatrace apps

Maps symptoms to causes and fixes for installing, developing, running and deploying a Dynatrace app, and lists the debugging tools for each layer.

## Contents

- [Triage order](#triage-order)
- [Install, Node.js and ports](#install-nodejs-and-ports)
- [Network, proxy and authentication](#network-proxy-and-authentication)
- [Dev server and browser](#dev-server-and-browser)
- [Build, types and imports](#build-types-and-imports)
- [Scopes and 403 responses](#scopes-and-403-responses)
- [DQL queries](#dql-queries)
- [App functions](#app-functions)
- [Content Security Policy](#content-security-policy)
- [Blank page and routing](#blank-page-and-routing)
- [Intents](#intents)
- [Deployment](#deployment)
- [Debugging tools](#debugging-tools)
- [Monitor a deployed app](#monitor-a-deployed-app)
- [Sources](#sources)

## Triage order

1. Read the full error in the terminal and in the browser console.
2. Run `npx dt-app info`. It prints CLI, Node.js, npm and OS versions, the previous command and the log file path.
3. Re-run the failing command with `--verbose`. Filter with a context, for example `--verbose cli-%`.
4. Read `.dt-app/logs/<date>_log.txt` in the app directory.
5. Split the problem:
   - `npx dt-app build` fails: code or configuration.
   - Build passes, dev fails: network, authentication or browser.
   - Dev works, deployed app fails: CSP, scopes, external-request allowlist or IAM.

## Install, Node.js and ports

| Symptom | Cause | Fix |
| --- | --- | --- |
| Warning to use the officially supported Node.js version | Node major not on the CLI's list. dt-app 1.24.0 names Node 26; the docs still say 24 | Use Node 26, or 24 as in the docs. `DT_APP_SUPPRESS_NODE_WARNING=true` only hides the warning |
| `npm ping` fails | Registry blocked by proxy or firewall | Configure npm's proxy, or unblock `registry.npmjs.org` |
| `SELF_SIGNED_CERT_IN_CHAIN` | Corporate TLS interception | `npm config set cafile /path/to/cert.pem` |
| `dt-app create` cannot fetch templates | GitHub blocked | Download `Dynatrace/dt-app-templates`, then `npx dt-app@latest create --template-dir ./dt-app-templates/templates/default` |
| `react-intl` errors with TypeScript 6 | It may still require TypeScript 5 | Keep the template's `overrides` for `react-intl` in `package.json` |
| `Port 3000 is already in use. Using port ... instead.` | Informational | Set `server.port` or `--port` if you need a fixed port |
| `Could not find any unused port to bind the server to` | Default range 3000-3005 is taken | Stop old dev servers, or set `server.port` |
| Local function calls fail | Port 30000 (function execution) is taken; not configurable | Free the port |
| Login callback fails | Port 5343 (SSO) is blocked; the CLI tries the next port | Allow localhost connections in security software |

## Network, proxy and authentication

Required hosts: `registry.npmjs.org`, `github.com` (templates), `dt-cdn.net`, `sso.dynatrace.com`, and your environment.

Compare curl with Node.js. If only curl works, Node.js is blocked or bypasses the proxy.

```bash
curl -I https://sso.dynatrace.com                      # expect 200
curl -I https://abc12345.apps.dynatrace.com/           # expect 401
curl -I https://abc12345.apps.dynatrace.com/platform/oauth2/authorization/dynatrace-sso   # expect 302
node -e "fetch('https://sso.dynatrace.com').then(r => console.log(r.status))"             # expect 200
node -e "fetch('https://abc12345.apps.dynatrace.com').then(r => console.log(r.status))"   # expect 401
```

| Node.js error | Meaning | Usual culprit |
| --- | --- | --- |
| `ENOTFOUND` | DNS resolution failed | Typo in `environmentUrl`, DNS filtering |
| `ETIMEDOUT` | No response | Firewall, missing proxy |
| `ECONNREFUSED` | Refused by the host or an intermediary | Proxy or firewall |
| `ECONNRESET` | Reset by the client or an intermediary | Firewall |

Proxy for the CLI, in the form `http{s}://{<username>:<password>@}<host>:<port>`:

```bash
export DT_APP_HTTPS_PROXY="http://proxy.example.com:8080"
```

If the value is malformed, the CLI error names `DT_APP_PROXY_URI`; the variable to fix is still `DT_APP_HTTPS_PROXY`.

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Authentication failed! Please check if the scopes you specified are valid...` | A scope in `app.config.json` is misspelled, or the user lacks it | Correct the name, or ask an admin for the permission |
| `Invalid environment URL` | `environmentUrl` is malformed | Use `https://abc12345.apps.dynatrace.com/` |
| CI deploy cannot authenticate | Interactive SSO is unavailable | Set `DT_APP_OAUTH_CLIENT_ID` and `DT_APP_OAUTH_CLIENT_SECRET`; see `deploy-and-release.md` |

## Dev server and browser

Disable browser extensions first; they can interfere with apps.

| Symptom | Browser | Fix |
| --- | --- | --- |
| Endless `No environmentUrl value provided`, page unresponsive | Edge | Allow third-party cookies: `edge://settings/content/cookies` |
| `Failed to read the 'sessionStorage' property from 'Window': Access is denied` | Chrome | Allow third-party cookies: `chrome://settings/cookies` |
| `404 This application doesn't exist` in local development | Chrome | Local network access was blocked. Open `chrome://settings/content/all?searchSubpage=apps.dynatrace.com`, expand the environment, set **Local network access** to Allow |
| Crash with `ResizeObserver loop completed with undelivered notifications` while devtools are open | Firefox | Turn off Enhanced Tracking Protection for the site |
| App does not load | Safari | Serve over HTTPS (below) |
| Scope change has no effect | All | Restart `dt-app dev` |
| Widget edits do not hot-reload | All | `--hmr` covers the app UI, not widgets; reload the page |
| `Styles were unable to be assigned to a file` with `--hmr` | All | Update dt-app; fixed in a later release |
| Works in dev, breaks in production | All | Reproduce with `npx dt-app dev --optimize --prod-preview` (not combinable with `--hmr`) |

### Safari

Safari needs the dev server on HTTPS. Create a certificate **outside** the project directory:

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.crt -sha256 -days 365 -nodes -subj "/CN=localhost"
```

Import `cert.crt` into Keychain Access (login keychain), open it, and set **When using this certificate** to **Always Trust**. Then add to `app.config.json` (fragment):

```json
{
  "server": {
    "https": { "key": "/path/outside/project/key.pem", "cert": "/path/outside/project/cert.crt" }
  }
}
```

If `/platform/...` requests return 404 with `server.https` set, update dt-app to 1.23.0 or later. Never commit the key.

## Build, types and imports

| Symptom | Cause | Fix |
| --- | --- | --- |
| App config validation fails | Unknown or wrongly typed key | Fix it against `.dt-app/app.config.schema.json`; do not bypass with `DT_APP_SKIP_CONFIG_VALIDATION` |
| `dev.fileWatcher.*` "has been removed in dt-app v1.0" | Old setting, still shown in the E2E docs | Delete it |
| Lint: "import from one of the sub packages" | Import from a Strato package root | Use `@dynatrace/strato-components/<category>` |
| Component missing from `strato-components-preview` | It may have moved to the stable package | See `migration.md` and `strato-api/` |
| `no-deprecated` lint error | Deprecated API | Use the replacement named in the `.d.ts` comment |
| Plugin "will be excluded from the esbuild build" (or Vite build) | `--optimize` runs Vite plugins; the default build runs esbuild plugins | Provide the plugin for the toolchain you use |
| `--enable-code-splitting` or `--enable-react-compiler` has no effect | Both need `--optimize` | Add `--optimize` |
| `--enable-react-compiler requires React 19` | Older React | Upgrade React |
| "Failed to build functions": no functions were found | The project has an `api/tsconfig.json`, but no `*.function.ts` | Add a function, or delete the `api/` folder and its scripts |
| Function build rejects an import | Functions can import only `.js`, `.ts`, `.json`, `.txt` | Convert the asset |
| A dependency "references a version that does not exist on your tenant" | The SDK needs a newer platform service | Use the compatible version the message names |

`--no-type-check` helps isolate a bundler problem. Do not ship with it.

## Scopes and 403 responses

Effective permission is the **intersection** of the scopes in `app.config.json` and the signed-in user's IAM permissions.

| Check | How |
| --- | --- |
| Which scope does the call need? | `sdk-api/<package>.md` |
| Is it declared? | `app.scopes`; restart dev or redeploy after a change |
| Does the user have it? | If it works for an admin only, the IAM policy is the problem, not the code |
| What does Grail say is missing? | Error `details.missingScopes` and `details.missingPermissions` |

Show the missing permission to the user instead of a generic error; see `ux-standards.md` and `permissions-and-security.md`.

## DQL queries

| Symptom | Cause | Fix |
| --- | --- | --- |
| Access error, or an empty result, on `fetch logs` although `storage:logs:read` is set | Table access also needs bucket access | Declare `storage:buckets:read` too. With access to only some buckets, the query succeeds with fewer records |
| Syntax error | Invalid DQL | Use `details.syntaxErrorPosition`; try the query in a notebook |
| Exactly 1000 records | `maxResultRecords` defaults to 1000; exceeding it adds a warning notification | Aggregate in DQL, or raise the limit deliberately |
| Incomplete or empty result without an error | Scan limit, sampling, segment or timeframe | Inspect `data.metadata.grail`: `notifications`, `sampled`, `scannedBytes`, `analysisTimeframe` |
| State `RESULT_GONE` | The result is no longer available | Re-run the query |
| Loading never ends, or a request on every render | The parameters change on each render, usually `new Date()` or `Date.now()` in the component | Build the timestamps in state, `useMemo`, or an event handler, or use a relative timeframe in the query |
| Total is too low, or the timeframe selector has no effect | `from:` or `to:` inside the query overrides `defaultTimeframeStart` and `defaultTimeframeEnd` | Remove it from the query, or remove the defaults |
| `9` sorts above `10000`; sums concatenate | `long` values, such as `count()`, arrive as strings | Convert with `Number()`, or sort in DQL |
| Query is cancelled when the tab loses focus | `runInBackground` defaults to `false` | Set `runInBackground: true` |
| Null entry crashes rendering | Low-level `QueryResult.records` can contain `null` | Filter nulls before rendering |

`@dynatrace-sdk/client-query` exports guards such as `isClientRequestError`, `isInsufficientPermission`, `isTooManyRequests` and `isErrorEnvelopeError`. See `dql-in-apps.md`.

## App functions

| HTTP | Meaning | Action |
| --- | --- | --- |
| 400 | Malformed request | Check the payload |
| 404 | App or function not found | Check the name, that the file is called `<name>.function.ts`, and that it is deployed |
| 409 | Backend is still being deployed | Retry shortly |
| 429 | Too many concurrent function requests | Batch calls, reduce polling |
| 500 | Internal error | Check the logs |
| 540 | Your code threw (generic `Execution crashed`), or an event loop error | Check the logs. To send details to the UI, **return** an error object instead of throwing |
| 541 | Runtime limit exceeded | Stay under 120 s and 256 MB |

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Failed to serialize result to JSON` | Circular reference or `BigInt` in the return value | Return plain data; convert `BigInt` to a string |
| Function hangs, then times out | The deployed runtime waits for the event loop to drain: timers, unsettled promises, background work in libraries | Clear timers, settle or abort everything, shut clients down |
| `dns error: Device or resource busy (os error 16)` | Host does not exist, or too many parallel requests | Check the host name; send requests in batches |
| External call is blocked | Host not on the environment's allowlist | Add it in Settings > General > Environment management > External requests (takes up to 10 s). Host only, no protocol or path; wildcard only as the first segment, such as `*.example.com` |
| Payload rejected | Input or output exceeds 5 MB | Page or aggregate the data |
| Library fails at runtime | It uses sockets, the file system or WebSocket | Use a `fetch`-based alternative |
| Binary response is broken | Functions cannot send binary responses | Return an encoded string in JSON |

Request batching (fragment):

```ts
// api/lib/fetch-in-batches.ts
export async function fetchInBatches(urls: string[], batchSize = 5): Promise<unknown[]> {
  const results: unknown[] = [];
  for (let i = 0; i < urls.length; i += batchSize) {
    const batch = urls.slice(i, i + batchSize);
    results.push(...(await Promise.all(batch.map((url) => fetch(url).then((r) => r.json() as Promise<unknown>)))));
  }
  return results;
}
```

## Content Security Policy

The browser console names the violated directive. The dev server sends CSP headers by default (`server.enableCSP: true`); leave that on so violations appear before deployment.

| Blocked | Fix |
| --- | --- |
| `connect-src` (browser `fetch` to an external host) | Not configurable. Call the host from an app function |
| `img-src`, `font-src`, `media-src`, `script-src`, `style-src` | Add an entry under `app.csp` |
| `eval`, `new Function` | `unsafe-eval` is forbidden. Replace the library |

```json
{
  "app": {
    "csp": {
      "img-src": [{ "value": "https://cdn.example.com", "comment": "Product images" }]
    }
  }
}
```

The JSON above is a fragment of `app.config.json`. Origins must be `https` without a trailing slash. Other allowed values: `'data:'` (img, font), `'blob:'` (img), `'unsafe-inline'` (style), `'sha*-*'` hashes (all five).

## Blank page and routing

| Symptom | Cause | Fix |
| --- | --- | --- |
| Blank page with a console error | Uncaught render error | Fix it, and add an error boundary around the routes |
| Blank page, no error, no route matches | Router base missing | `<BrowserRouter basename="ui">` in `ui/main.tsx` |
| Strato theme or context is missing | App not wrapped | Render inside `<AppRoot>` from `@dynatrace/strato-components/core` |
| Blank until a chunk arrives | `<Suspense>` without `fallback` | Add a sized fallback |
| Images return 404 after deployment | Absolute asset path | Use `./assets/...`; the base is `build.baseHref` (default `ui/`) |
| Works detached, fails in the AppShell, or the reverse | Detached apps have no AppShell features | Treat the attached mode as the real one |

## Intents

In devtools, switch the JavaScript context to **top**, not the app iframe. The AppShell then exposes two globals:

```ts
// Browser console, context "top"
sendIntent({ 'dt.entity.host': 'HOST-0000000000000000' }); // test a receiver without a sender
lastIntent; // the most recently sent intent
```

| Symptom | Fix |
| --- | --- |
| App missing in "Open with..." | Is it installed? Does a `required: true` property match? Names are case-sensitive, and the schema type must match |
| App matches too many payloads | Require more specific properties; `dt.query` alone matches almost every intent with a query |
| Wrong app opens | Check `recommendedAppId` and `recommendedIntentId`. If the target cannot handle the payload, the dialog opens by design |
| Receiver lacks a property | Undeclared properties are removed silently. Declare it in the intent's `properties` |
| Add-on opens as a page | The receiver needs `"addonMode": "overlay"` |
| Add-on closes when it opens another add-on | Known limitation |

Details: `intents.md`.

## Deployment

| Symptom | Cause | Fix |
| --- | --- | --- |
| Not permitted to deploy | Missing IAM permissions | `app-engine:apps:install` and `app-engine:apps:run`; `app-engine:apps:delete` to uninstall |
| Redeploy is rejected | `app.version` was not increased | Increase it, or uninstall the deployed version |
| Another app was replaced | Same `app.id` | Use a unique ID per app and per test deployment |
| Need to inspect the package | | `npx dt-app deploy --dry-run` writes a `.zip` to `out/` without deploying |

## Debugging tools

| Tool | Use |
| --- | --- |
| Browser devtools | Console, Sources, and Network for `/platform/...` calls and response bodies |
| React Developer Tools | Do not work inside the AppShell iframe. Select **Detach** (bottom left, dev server only), then test again attached |
| VS Code **Launch Chrome for UI debugging** | Generated launch configuration with breakpoints in UI source. If startup breakpoints are missed, detach and reload |
| Terminal | `console.*` output of local app functions |
| `npx dt-app dev --show-warnings` | Build warnings, hidden by default |
| `build.sourceMaps: "all"` | Source maps including `node_modules` |

## Monitor a deployed app

**Function logs** go to Grail in the environment where the app runs, without setup:

```dql
fetch logs
| filter dt.app.id == "my.app.id"
| sort timestamp desc
```

Logs of every level are stored, so never log secrets or personal data.

**Function traces**: in Distributed Tracing, filter `Service` by the app ID and `Endpoint` by the function name.

**Log level and trace reporting**: Settings > General > App Monitoring Settings, globally or per app.

**Real User Monitoring**: in the Frontend app, choose "Set up agentless monitoring", copy the script `src`, set it as `app.selfMonitoringAgent`, and redeploy. It needs RUM JavaScript 1.271 or later. Session Replay is not supported for custom apps.

## Sources

- https://developer.dynatrace.com/develop/test-and-troubleshoot/troubleshoot/ and its child pages
- https://developer.dynatrace.com/develop/app-toolkit/dt-app-cli/
- https://developer.dynatrace.com/develop/guides/app-functions/
- https://developer.dynatrace.com/develop/reference/javascript-runtime/
- https://developer.dynatrace.com/develop/guides/security/configure-csp-rules/
- https://developer.dynatrace.com/develop/guides/navigation/intents/debug-intents/
- https://developer.dynatrace.com/changelogs/app-toolkit/

Verified 2026-12-28 against dt-app 1.24.0, @dynatrace-sdk/client-query 1.29.0, @dynatrace-sdk/react-hooks 1.15.4. Browser, proxy and deployment fixes come from the documentation and the CLI source; they were not reproduced.
