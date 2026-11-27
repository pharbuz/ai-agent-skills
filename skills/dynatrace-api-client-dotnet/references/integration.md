# Integrating the client into .NET applications

Covers dependency injection, multi-tenant setups, HTTP pipeline customization,
resilience, logging/telemetry, testing and Native AOT. Names in examples are
illustrative.

## Lifetime rules

- Clients are **thread-safe singletons**: one per tenant (environment/platform) or per
  account. Never create one per request — each `Create` builds new `HttpClient`s.
- `Dispose()` cancels in-flight calls (they throw `OperationCanceledException`) and makes
  later calls throw `ObjectDisposedException`. A client built from caller-supplied
  `HttpClient`s leaves them usable after disposal.
- OAuth tokens are cached and refreshed inside the client, so a long-lived client keeps
  working across token expiry.

## Dependency injection (`HRBN.Dynatrace.Api.Client.DependencyInjection`)

Extension methods live in namespace `Microsoft.Extensions.DependencyInjection`; the
`DynatraceHttpClientNames` helper is in `Dynatrace.Api.Client.DependencyInjection`.

```csharp
var builder = WebApplication.CreateBuilder(args);
var cfg = builder.Configuration.GetSection("Dynatrace");

// Environment API with an access token
builder.Services.AddDynatraceEnvironmentClient(
    _ => new DynatraceClientOptions
    {
        Endpoint = new Uri(cfg["EnvironmentUrl"]!),
        Timeout = TimeSpan.FromSeconds(60),
    },
    _ => new ApiTokenCredential(cfg["ApiToken"]!));

// Platform (Grail) and Account with OAuth
builder.Services.AddDynatracePlatformClient(
    _ => new DynatraceClientOptions { Endpoint = new Uri(cfg["PlatformUrl"]!) },
    _ => new OAuthClientCredentials(cfg["ClientId"]!, cfg["ClientSecret"]!, Guid.Parse(cfg["AccountId"]!),
        "storage:logs:read storage:buckets:read"));

builder.Services.AddDynatraceAccountClient(
    _ => new OAuthClientCredentials(cfg["ClientId"]!, cfg["ClientSecret"]!, Guid.Parse(cfg["AccountId"]!), "account-idm-read"));
    // optional 2nd argument: options factory (endpoint defaults to https://api.dynatrace.com/)

var app = builder.Build();
app.MapGet("/problems", async (DynatraceEnvironmentClient dt, CancellationToken ct) =>
    await dt.EnvironmentV2.Problems.ListAsync(new() { ProblemSelector = "status(\"open\")" }, ct)
        .Select(p => new { p.DisplayId, p.Title })
        .ToListAsync(ct));
```

Registration semantics:

| Aspect | Behaviour |
|---|---|
| Lifetime | Singleton client; `HttpClient` from `IHttpClientFactory` (named), handler lifetime infinite, `SocketsHttpHandler.PooledConnectionLifetime` = 2 min (DNS refresh). |
| Options | `Func<IServiceProvider, DynatraceClientOptions>`, evaluated **once per service provider**; `Proxy`/`FollowRedirects` apply to the primary handler. |
| Credentials | Factory runs when the client singleton is first resolved. Changing secrets requires a new provider (or your own factory/rotation design). |
| Logging | If options have no `LoggerFactory`, the container's `ILoggerFactory` is used. |
| Duplicates | `TryAdd` semantics: the first registration of a client type (or key) wins; later calls are ignored silently. |
| Return value | `IHttpClientBuilder` of the API `HttpClient` — chain `.AddHttpMessageHandler(...)`, `.ConfigurePrimaryHttpMessageHandler(...)`, resilience, etc. |

## Several tenants (keyed services)

The environment client has keyed overloads (`object serviceKey` first). Each key gets its
own named `HttpClient` (and SSO client for OAuth).

```csharp
foreach (var tenant in tenants) // e.g. bound from configuration
{
    builder.Services.AddDynatraceEnvironmentClient(
        tenant.Name,
        _ => new DynatraceClientOptions { Endpoint = new Uri(tenant.Url) },
        _ => new ApiTokenCredential(tenant.Token));
}

public sealed class ProdReporter([FromKeyedServices("prod")] DynatraceEnvironmentClient prod) { /* … */ }
// or: provider.GetRequiredKeyedService<DynatraceEnvironmentClient>("prod")
```

