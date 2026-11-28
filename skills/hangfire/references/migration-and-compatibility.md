# Upgrades, Version Compatibility, and Migration

Sources: `upgrade-guides/index.html`, `upgrading-to-hangfire-1.7.html`,
`upgrading-to-hangfire-1.8.html`, `configuration/using-sql-server.html`,
plus the 1.8.25 API (see [documentation-sources.md](documentation-sources.md)).

## Principles (both guides)

- **Backward compatibility**: a newer version processes data written by
  older versions.
- **Forward compatibility**: older servers can process data written by newer
  servers **as long as** the new version uses the old data format and no new
  features. This allows **rolling upgrades**, with no full stop needed.
- So upgrades follow three phases:
  1. **Upgrade packages everywhere**, changing no configuration and using no
     new features.
  2. **Migrate the schema** (SQL Server), possibly later, during off-hours.
  3. **Enable new configuration** (compatibility level and new features)
     only after **all** servers run the new version.

## Upgrading to 1.8

### TL;DR

1. Set `CompatibilityLevel.Version_180`, and use new features, **only after
   every server** runs 1.8.
2. SQL Server `Schema 8` and `Schema 9` migrations are recommended.
3. Heavy migrations don't run unless `EnableHeavyMigrations = true`. On busy
   systems, apply them manually in `SINGLE_USER` mode.
4. Reference `Microsoft.Data.SqlClient` (preferred) or
   `System.Data.SqlClient` explicitly. ⚠️ Microsoft.Data.SqlClient ≥ 4
   encrypts by default, which may require `TrustServerCertificate=true` or
   proper certificates.

### Breaking API changes (1.7 → 1.8)

- `NET45` target dropped in favor of `NET451` (Core, AspNetCore, SqlServer).
- A server filter that cancels execution now moves the job to **Deleted**
  (was **Succeeded**).
- `Hangfire.AspNetCore` is now based on `Hangfire.NetCore`.
- `Hangfire.SqlServer`: prefers Microsoft.Data.SqlClient, needs an explicit
  client reference, and uses sliding-invisibility fetch by default (5 min).
- No breaking changes for job code itself.

### Steps

```xml
<!-- 1. Packages (all of them, same version) -->
<PackageReference Include="Hangfire.Core" Version="1.8.*" />
<PackageReference Include="Hangfire.AspNetCore" Version="1.8.*" />
<PackageReference Include="Hangfire.SqlServer" Version="1.8.*" />
<PackageReference Include="Microsoft.Data.SqlClient" Version="*" />
```

```csharp
// 3a. Automatic heavy migration (quiet systems only)
GlobalConfiguration.Configuration.UseSqlServerStorage("connection_string", new SqlServerStorageOptions
{
    PrepareSchemaIfNecessary = true,  // default
    EnableHeavyMigrations = true      // default: false
});
```

```sql
-- 3b. Manual migration: wrap DefaultInstall.sql (or Install.sql with $(HangFireSchema) replaced)
ALTER DATABASE [HangfireDB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
-- DefaultInstall.sql / Install.sql contents (from the Hangfire repo at the release's commit)
ALTER DATABASE [HangfireDB] SET MULTI_USER;
```

`SINGLE_USER` aborts all current transactions, so do it during off-hours.
Hangfire.SqlServer 1.8 works with every schema from **Schema 5** (1.6)
onward, so the migration can wait.

```csharp
// 4. After ALL servers run 1.8
GlobalConfiguration.Configuration.SetDataCompatibilityLevel(CompatibilityLevel.Version_180);
```

### 1.8 deprecations to clean up

| Old (obsolete) | New |
|---|---|
| `RecurringJob.AddOrUpdate(() => ..., cron)` (implicit id) | `AddOrUpdate("id", () => ..., cron)`. Keep the old implicit id `{TypeName}.{MethodName}` to avoid duplicates |
| `AddOrUpdate(..., timeZone: tz, queue: q)` optional params | `new RecurringJobOptions { TimeZone = tz }` + `AddOrUpdate("id", "queue", ...)` |
| `RecurringJobOptions.QueueName` | queue overload `AddOrUpdate(id, queue, call, cron)` |
| `RecurringJob.Trigger(id)` / `IRecurringJobManager.Trigger` | `RecurringJob.TriggerJob(id)` / `IRecurringJobManagerV2.TriggerJob` (API-verified) |
| `BackgroundJob.ContinueWith(...)` | `ContinueJobWith(...)` (API-verified) |
| `IApplicationBuilder.UseHangfireServer()` (ASP.NET Core) | `services.AddHangfireServer()` (API-verified) |
| `BackgroundJobServer.Start()/Stop()` | constructor / `Dispose()` / `SendStop()` (API-verified) |

