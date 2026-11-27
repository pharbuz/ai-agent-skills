---
name: dynatrace-api-client-dotnet
description: >-
  Use the Dynatrace.Api.Client .NET library (NuGet `HRBN.Dynatrace.Api.Client`,
  namespace `Dynatrace.Api.Client`) to call Dynatrace REST APIs from C#. Trigger
  WHENEVER C#/.NET code uses or should use `DynatraceEnvironmentClient`,
  `DynatracePlatformClient`, `DynatraceAccountClient`, `ApiTokenCredential`,
  `OAuthClientCredentials`, `DynatraceClientOptions`, `DynatraceApiException`, or
  `AddDynatraceEnvironmentClient`/`AddDynatracePlatformClient`/`AddDynatraceAccountClient`;
  or when a .NET app must query entities, metrics, problems, logs, events, SLOs,
  settings 2.0, API tokens, ActiveGates, extensions, dashboards (Config v1), run
  DQL/Grail queries, call Davis/AppEngine, or manage Account IAM, environments and
  subscriptions. Also trigger on choosing API token vs OAuth in .NET, paging with
  `IAsyncEnumerable`/`GetPageAsync`, retries/429/timeouts, IHttpClientFactory/DI
  and multi-tenant keyed clients, Native AOT, or testing code that uses the client.
---

# Dynatrace.Api.Client — async .NET client for Dynatrace

An unofficial, asynchronous **.NET 10** client for Dynatrace Environment API v1/v2,
Configuration API v1, Platform APIs (Grail/DQL, Davis, AppEngine) and Account
Management. Trimming- and Native-AOT-compatible (System.Text.Json source generation).

```bash
dotnet add package HRBN.Dynatrace.Api.Client
dotnet add package HRBN.Dynatrace.Api.Client.DependencyInjection   # only for IServiceCollection registration
```

```csharp
using Dynatrace.Api.Client;                     // clients, credentials, options, exceptions, DynatraceTime
using Dynatrace.Api.Client.Environment.V2;      // ProblemsQuery, Entity, MetricDescriptor, …
using Dynatrace.Api.Client.Platform.Grail;      // QueryExecuteRequest, …
```

Model and query types live in per-API namespaces (`Environment.V1`, `Environment.V2`,
`Configuration.V1`, `Platform.Grail|Davis|DavisCopilot|AppEngine`, `Account.Iam|…`).
Several names exist in more than one namespace (`EventsClient`, `SyntheticMonitor`,
`ManagementZone`, `Extension`, `ExtensionsClient`, …): with both namespaces imported,
use an alias (`using V1 = Dynatrace.Api.Client.Environment.V1;`).

## Mental model

1. **Pick the client by API family** — three separate clients, each bound to one host:

   | Client | APIs | Endpoint | Credentials |
   |---|---|---|---|
   | `DynatraceEnvironmentClient` | `.EnvironmentV2`, `.EnvironmentV1`, `.ConfigurationV1` | `https://<env>.live.dynatrace.com/` (or Managed `https://<host>/e/<env>/`, or an ActiveGate) | `ApiTokenCredential`; `OAuthClientCredentials` works for **EnvironmentV2 only** |
   | `DynatracePlatformClient` | `GrailQueryExecution`, `GrailQueryAssistance`, `DavisAnalyzers`, `DavisCopilot`, `AppEngineRegistry` | `https://<env>.apps.dynatrace.com/` | `OAuthClientCredentials` |
   | `DynatraceAccountClient` | `Iam`, `Environments`, `Subscriptions`, `Audits`, `Notifications`, `ReferenceData`, `Settings` | defaults to `https://api.dynatrace.com/` | `OAuthClientCredentials` |

2. **Create once, share, dispose** — `Client.Create(options, credentials)` owns its
   `HttpClient`s; dispose the client. Clients are thread-safe: one per tenant/account.
3. **Every operation is `…Async` with an optional `CancellationToken`** (last parameter,
   named `cancellationToken`).