Every keyed overload also returns that tenant's `IHttpClientBuilder`, so chain handlers per
tenant (`.AddHttpMessageHandler<CorrelationIdHandler>()`, with the handler registered as
transient). Resolve with `[FromKeyedServices("prod")]` or
`provider.GetRequiredKeyedService<DynatraceEnvironmentClient>("prod")`.

Platform and Account registrations are not keyed. For several platform tenants or
accounts, register your own keyed singletons with the constructors and named clients:

```csharp
builder.Services.AddHttpClient("dt-platform-eu").ConfigureHttpClient(c => c.Timeout = Timeout.InfiniteTimeSpan);
builder.Services.AddHttpClient("dt-platform-eu-sso");
builder.Services.AddKeyedSingleton("eu", (sp, _) =>
{
    var factory = sp.GetRequiredService<IHttpClientFactory>();
    return new DynatracePlatformClient(
        factory.CreateClient("dt-platform-eu"), factory.CreateClient("dt-platform-eu-sso"),
        new DynatraceClientOptions { Endpoint = new Uri("https://eu12345.apps.dynatrace.com/") },
        euCredentials);
});
```

## Customizing the HTTP pipeline

```csharp
builder.Services.AddDynatraceAccountClient(_ => credentials)
    .AddHttpMessageHandler(() => new AuditHandler());          // API requests

builder.Services.AddHttpClient(DynatraceHttpClientNames.Sso(DynatraceHttpClientNames.Account))
    .AddHttpMessageHandler(() => new AuditHandler());          // SSO token requests
```

| Registration | API client name | SSO client name |
|---|---|---|
| Environment | `DynatraceHttpClientNames.Environment` (`"Dynatrace.Api.Client.Environment"`) | `Sso(Environment)` (OAuth only) |
| Environment, keyed | `ForKey(Environment, key)` → `"Dynatrace.Api.Client.Environment[key]"` | `Sso(ForKey(Environment, key))` |
| Account | `DynatraceHttpClientNames.Account` | `Sso(Account)` |
| Platform | `DynatraceHttpClientNames.Platform` | `Sso(Platform)` |

Handlers see the `Authorization` header — never log it.

## Resilience (Polly / Microsoft.Extensions.Http.Resilience)

Choose **one** retry layer:

```csharp
builder.Services.AddDynatraceEnvironmentClient(
        _ => new DynatraceClientOptions
        {
            Endpoint = new Uri(cfg["EnvironmentUrl"]!),
            Retry = new DynatraceRetryOptions { MaxRetries = 0 },   // library retries off
        },
        _ => new ApiTokenCredential(cfg["ApiToken"]!))
    .AddStandardResilienceHandler();
```

The library's `HttpClient.Timeout` is infinite; `DynatraceClientOptions.Timeout` and the
resilience handler's timeouts bound the call. Without a resilience package, prefer the
built-in options (`Retry`, `TooManyRequests = Wait`, `Timeout`).

## Logging and telemetry

- Logger category `Dynatrace.Api.Client`: Debug for send/receive/retry/token events,
  Warning when sleeping on HTTP 429. Messages contain method, path (no query) and status —
  no tokens or secrets. Enable with
  `"Logging": { "LogLevel": { "Dynatrace.Api.Client": "Debug" } }`.
- Tracing: `ActivitySource` `"Dynatrace.Api.Client"`, one client activity per operation
  (name = operation, e.g. `EnvironmentV2.Problems.List`), tags `http.request.method`,
  `url.path`, `http.response.status_code`. OpenTelemetry: `.AddSource("Dynatrace.Api.Client")`.
- Metrics: `Meter` `"Dynatrace.Api.Client"`, counter `dynatrace.api.retries` (tag `operation`).
  OpenTelemetry: `.AddMeter("Dynatrace.Api.Client")`.

## Wrapping the client in your own services

Keep Dynatrace specifics behind a small application service; inject the client.

