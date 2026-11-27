# Authentication, endpoints and client construction

The credential type and the client class together decide which APIs you can call.

## Which client + credential for which API

| You want to call… | Client | Endpoint (`DynatraceClientOptions.Endpoint`) | Credential |
|---|---|---|---|
| Environment API v2 (`/api/v2/…`: entities, metrics, problems, logs, events, settings, SLOs, tokens, ActiveGates, extensions 2.0, hub, …) | `DynatraceEnvironmentClient` → `.EnvironmentV2` | `https://<env>.live.dynatrace.com/` | `ApiTokenCredential` **or** `OAuthClientCredentials` |
| Environment API v1 (`/api/v1/…`: deployment, cluster time, custom devices, OneAgents, timeseries, v1 synthetic, v1 events) | `DynatraceEnvironmentClient` → `.EnvironmentV1` | same | `ApiTokenCredential` only |
| Configuration API v1 (`/api/config/v1/…`: dashboards, alerting profiles, maintenance windows, MZs, notifications, plugins, …) | `DynatraceEnvironmentClient` → `.ConfigurationV1` | same | `ApiTokenCredential` only |
| Platform (`/platform/…`: Grail query execution/assistance, Davis analyzers, Davis CoPilot, AppEngine registry) | `DynatracePlatformClient` | `https://<env>.apps.dynatrace.com/` | `OAuthClientCredentials` |
| Account Management (`/iam/v1/…`, `/env/v1|v2/…`, `/sub/…`, …) | `DynatraceAccountClient` | default `https://api.dynatrace.com/` (options optional) | `OAuthClientCredentials` |

Accessing `EnvironmentV1` or `ConfigurationV1` on an environment client built with OAuth
throws `InvalidOperationException("'EnvironmentV1' is not available with OAuth credentials. Use ApiTokenCredential instead.")`.
When one workflow needs both Config v1 and Platform/OAuth APIs, create two clients.

Endpoint variants that work with the environment client: SaaS `https://<env>.live.dynatrace.com/`,
Managed `https://<cluster-host>/e/<env-id>/`, Environment ActiveGate
`https://<activegate>:9999/e/<env-id>/`. The base path is kept (a trailing `/` is added).

## ApiTokenCredential

```csharp
var credential = new ApiTokenCredential(token); // sent as "Authorization: Api-Token <token>"
```

- Throws `ArgumentException` for null/blank tokens or tokens containing whitespace or
  control characters (e.g. a trailing newline read from a file — `Trim()` it).
- `ToString()` is redacted. A `401` is **not** replayed for API tokens.
- Token permissions ("scopes") are set when the token is created in Dynatrace; a 403 from
  an operation means the token lacks that permission (e.g. `problems.read`, `entities.read`,
  `metrics.read`, `settings.read`/`settings.write`, `ReadConfig`/`WriteConfig` for Config v1).

## OAuthClientCredentials (client-credentials grant)

```csharp
// Space-separated scope string …
var oauth = new OAuthClientCredentials(clientId, clientSecret, accountId, "storage:logs:read storage:buckets:read");

// … or one scope per element
var oauth2 = new OAuthClientCredentials(clientId, clientSecret, accountId, ["account-idm-read", "account-env-read"]);

// Non-default SSO (rare): init-only property, HTTPS required
var oauth3 = new OAuthClientCredentials(clientId, clientSecret, accountId, "account-uac-read")
{
    SsoBaseUrl = new Uri("https://sso.example-dynatrace.test/"),
};
```

| Member | Notes |
|---|---|
| `clientId`, `clientSecret` | Required, non-blank. The secret is never exposed (`ToString()` redacts it). |
| `accountId` | **`Guid`**, non-empty. Parse config with `Guid.Parse(...)`. Token resource is `urn:dtaccount:<accountId>`. |
| scopes | `string` (whitespace-separated) or `IEnumerable<string>` (each element one scope, no whitespace inside). Null/empty → `OAuthClientCredentials.DefaultScope` = `"account-uac-read"`. |
| `SsoBaseUrl` | Default `https://sso.dynatrace.com/`; token endpoint `{SsoBaseUrl}/sso/oauth2/token`. |
| `Scopes`, `ClientId`, `AccountId` | Read-only public getters. |

Token handling (no code needed):