4. **Lists are `IAsyncEnumerable<T>`** (`ListAsync`, consume with `await foreach`); a
   matching `GetPageAsync` returns one `DynatracePage<T>` with `NextPageKey`/`TotalCount`.
5. **Results are typed, immutable models** (`init` properties, PascalCase). Free-form
   JSON is `JsonElement`; unknown response members land in `AdditionalProperties`.
   Enum-like fields are `string` with constants in `*Values` classes (`StatusValues.Open`).
6. **Errors are typed exceptions** — `DynatraceApiException` for HTTP ≥ 400.

## Quick start

```csharp
// Environment API with an access token
using var client = DynatraceEnvironmentClient.Create(
    new DynatraceClientOptions { Endpoint = new Uri("https://abc12345.live.dynatrace.com/") },
    new ApiTokenCredential(Environment.GetEnvironmentVariable("DT_API_TOKEN")!));

var open = new ProblemsQuery { ProblemSelector = "status(\"open\")", From = "now-2h" };
await foreach (var problem in client.EnvironmentV2.Problems.ListAsync(open, ct))
{
    Console.WriteLine($"{problem.DisplayId} {problem.Title} [{problem.SeverityLevel}]");
}

await foreach (var host in client.EnvironmentV2.Entities.ListAsync(
    "type(\"HOST\")", from: "now-1h", fields: "+properties.memoryTotal", cancellationToken: ct))
{
    Console.WriteLine($"{host.EntityId} {host.DisplayName}");
}
```

```csharp
// Grail / DQL — Platform client, OAuth only. The account id is a Guid.
using var platform = DynatracePlatformClient.Create(
    new DynatraceClientOptions { Endpoint = new Uri("https://abc12345.apps.dynatrace.com/") },
    new OAuthClientCredentials(clientId, clientSecret, accountId, "storage:logs:read storage:buckets:read"));

var start = await platform.GrailQueryExecution.ExecuteAsync(
    new QueryExecuteRequest("fetch logs | filter loglevel == \"ERROR\" | limit 100") { RequestTimeoutMilliseconds = 5000 }, ct);
var result = start.Result;
while (result is null && start.RequestToken is { } requestToken)
{
    var poll = await platform.GrailQueryExecution.PollAsync(requestToken, requestTimeoutMilliseconds: 5000, cancellationToken: ct);
    if (poll.State is "SUCCEEDED") { result = poll.Result; break; }
    if (poll.State is not ("RUNNING" or "NOT_STARTED")) throw new InvalidOperationException($"DQL query ended in state {poll.State}");
}
foreach (var record in result?.Records ?? []) // each record is a JsonElement
{
    Console.WriteLine(record.GetProperty("content").GetString());
}
```

```csharp
// Account Management — account id comes from the credentials, never passed per call
using var account = DynatraceAccountClient.Create(
    new OAuthClientCredentials(clientId, clientSecret, accountId, ["account-idm-read", "account-env-read"]));
foreach (var user in (await account.Iam.Users.ListAsync(cancellationToken: ct)).Items)
{
    Console.WriteLine(user.Email);
}
```

Credentials, scopes, endpoints and Managed clusters →
[`references/authentication.md`](references/authentication.md).

## Calling operations

- Filters are optional parameters (`entitySelector`, `from`, `to`, `fields`, `pageSize`…)
  or an `init`-only query object (`ProblemsQuery`, `MetricsQuery`, `SettingsObjectsQuery`,
  `SlosQuery`, `ActiveGatesQuery`, …). Use named arguments for anything after the first
  one or two parameters — signatures are long.
- Times are `DynatraceTime`: implicitly converts from `DateTimeOffset` or a string the
  API understands (`"now-2h"`). Instants are sent as UTC (or epoch ms where the API wants it).
- Request bodies that are free-form JSON take a `JsonElement` (settings values, synthetic
  monitors, log ingest, Davis payloads, Config v1 dashboards overload).
- Binary downloads return `DynatraceBinaryResponse` (dispose it; read `Content` stream).

The full operation list for every sub-client (exact signatures, return types) →
[`references/clients.md`](references/clients.md). Look up a method there before using it.