```csharp
public sealed class OpenProblemsService(DynatraceEnvironmentClient dynatrace, ILogger<OpenProblemsService> logger)
{
    public async Task<IReadOnlyList<Problem>> GetOpenAsync(string managementZone, CancellationToken ct)
    {
        try
        {
            return await dynatrace.EnvironmentV2.Problems
                .ListAsync(new ProblemsQuery { ProblemSelector = $"status(\"open\"),managementZones(\"{managementZone}\")", From = "now-24h" }, ct)
                .ToListAsync(ct);
        }
        catch (DynatraceApiException e) when (e.StatusCode is HttpStatusCode.Forbidden)
        {
            logger.LogError("Token lacks problems.read: {Body}", e.ResponseBody);
            throw;
        }
    }
}
```

Background work (`BackgroundService`, Hangfire, Quartz): inject the singleton client and
pass the job's `CancellationToken` (`stoppingToken`) to every call.

## Testing code that uses the client

Client classes are `sealed` with no interfaces, so test at the HTTP boundary: build the
client from an `HttpClient` over a fake `HttpMessageHandler`. No network, no credentials.

```csharp
sealed class StubHandler(Func<HttpRequestMessage, HttpResponseMessage> respond) : HttpMessageHandler
{
    public List<HttpRequestMessage> Requests { get; } = [];

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        Requests.Add(request);
        return Task.FromResult(respond(request));
    }
}

public sealed class OpenProblemsTests
{
    [Fact]
    public async Task Lists_open_problems()
    {
        var handler = new StubHandler(_ => new HttpResponseMessage(HttpStatusCode.OK)
        {
            // Fixtures must contain every member the API marks as required (see below)
            Content = new StringContent("""
                {"totalCount":1,"problems":[{"problemId":"1","displayId":"P-1","title":"CPU saturation",
                  "status":"OPEN","severityLevel":"RESOURCE_CONTENTION","impactLevel":"INFRASTRUCTURE",
                  "startTime":1735689600000,"endTime":-1}]}
                """, Encoding.UTF8, "application/json"),
        });
        using var http = new HttpClient(handler);
        using var client = new DynatraceEnvironmentClient(
            http, new DynatraceClientOptions { Endpoint = new Uri("https://test.live.dynatrace.com/") }, new ApiTokenCredential("dt0c01.test"));

        var problems = await client.EnvironmentV2.Problems.ListAsync(cancellationToken: TestContext.Current.CancellationToken)
            .ToListAsync(TestContext.Current.CancellationToken);

        Assert.Equal("P-1", Assert.Single(problems).DisplayId);
        Assert.Equal("/api/v2/problems", handler.Requests[0].RequestUri!.AbsolutePath);
        Assert.Equal("Api-Token", handler.Requests[0].Headers.Authorization!.Scheme);
    }
}
```

- **Fixtures must be realistic.** Response models mark the members the Dynatrace API
  declares as required with `[JsonRequired]`; a fixture that omits one (e.g. a `Problem`
  without `status`, `severityLevel`, `impactLevel` or `startTime`) makes the call throw
  `DynatraceProtocolException` ("missing required properties …"). Copy complete objects
  from the API documentation or recorded responses.
- For OAuth clients pass a second stub `HttpClient` for SSO that returns
  `{"access_token":"t","token_type":"Bearer","expires_in":300}`.
- Error paths: return `new HttpResponseMessage(HttpStatusCode.NotFound) { Content = … }`
  and assert `DynatraceApiException` with `StatusCode`/`ResponseBody`.
- For application-level unit tests, depend on your own wrapper interface (above) and mock
  that instead of the client.
- Use JSON captured from the Dynatrace API docs or recorded responses with secrets removed.

## Native AOT and trimming

- Both packages are `IsAotCompatible` and use only source-generated System.Text.Json; an
  app with `<PublishAot>true</PublishAot>` gets no trim/AOT warnings from them.
- Your own code must stay AOT-safe too: build `JsonElement` payloads with
  `JsonElement.Parse` or `JsonSerializer.SerializeToElement(value, MyContext.Default.T)`,
  and read with `element.Deserialize(MyContext.Default.T)` — not the reflection overloads.
- Target framework: `net10.0` (the packages target .NET 10 only).