New in 1.8 (from the guide): first-class queue support on job creation
(`Enqueue("queue", ...)`), a `Deleted` state that can carry exceptions,
continuation options for try/catch/finally-style flows, better defaults,
and Dashboard improvements (full-width layout, optional dark mode).

## Upgrading to 1.7 (from 1.6)

1. Upgrade all packages (1.6 and 1.7 servers can coexist). Fix low-level API
   breaks if they apply:
   - `IBackgroundJobFactory.StateMachine` was added.
   - `CreatingContext/CreatedContext.InitialState` is `null` for recurring
     jobs. Use state filters instead.
   - Hangfire.AspNetCore: custom `IBackgroundJobFactory` /
     `IBackgroundJobPerformer` / `IBackgroundJobStateChanger` are used only
     if **all** of them are registered.
   - Hangfire.SqlServer: `IPersistentJobQueueMonitoringApi.Get*JobIds` now
     returns `IEnumerable<long>`.
2. Optionally set `StopTimeout` (e.g. 10 s) so jobs can finish on shutdown.
3. Schema 6 and 7 migrations: automatic only with `EnableHeavyMigrations`,
   otherwise manual in `SINGLE_USER` mode. 1.6.x is forward compatible with
   them, and 1.7 is backward compatible down to Schema 4.
4. After **all** servers run 1.7:

```csharp
GlobalConfiguration.Configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_170)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()   // ONLY if you never customized JSON settings;
                                          // otherwise .UseSerializerSettings(yourSettings)
    .UseSqlServerStorage("connection_string", new SqlServerStorageOptions
    {
        CommandBatchMaxTimeout = TimeSpan.FromMinutes(5),
        SlidingInvisibilityTimeout = TimeSpan.FromMinutes(5),
        QueuePollInterval = TimeSpan.Zero,
        UseRecommendedIsolationLevel = true,
        DisableGlobalLocks = true,     // requires Schema 7
        EnableHeavyMigrations = false
    });
```

Code-level hazards in 1.7:

- `UseRecommendedSerializerSettings` can break argument deserialization if
  you used `JobHelper.SetSerializerSettings`, `JsonConvert.DefaultSettings`,
  `[DefaultValue]`, or custom date formats.
- `BackgroundJobServerOptions.TaskScheduler = null` runs async continuations
  on the worker thread. Code that blocks on `.Result` /
  `.GetAwaiter().GetResult()` can deadlock.

## Version-specific API quick reference

| API / behavior | Since |
|---|---|
| `GlobalConfiguration` as the configuration entry point | 1.4 |
| Unique server ids via GUID (no manual `ServerName` needed) | 1.5 |
| `CancellationToken` job parameters; `TimeSpan.Zero` poll interval with sliding invisibility; `SetDataCompatibilityLevel` | 1.7.0 |
| Dash allowed in queue names | 1.7.6 |
| `MapHangfireDashboard` (endpoint routing) | Hangfire.AspNetCore 1.7.8 |
| Explicit queue overloads, continuation options for try/catch/finally, schema auto-detection, Dashboard dark mode | 1.8 (documented) |
| `JobContinuationOptions.OnlyOnDeletedState`, `RecurringJob.TriggerJob` | Present in 1.8.25 (API-verified). The docs don't state the exact version that introduced them |
| Redis Sentinel | Hangfire.Pro.Redis 3.1.0 |
| Nested batches, batch modification, batch continuations for jobs | Hangfire.Pro 2.0 (continuations inside batches: 2.1.0) |

## Migrating from other schedulers (engineering guidance)

- **From `IHostedService` / timers**: move periodic work to recurring jobs
  with explicit ids. Remove the in-process timers so that work isn't
  duplicated across instances.
- **From Quartz.NET**: map triggers to CRON plus `RecurringJobOptions.TimeZone`.
  Quartz job data maps become method arguments (ids). Quartz
  `[DisallowConcurrentExecution]` roughly maps to
  `[DisableConcurrentExecution]` (best-effort).
- **From fire-and-forget `Task.Run` in controllers**: replace with
  `IBackgroundJobClient.Enqueue`, and pass ids instead of entities or
  `HttpContext`-dependent state.
