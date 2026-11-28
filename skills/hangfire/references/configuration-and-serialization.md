# Global Configuration, Compatibility Levels, and Serialization

Sources: `configuration/index.html`, `getting-started/index.html`,
`background-methods/index.html`, `background-methods/passing-arguments.html`,
`upgrade-guides/*` (see [documentation-sources.md](documentation-sources.md)).

## `GlobalConfiguration`

Since 1.4, `GlobalConfiguration.Configuration` (an `IGlobalConfiguration`) is
the entry point for configuring Hangfire. Storage packages, log providers,
activators, and filters all add extension methods to it. In ASP.NET Core,
`services.AddHangfire(config => ...)` passes the same object to your
callback.

- Storage is the **only** required setting.
- Configure **before** any other Hangfire call (creating jobs, starting
  servers).
- Most classes also accept explicit overrides (storage, filters,
  activator), so you can run multiple storages in one process. For example,
  `new BackgroundJobServer(options, storage)` or
  `new BackgroundJobClient(storage)`.

### Recommended configuration for new 1.8 installations

```csharp
GlobalConfiguration.Configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage("Database=Hangfire.Sample; Integrated Security=True;");
```

For 1.7 installations, the docs use `CompatibilityLevel.Version_170` and
explicit SQL Server options. See
[storage-sql-server.md](storage-sql-server.md).

## Commonly used configuration methods (API-verified, 1.8.25)

| Method | Purpose | Documented? |
|---|---|---|
| `SetDataCompatibilityLevel(CompatibilityLevel)` | Storage data format: `Version_110` (default), `Version_170`, `Version_180` | Yes |
| `UseSimpleAssemblyNameTypeSerializer()` | Store types without assembly version/culture/key, giving more compact payloads that are tolerant of assembly version changes | Yes |
| `UseRecommendedSerializerSettings()` / `UseRecommendedSerializerSettings(Action<JsonSerializerSettings>)` | Compact JSON settings for arguments. May break custom JSON settings, see below | Yes |
| `UseSerializerSettings(JsonSerializerSettings)` | Custom argument serializer settings | Yes |
| `UseXxxStorage(...)` | Select storage (`UseSqlServerStorage`, `UseRedisStorage` (Pro), `UseInMemoryStorage`) | Yes / InMemory API-verified |
| `WithJobExpirationTimeout(TimeSpan)` | Retention for jobs in final states (default 24h). Must be chained **after** `UseXxxStorage` (it's generic over the storage type; otherwise it doesn't compile) | Yes |
| `UseActivator(JobActivator)` | Custom job activation / IoC | Yes |
| `UseLogProvider(ILogProvider)`, `UseSerilogLogProvider()`, `UseNLogLogProvider()`, `UseLog4NetLogProvider()`, `UseColouredConsoleLogProvider()`, ... | Logging | Yes |
| `UseFilter(filter)` | Add a global job filter (same as `GlobalJobFilters.Filters.Add`) | Yes |
| `UseFilterProvider(IJobFilterProvider)` | Custom filter provider | API-verified |
| `UseDefaultCulture(CultureInfo, ...)` | Culture used when a job carries none | API-verified |
| `UseIgnoredAssemblyVersionTypeResolver()`, `UseTypeResolver(...)`, `UseTypeSerializer(...)` | Control type name serialization and resolution | API-verified |
| `UseMaxArgumentSizeToRender(int)`, `UseMaxLinesInExceptionDetails(int?)` | Dashboard rendering limits | API-verified |
| `UseResultsInContinuations()` | Make antecedent job results available to continuations | API-verified (semantics undocumented) |
| `UseDashboardMetric(s)`, `UseDashboardStylesheet*`, `UseDashboardJavaScript`, `UseJobDetailsRenderer` | Dashboard customization | API-verified |

## Data compatibility levels

| Level | What it changes | When to set |
|---|---|---|
| `Version_110` | Default. Readable by every server since 1.1.0 | Existing mixed-version clusters |
| `Version_170` | Compact job payload; internal data serialized with fixed `TypeNameHandling.Auto`, simple assembly names, `IgnoreAndPopulate`, `NullValueHandling.Ignore` (not affected by user settings); `DateTime` arguments serialized by the JSON serializer instead of `ToString("o")` | After **all** servers run ≥ 1.7 |
| `Version_180` | `CaptureCultureAttribute` doesn't store `CurrentUICulture` when it equals `CurrentCulture` | After **all** servers run ≥ 1.8 |

Rule: in a cluster, raise the compatibility level **only after every server
and client** has been upgraded. Older servers may throw or misbehave on data
in the newer format. See
[migration-and-compatibility.md](migration-and-compatibility.md).

## How jobs are serialized

A call such as `BackgroundJob.Enqueue(() => Console.WriteLine("Hello, world!"))`
persists something like:

```json
{"t":"System.Console, mscorlib","m":"WriteLine","p":["System.String"],"a":["Hello, world!"]}
```

- `t`: type (namespace + assembly), `m`: method, `p`: parameter types,
  `a`: argument values (JSON, Newtonsoft.Json since 1.1.0).
- Everything is passed **by value**. Large objects bloat storage, and
  stale copies are a real risk, because a job may run days later.
- `ref` / `out` parameters are **not supported**.
- No locals, fields, statics, `HttpContext`, scopes, or user identity are
  captured. Pass what the job needs as arguments, ideally **identifiers**.
- The client and server must have the same code base. Renaming or moving a
  type or method, or changing parameter types, breaks already-enqueued jobs.
  See [best-practices.md](best-practices.md#evolving-job-signatures-safely)
  for safe evolution.

### Argument changes with `UseRecommendedSerializerSettings`

This setting is **off by default**. Turning it on can change how arguments
serialize, so it is incompatible with existing jobs if you previously used
`JobHelper.SetSerializerSettings`, `JsonConvert.DefaultSettings`,
`[DefaultValue]` on argument classes, or custom date formats. In that case
use `UseSerializerSettings(new JsonSerializerSettings { ... })` with your
existing settings instead.

## Job parameters, states, and expiration

- **Job parameters** are key/value metadata attached to a job by filters.
  For example, `CaptureCultureAttribute` (applied globally by default)
  stores `CurrentCulture` / `CurrentUICulture` at creation and restores them
  during execution. See [job-filters.md](job-filters.md).
- **States**: `Enqueued`, `Scheduled`, `Awaiting`, `Processing`,
  `Succeeded`, `Failed`, and `Deleted`. Custom states are possible.
  Hangfire is a state machine, and state transitions run filters.
- **Final states** are `Succeeded` and `Deleted` (**not** `Failed`). Jobs in
  a final state expire after **24 hours** by default. Failed jobs are kept
  until you retry or delete them.

```csharp
GlobalConfiguration.Configuration
    .UseSqlServerStorage("db")
    .WithJobExpirationTimeout(TimeSpan.FromHours(6));
```
