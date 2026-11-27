# Usage patterns

Examples assume `client` (`DynatraceEnvironmentClient`, API token), `platform`
(`DynatracePlatformClient`), `account` (`DynatraceAccountClient`) and a
`CancellationToken ct`. Exact signatures: [clients.md](clients.md).
Namespaces used: `Dynatrace.Api.Client`, `Dynatrace.Api.Client.Environment.V2`,
`Dynatrace.Api.Client.Platform.Grail`, `System.Net`, `System.Text.Json` (others noted inline).

Contents: [Paging](#paging) · [Models and JSON](#models-and-json) ·
[Times](#times-dynatracetime) · [Errors and retries](#errors-and-retries) ·
[Grail / DQL](#grail--dql) · [Settings 2.0](#settings-20) · [Ingest](#ingesting-metrics-logs-and-events) ·
[Metrics data](#querying-metric-data) · [API tokens](#api-tokens) ·
[Config v1 dashboards](#configuration-v1-dashboards) · [Binary downloads](#binary-downloads) ·
[Davis analyzers](#davis-analyzers) · [Account](#account-management)

## Paging

Two shapes per paged endpoint:

| Method | Returns | Use when |
|---|---|---|
| `ListAsync(filters…, ct)` (also `QueryAsync`, `ExportAsync`, `List…Async`) | `IAsyncEnumerable<T>` over all pages | You want every item. |
| `GetPageAsync(filters…, nextPageKey, ct)` (also `GetQueryPageAsync`, `GetExportPageAsync`, …) | `Task<DynatracePage<T>>` | You need `TotalCount`/`PageSize`, page-level control, or resumable cursors. |

`DynatracePage<T>`: `Items` (never null), `NextPageKey` (null on the last page),
`TotalCount`, `PageSize` (when the server sends them).

```csharp
// All items, streamed; break early to stop fetching further pages
await foreach (var entity in client.EnvironmentV2.Entities.ListAsync(
    "type(\"SERVICE\"),tag(\"team:payments\")", pageSize: 500, cancellationToken: ct))
{
    Console.WriteLine(entity.DisplayName);
}

// Materialize (System.Linq.AsyncEnumerable ships with .NET 10)
List<Dynatrace.Api.Client.Environment.V2.ActiveGate> gates =
    await client.EnvironmentV2.ActiveGates.ListAsync(new ActiveGatesQuery { Online = true }, ct).ToListAsync(ct);

// Cancellation also works through WithCancellation
await foreach (var log in client.EnvironmentV2.Logs.ExportAsync("status=\"ERROR\"", from: "now-15m").WithCancellation(ct)) { }

// Manual paging: filters go with the first page only, then only the cursor
var page = await client.EnvironmentV2.AuditLogs.GetPageAsync(filter: "eventType(\"DELETE\")", from: "now-1d", cancellationToken: ct);
var total = page.TotalCount;
while (page.NextPageKey is { } next)
{
    page = await client.EnvironmentV2.AuditLogs.GetPageAsync(nextPageKey: next, cancellationToken: ct);
}
```

Behaviour:

- Nothing is sent until enumeration starts; errors surface inside `await foreach`.
- Cursor transport (body `nextPageKey`, or the `next-page-key`/`total-count` headers of
  Environment v1 `SmartscapeHosts`) is handled internally.
- A missing list member in a page is treated as an empty page; a repeated cursor throws
  `DynatraceProtocolException` (protects against infinite loops).
- Some endpoints have a default `pageSize` parameter (Config v1 `AutoTags`,
  `ManagementZones`, `Extensions` default 200; `Entities.ListTypesAsync` 50;
  `Problems.ListCommentsAsync` 10). `SlosQuery` defaults: page size 10, `from` `now-2w`,
  `timeFrame` `CURRENT`, sort `name`.
- Not paged (single response): Account IAM lists (`UserList`, `GroupList`, …), Hub
  `ListItemsAsync` (`ItemList` carries its own `NextPageKey`, pass it via `HubItemsQuery.NextPageKey`),
  `SyntheticMonitors.ListAsync` (v2), `Logs.SearchAsync` (follows `nextSliceKey` for you and
  returns everything), most Account/Platform operations.

## Models and JSON

- Response models derive from `DynatraceModel`; properties are PascalCase versions of the
  JSON names, mostly nullable, collections default to empty lists.
- `AdditionalProperties` (`IDictionary<string, JsonElement>?`) holds members the model does
  not declare — check it when a field you expect is "missing".
- Request records with required members are positional records: `QueryExecuteRequest(query)`,
  `SettingsObjectCreate(schemaId, value, scope)`, `SettingsObjectUpdate(value)`,
  `EventIngest(eventType, title)`, `AddEntityTag(key, value)`, `AutocompleteRequest(query)`;
  optional members are `init` properties.
- Enum-like values are strings; use the `*Values` constant classes in each namespace,
  e.g. `StatusValues.Open`, `SeverityLevelValues.Availability`, `MuteReasonValues.FalsePositive`,
  `EntityTypeValues`, `AggregationTypeValues`, `CredentialTypeValues`.
- Free-form payloads are `JsonElement`. Create one AOT-safely:

```csharp
// .NET 10: parse JSON text straight into a JsonElement (no JsonDocument to dispose)
JsonElement value = JsonElement.Parse("""{ "enabled": true, "name": "nightly" }""");

// From a typed object: use a source-generated context (required under Native AOT / trimming)
JsonElement fromObject = JsonSerializer.SerializeToElement(new MySettings(true, "nightly"), MyJsonContext.Default.MySettings);

[JsonSerializable(typeof(MySettings))]
internal sealed partial class MyJsonContext : JsonSerializerContext;
internal sealed record MySettings(bool Enabled, string Name);
```

Reading: `element.GetProperty("x").GetString()`, `TryGetProperty`, or
`element.Deserialize(MyJsonContext.Default.MyType)`.

## Times (`DynatraceTime`)

```csharp
DynatraceTime relative = "now-2h";                                   // sent verbatim
DynatraceTime absolute = DateTimeOffset.UtcNow.AddDays(-1);          // formatted by the library
var problems = client.EnvironmentV2.Problems.ListAsync(
    new ProblemsQuery { From = DateTimeOffset.UtcNow.AddHours(-6), To = "now" }, ct);
```

Instants become UTC ISO text without offset (`2021-05-01T10:00:00.000`) or epoch
milliseconds where the endpoint expects that (e.g. `EventIngest.StartTime`). Strings are
never altered — pass exactly what the Dynatrace API accepts.

## Errors and retries

```csharp
try
{
    await client.EnvironmentV2.Settings.UpdateObjectAsync(objectId, update, cancellationToken: ct);
}
catch (DynatraceApiException e) when (e.StatusCode == HttpStatusCode.Conflict)
{
    // optimistic-locking conflict: re-read the object, re-apply, retry with the new UpdateToken
}
catch (DynatraceApiException e) when (e.StatusCode == HttpStatusCode.TooManyRequests)
{
    await Task.Delay(e.RetryAfter ?? TimeSpan.FromSeconds(5), ct);
}
catch (DynatraceApiException e)
{
    // e.Message: "Dynatrace operation 'EnvironmentV2.Settings.UpdateObject' (PUT /api/v2/settings/objects/…) returned HTTP 400."
    // e.ResponseBody: the Dynatrace error JSON (truncated to 64 KiB); e.ResponseContentType
    throw new InvalidOperationException($"Settings update failed: {e.ResponseBody}", e);
}
```

- `RequestPath` excludes the query string; transport errors are re-thrown as
  `HttpRequestException` with a redacted message and the original as `InnerException`.
- Retry semantics (`DynatraceRetryOptions`): `MaxRetries` extra attempts after a **fixed**
  `RetryDelay`, on statuses in `RetryStatusCodes` (default
  `DynatraceRetryOptions.DefaultRetryStatusCodes` = 400, 401, 403, 404, 413, 429, 500, 502, 503, 504)
  or on transport failures; all HTTP methods; the same body is resent. When retries are
  exhausted the last error status is thrown.
- 429 handling order: retries first; then, with `TooManyRequestsStrategy.Wait`, the client
  sleeps `Retry-After` (seconds or HTTP-date; 5 s default) and repeats indefinitely —
  bound it with `Timeout` or your `CancellationToken`.
- Metrics: a `dynatrace.api.retries` counter on the `Dynatrace.Api.Client` meter counts
  retries and 429 waits.

## Grail / DQL

```csharp
static async Task<IReadOnlyList<JsonElement>> RunDqlAsync(DynatracePlatformClient platform, string dql, CancellationToken ct)
{
    var started = await platform.GrailQueryExecution.ExecuteAsync(new QueryExecuteRequest(dql)
    {
        RequestTimeoutMilliseconds = 10_000,   // let the server hold the request up to 10 s
        MaxResultRecords = 10_000,
        DefaultTimeframeStart = "now-1h",      // used when the query has no explicit timeframe
        DefaultScanLimitGbytes = 100,
    }, ct);

    if (started.Result is { } immediate) return immediate.Records;
    var token = started.RequestToken ?? throw new InvalidOperationException($"No result and no request token (state {started.State}).");
    try
    {
        while (true)
        {
            var poll = await platform.GrailQueryExecution.PollAsync(token, requestTimeoutMilliseconds: 10_000, cancellationToken: ct);
            switch (poll.State)
            {
                case "SUCCEEDED": return poll.Result?.Records ?? [];
                case "RUNNING" or "NOT_STARTED": continue;
                default: throw new InvalidOperationException($"DQL query ended in state {poll.State}.");
            }
        }
    }
    catch (OperationCanceledException)
    {
        await platform.GrailQueryExecution.CancelAsync(token, cancellationToken: CancellationToken.None); // free server resources
        throw;
    }
}
```

- `DynatraceClientOptions.Timeout` applies to each `ExecuteAsync`/`PollAsync` call
  separately; to cap the whole query, poll with a token from
  `CancellationTokenSource.CreateLinkedTokenSource(ct)` + `CancelAfter(...)`.
- Records are `JsonElement` objects keyed by DQL field names exactly as returned, e.g.
  `count()` and `log.source` for `summarize count(), by:{log.source}`.
- State strings come from the Dynatrace API (`NOT_STARTED`, `RUNNING`, `SUCCEEDED`,
  `FAILED`, `CANCELLED`, `RESULT_GONE`); the library does not wrap them in constants.
  Query failures (syntax, permissions) usually arrive as `DynatraceApiException` with the
  Grail error JSON in `ResponseBody`.
- `QueryResult` has `Records` (`IReadOnlyList<JsonElement>`), `Types`, `Metadata`.
  `Progress` and `TtlSeconds` are on the start/poll responses.
- Other request options: `DefaultTimeframeEnd` (with `DefaultTimeframeStart`), `Timezone`, `Locale`, `DefaultSamplingRatio`, `MaxResultBytes`,
  `FetchTimeoutSeconds`, `QueryOptions`, `FilterSegments`, `IncludeTypes`, `EnablePreview`,
  `EnforceQueryConsumptionLimit` (body) / `EnforceQueryConsumptionLimitHeader` (header),
  `Enrich`, `ClientContext` (`dt-client-context` header).
- Validate before running: `platform.GrailQueryAssistance.VerifyAsync(dql, cancellationToken: ct)`
  → `VerifyResponse.Valid`, `.Notifications`; also `ParseAsync`, `AutocompleteAsync`.
- Scopes: `storage:<table>:read` for each table queried plus `storage:buckets:read`.

## Settings 2.0

```csharp
var s = client.EnvironmentV2.Settings;

// List objects of a schema in a scope
await foreach (var obj in s.ListObjectsAsync(new SettingsObjectsQuery
{
    SchemaIds = "builtin:alerting.profile",
    Scopes = "environment",
    Fields = "objectId,value,updateToken,summary",
}, ct))
{
    Console.WriteLine($"{obj.ObjectId}: {obj.Summary} {obj.Value}");
}

// Create (validateOnly: true performs a dry run); returns one JsonElement per object
var created = await s.CreateObjectsAsync(
    [new SettingsObjectCreate("builtin:alerting.profile", JsonElement.Parse("""{ "name": "team-a", "severityRules": [] }"""), "environment")],
    validateOnly: false, cancellationToken: ct);

// Update with optimistic locking
var current = await s.GetObjectAsync(objectId, cancellationToken: ct);
await s.UpdateObjectAsync(objectId, new SettingsObjectUpdate(JsonElement.Parse("""{ "name": "team-a-renamed", "severityRules": [] }"""))
{
    UpdateToken = current.UpdateToken,
}, cancellationToken: ct);

await s.DeleteObjectAsync(objectId, updateToken: current.UpdateToken, cancellationToken: ct);
```

`CreateObjectsAsync` reports per-object results in the returned array (status code,
objectId or error) — inspect it; a batch can partially fail. Schema discovery:
`ListSchemasAsync()`; effective values: `ListEffectiveValuesAsync(scope, schemaIds: …)`.
Account-level settings (`account.Settings`) are cost centers/products, not Settings 2.0.

## Ingesting metrics, logs and events

```csharp
// Metrics: lines in the Dynatrace metric ingestion protocol (joined with \n)
JsonElement report = await client.EnvironmentV2.Metrics.IngestAsync(
    ["custom.queue.depth,queue=orders 42", "custom.queue.depth,queue=billing 7"], ct);

// Logs: one JSON object or an array, sent unchanged
await client.EnvironmentV2.Logs.IngestAsync(JsonElement.Parse("""
    [{ "content": "payment failed", "log.source": "billing", "loglevel": "ERROR" }]
    """), ct);

// Events v2: custom event on entities
await client.EnvironmentV2.Events.IngestAsync(new EventIngest("CUSTOM_DEPLOYMENT", "Deploy 1.4.2")
{
    EntitySelector = "type(\"SERVICE\"),entityName.equals(\"checkout\")",
    Properties = new Dictionary<string, string> { ["version"] = "1.4.2" },
    StartTime = DateTimeOffset.UtcNow,
}, ct);
```

`EventIngest.Timeout` (minutes) defaults to 15 and is always sent. Event type strings
(`CUSTOM_DEPLOYMENT`, `CUSTOM_INFO`, `CUSTOM_ALERT`, …) are plain strings for v2; the
`EventTypeValues` constants exist only in `Environment.V1` (for the v1 events API). Scopes:
`metrics.ingest`, `logs.ingest`, `events.ingest`.

## Querying metric data

```csharp
await foreach (var collection in client.EnvironmentV2.Metrics.QueryAsync(
    "builtin:host.cpu.usage:avg", resolution: "5m", from: "now-1h", entitySelector: "type(\"HOST\")", cancellationToken: ct))
{
    foreach (var series in collection.Data)
    {
        var hostId = series.DimensionMap?["dt.entity.host"].GetString();
        for (var i = 0; i < series.Timestamps.Count; i++)
        {
            Console.WriteLine($"{hostId} {series.Timestamps[i]:u} {series.Values[i]}"); // Values are double? (gaps = null)
        }
    }
}
```

`Metrics.ListAsync(new MetricsQuery { MetricSelector = "builtin:host.*", Fields = "+unit" })`
lists descriptors; `GetAsync(metricId)` returns one `MetricDescriptor`.

## API tokens

```csharp
var created = await client.EnvironmentV2.ApiTokens.CreateAsync(
    "ci-ingest", ["metrics.ingest", "logs.ingest"], expirationDate: DateTimeOffset.UtcNow.AddDays(30), cancellationToken: ct);
var secret = created.Token;   // only returned once — store it immediately
var meta = await client.EnvironmentV2.ApiTokens.LookupAsync(secret!, ct);      // metadata by secret value
await client.EnvironmentV2.ApiTokens.UpdateAsync(created.Id!, new ApiTokenUpdate { Enabled = false }, ct);
```

## Configuration v1 dashboards

Dashboards (Config v1, API token only) accept the typed `Dashboard` model or raw JSON:

```csharp
await foreach (var stub in client.ConfigurationV1.Dashboards.ListAsync(owner: "me@example.com", cancellationToken: ct))
{
    var full = await client.ConfigurationV1.Dashboards.GetAsync(stub.Id!, ct);
}
var createdDashboard = await client.ConfigurationV1.Dashboards.CreateAsync(JsonElement.Parse(dashboardJson), ct); // EntityShortRepresentation
```

`Update…` methods on Config v1 return `EntityShortRepresentation?` — `null` when Dynatrace
answers 204 (updated) rather than 201 (created).

## Binary downloads

```csharp
using Dynatrace.Api.Client.Environment.V1; // AgentInstallerDownloadOptions

using var installer = await client.EnvironmentV1.Deployment.GetAgentInstallerAsync(
    "unix", "default", new AgentInstallerDownloadOptions { Arch = "x86" }, ct);
await using var file = File.Create("oneagent.sh");
await installer.Content.CopyToAsync(file, ct);
```

`DynatraceBinaryResponse` exposes `StatusCode`, `Content` (stream), `ContentType`,
`ContentLength`, `ETag`, `Headers`. With `IfNoneMatch` set and an unchanged file the status
is `304 NotModified` and `Content` is empty. Small payloads come back as `byte[]`
(`ConfigurationV1.Extensions.GetBinaryAsync`, `EnvironmentV2.Extensions.GetContentAsync`,
`Hub.GetImageAsync`).

## Davis analyzers

```csharp
var run = await platform.DavisAnalyzers.ExecuteAsync(
    "dt.statistics.GenericForecastAnalyzer", JsonElement.Parse(analyzerInputJson), timeoutSeconds: 30, cancellationToken: ct);
var analyzerResult = run.Result;
while (analyzerResult is null && run.RequestToken is { } requestToken)
{
    var polled = await platform.DavisAnalyzers.PollAsync("dt.statistics.GenericForecastAnalyzer", requestToken, timeoutSeconds: 30, cancellationToken: ct);
    analyzerResult = polled.Result;
}
```

Davis CoPilot operations (`GenerateDqlQueryAsync`, `ExplainDqlQueryAsync`,
`DocumentSearchAsync`, `SendConversationMessageAsync`) take the request as `JsonElement`.

## Account management

```csharp
// IAM
var groups = await account.Iam.Groups.ListAsync(ct);
await account.Iam.Users.CreateAsync("new.user@example.com", ct);
await account.Iam.Users.AddToGroupsAsync("new.user@example.com", [groups.Items[0].Uuid!], ct);

// Policies are addressed by level: levelType "account" + the account id, or "environment" + env id
var policies = await account.Iam.Policies.ListAsync("account", account.AccountId.ToString(), cancellationToken: ct);

// Environments and subscriptions
var envs = await account.Environments.V2.ListEnvironmentsAsync(ct);
foreach (var sub in await account.Subscriptions.V2.ListAsync(ct))
{
    var usage = await account.Subscriptions.V2.GetUsageAsync(sub.Uuid!, cancellationToken: ct);
}
```

Users are addressed by email; service users and platform tokens are under
`account.Iam.ServiceUsers` / `account.Iam.PlatformTokens`.