## Paging

```csharp
// Stream every item (pages fetched lazily, filters sent on the first request only)
await foreach (var metric in client.EnvironmentV2.Metrics.ListAsync(new MetricsQuery { Text = "cpu" }, ct)) { }

// Materialize (.NET 10 has System.Linq.AsyncEnumerable built in)
var tokens = await client.EnvironmentV2.ApiTokens.ListAsync(cancellationToken: ct).ToListAsync(ct);

// Page by page, e.g. to read TotalCount or resume later
var page = await client.EnvironmentV2.Problems.GetPageAsync(open, cancellationToken: ct);
while (page.NextPageKey is { } next)
{
    page = await client.EnvironmentV2.Problems.GetPageAsync(nextPageKey: next, cancellationToken: ct);
}
```

`ListAsync` returns immediately without I/O: request errors (403, 404, bad selector) are
thrown from the `await foreach`, not from the `ListAsync` call. Not every list is paged:
some operations return `Task<SomeList>` or `Task<IReadOnlyList<T>>` (Account IAM, Hub,
`SyntheticMonitors.ListAsync`, `Logs.SearchAsync`) — check the return type.

## Errors, retries, rate limits, timeouts

| Exception | When |
|---|---|
| `DynatraceApiException` (derives from `HttpRequestException`) | HTTP status ≥ 400. Has `StatusCode`, `Operation`, `Method`, `RequestPath`, `ResponseBody` (≤ 64 KiB), `ResponseContentType`, `RetryAfter`. **`Message` does not include the body.** |
| `DynatraceAuthenticationException` (derives from `Exception`, not `HttpRequestException`) | OAuth only: the SSO token request failed or returned an unusable token (`StatusCode` is `HttpStatusCode?`, `ResponseBody`). A 401/403 from the API itself is a `DynatraceApiException`. |
| `DynatraceProtocolException` | Success status but unreadable/unexpected JSON, or a repeated page cursor. |
| `HttpRequestException` (not the API subtype) | Transport failure (DNS, TLS, connection). |
| `TimeoutException` | `DynatraceClientOptions.Timeout` elapsed. The budget is per method call (one `GetAsync`, one page fetch, one `PollAsync`) incl. its retries/429 waits — bound multi-call loops with your own `CancellationTokenSource`. |
| `OperationCanceledException` | Your token was canceled, or the client was disposed mid-call. |
| `ObjectDisposedException` | Call started on a disposed client. |
| `InvalidOperationException` | `EnvironmentV1`/`ConfigurationV1` accessed on an OAuth environment client. |

```csharp
try
{
    var problem = await client.EnvironmentV2.Problems.GetAsync("P-123", cancellationToken: ct);
}
catch (DynatraceApiException e) when (e.StatusCode == HttpStatusCode.NotFound)
{
    logger.LogWarning("{Operation} {Path}: {Body}", e.Operation, e.RequestPath, e.ResponseBody);
}
```

```csharp
var options = new DynatraceClientOptions
{
    Endpoint = new Uri("https://abc12345.live.dynatrace.com/"),
    Timeout = TimeSpan.FromMinutes(2),                       // default: none
    Retry = new DynatraceRetryOptions
    {
        MaxRetries = 3,                                      // default 0 = off
        RetryDelay = TimeSpan.FromSeconds(1),                // fixed delay
        RetryStatusCodes = new HashSet<int> { 429, 500, 502, 503, 504 }, // default also has 400/401/403/404/413
    },
    TooManyRequests = TooManyRequestsStrategy.Wait,          // honor Retry-After (5 s if absent); default Fail
};
```

Order: retries run first (429 is retried if it is in `RetryStatusCodes`); when they are
exhausted on a 429 and `TooManyRequests = Wait`, the client sleeps `Retry-After` and starts
again, for as long as the server answers 429. Catch `DynatraceApiException` before a
general `HttpRequestException` handler (it is a subtype).
Retries apply to **every** HTTP method, including POST/PUT/DELETE. Other options:
`TokenTimeout` (30 s), `DefaultHeaders`, `ManagedClusterSession`, `Proxy`,
`FollowRedirects`, `LoggerFactory` (Debug-level request logs, no secrets).