- Fetched lazily on the first call; concurrent callers share one token request.
- Refreshed shortly before expiry (leeway = min(60 s, 20 % of lifetime)).
- A `401` from the API invalidates the token and replays the request **once** with a new token.
- SSO failures throw `DynatraceAuthenticationException` (with `StatusCode`/`ResponseBody`
  for HTTP errors); the next call tries again. `DynatraceClientOptions.TokenTimeout`
  (default 30 s) bounds the token request.
- OAuth clients use a **separate SSO `HttpClient`** (`Create` makes both; constructors
  and DI take/name both).

### Scopes

The scope list must cover every API the client calls, or Dynatrace returns 403. Typical:

- Grail: `storage:logs:read`, `storage:events:read`, `storage:metrics:read`,
  `storage:entities:read`, `storage:spans:read`, `storage:bizevents:read`,
  `storage:buckets:read` (needed alongside the data scope for `fetch`).
- Environment API v2 via OAuth: the matching platform scopes your OAuth client was
  granted for those endpoints (e.g. `storage:metrics:read` as in the library README).
- Account: `account-idm-read`/`account-idm-write` (users, groups),
  `account-env-read`, `account-uac-read`/`account-uac-write` (policies, permissions),
  `iam-policies-management`, subscription/cost scopes as granted.

Grant exactly what the code calls; the library does not validate scope names.

## DynatraceClientOptions (shared by all clients)

| Option | Default | Notes |
|---|---|---|
| `Endpoint` | — (Account: `https://api.dynatrace.com/`) | Absolute HTTPS, no user-info/query/fragment. Environment/Platform clients reject `api.dynatrace.com`. |
| `Timeout` | `null` (none) | Budget for the **whole operation**, including retries and 429 waits; expiry → `TimeoutException`. Must be positive. |
| `TokenTimeout` | 30 s | OAuth token request limit. |
| `Retry` | `new DynatraceRetryOptions()` (off) | See usage-patterns.md. |
| `TooManyRequests` | `TooManyRequestsStrategy.Fail` | `Wait` sleeps `Retry-After` (5 s default) and repeats while the server answers 429. |
| `DefaultHeaders` | `null` | `IReadOnlyDictionary<string,string>` added to each request; cannot set `Authorization`, `Cookie` or content headers; operation headers win. |
| `ManagedClusterSession` | `null` | `new ManagedClusterSession(jSessionId, b925d32c, ssoCsrfCookie)` → `Cookie` header for Dynatrace Managed Mission Control sessions; niche. |
| `Proxy` | `null` | Only for `HttpClient`s the library creates (`Create`, DI). |
| `FollowRedirects` | `true` | Same restriction as `Proxy`. |
| `LoggerFactory` | `null` | Logs category `Dynatrace.Api.Client`; no secrets logged. |

Options are an immutable `init` object, validated when the client is constructed
(`ArgumentException`/`ArgumentOutOfRangeException` for bad values).

TLS certificate validation is always the platform default (there is no "verify SSL"
switch). For a private CA, supply your own `HttpClient` with a configured
`SocketsHttpHandler.SslOptions`, or configure the primary handler in DI.

## Construction forms

```csharp
// Owning (recommended for apps without DI): disposes its HttpClients on Dispose()
DynatraceEnvironmentClient.Create(options, new ApiTokenCredential(token));
DynatraceEnvironmentClient.Create(options, oauthCredentials);
DynatracePlatformClient.Create(options, oauthCredentials);
DynatraceAccountClient.Create(oauthCredentials, options /* optional */);

// Borrowing: you own the HttpClients (e.g. from IHttpClientFactory); Dispose() leaves them open
new DynatraceEnvironmentClient(httpClient, options, apiTokenCredential);
new DynatraceEnvironmentClient(httpClient, ssoHttpClient, options, oauthCredentials);
new DynatracePlatformClient(httpClient, ssoHttpClient, options, oauthCredentials);
new DynatraceAccountClient(httpClient, ssoHttpClient, oauthCredentials, options /* optional */);
```

Note the parameter order differs for `DynatraceAccountClient` (credentials before options).
Each client exposes `Endpoint` (normalized `Uri`); the account client also exposes `AccountId`.

## Loading secrets

Read tokens/secrets from configuration or a secret store, never hard-code them:

```csharp
var token = builder.Configuration["Dynatrace:ApiToken"]
    ?? throw new InvalidOperationException("Dynatrace:ApiToken is not configured.");
var accountId = Guid.Parse(builder.Configuration["Dynatrace:AccountId"]!);
```