## Lifetime, DI and your own HttpClient

- `Create(...)` → client owns and disposes its `HttpClient`s (`using var client = …`).
- Constructors take your `HttpClient` (and a second one for SSO with OAuth); the client
  never disposes them, and `Proxy`/`FollowRedirects` are ignored. Set
  `httpClient.Timeout = Timeout.InfiniteTimeSpan` and use `Options.Timeout` instead.
- ASP.NET Core / workers: register with the DI package and inject the client:

```csharp
builder.Services.AddDynatraceEnvironmentClient(
    _ => new DynatraceClientOptions { Endpoint = new Uri(builder.Configuration["Dynatrace:Url"]!) },
    _ => new ApiTokenCredential(builder.Configuration["Dynatrace:Token"]!));
```

Keyed multi-tenant clients, adding `DelegatingHandler`s, Polly/resilience, logging,
telemetry, unit testing with a fake `HttpMessageHandler`, and Native AOT →
[`references/integration.md`](references/integration.md).

## Common pitfalls

- **OAuth on the environment client only unlocks `EnvironmentV2`** — but all of it,
  including `ApiTokens`, `Settings`, `Extensions`; the server then checks the OAuth scopes.
  `EnvironmentV1` and
  `ConfigurationV1` throw `InvalidOperationException` — use an `ApiTokenCredential`
  (a second client is fine).
- **Wrong host for the client.** Grail/DQL/Davis/AppEngine need `*.apps.dynatrace.com`
  on `DynatracePlatformClient`; environment/platform clients reject `api.dynatrace.com`.
  Endpoints must be absolute **HTTPS** URLs without query/fragment.
- **`accountId` is a `Guid`**, and OAuth scopes go in one space-separated string or a
  collection of single scopes. Default scope is only `account-uac-read`.
- **403 = missing token scope / OAuth scope**; widen the token or the `scope` list.
- **Retries are off by default**, and when on, the default status set retries 400/401/
  403/404 and non-idempotent requests — set `RetryStatusCodes` deliberately.
- **Don't double-retry**: keep `MaxRetries = 0` when a resilience handler is added.
- **`Timeout` throws `TimeoutException`**, not `OperationCanceledException`.
- **Read `ResponseBody`**, not `Message`, to see the Dynatrace error detail.
- **Models enforce the API's required members** (`[JsonRequired]`): a 2xx body missing one
  throws `DynatraceProtocolException` — matters for hand-written test fixtures and proxies.
- **`ListAsync` is not awaited** — `await foreach`, or `.ToListAsync()`; don't `await` it.
- **Filters on follow-up pages**: `GetPageAsync(nextPageKey: …)` sends only the cursor; do
  not combine a query with a cursor expecting the filter to be re-applied.
- **`JsonElement` lifetime**: `JsonDocument.Parse(...)` is disposable — clone
  (`.RootElement.Clone()`) or use `JsonElement.Parse(...)`/`JsonSerializer.SerializeToElement`
  with a source-generated context (AOT).
- **Grail poll loop**: `ExecuteAsync` may already contain `Result`; otherwise poll with the
  `RequestToken` until `State == "SUCCEEDED"`; stop on other terminal states.
- **`CustomDevices.PushAsync(message, onlyValidDataPoints: true)` mutates `message`**
  (drops data points older than the server's cutoff and resends).

## Reference files

- [`references/authentication.md`](references/authentication.md) — credentials, scopes, endpoints, token refresh, Managed, validation rules
- [`references/clients.md`](references/clients.md) — every sub-client accessor and operation signature, by API family
- [`references/usage-patterns.md`](references/usage-patterns.md) — paging, models/JSON, `DynatraceTime`, Grail, settings 2.0, ingest, tokens, binary downloads, recipes
- [`references/integration.md`](references/integration.md) — DI, keyed tenants, HttpClientFactory handlers, resilience, logging/telemetry, testing, AOT
