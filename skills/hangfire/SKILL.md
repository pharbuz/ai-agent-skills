---
name: hangfire
description: >-
  Implement, configure, review, and troubleshoot .NET/C# background jobs with
  Hangfire (Core, AspNetCore, NetCore, SqlServer, InMemory, Pro, Pro.Redis,
  Throttling). Use WHENEVER code or the user mentions Hangfire,
  BackgroundJob.Enqueue/Schedule/ContinueJobWith, IBackgroundJobClient,
  RecurringJob.AddOrUpdate, IRecurringJobManager, Cron, BackgroundJobServer,
  AddHangfire/AddHangfireServer, Use/MapHangfireDashboard,
  IDashboardAuthorizationFilter, GlobalConfiguration, UseSqlServerStorage,
  UseRedisStorage, AutomaticRetry, DisableConcurrentExecution, [Queue], job
  filters, JobActivator, SetDataCompatibilityLevel, BatchJob, or [Mutex]/[Semaphore]
  throttling; or asks to add fire-and-forget, delayed, recurring/CRON, or
  continuation jobs, secure the Dashboard, size workers and queues, run
  distributed workers, make jobs idempotent, upgrade to 1.7/1.8, keep IIS/Azure
  always on, or debug stuck, failing, duplicated, or never-firing jobs.
---

# Hangfire

Hangfire persists method calls as **background jobs** in storage. **Servers**
(dedicated worker threads in any .NET process) fetch the jobs, run them with
automatic retries, and expose everything in a **Dashboard**. This skill is
distilled from the official docs at <https://docs.hangfire.io>
(45 pages, see [documentation-sources.md](references/documentation-sources.md)).
The API was cross-checked against **Hangfire 1.8.25**.

## First, inspect the project

```bash
dotnet list package | grep -i -E "hangfire|SqlClient|Newtonsoft"
grep -rn -E "AddHangfire|UseHangfire|MapHangfire|GlobalConfiguration|BackgroundJobServer|RecurringJob|SetDataCompatibilityLevel" --include=*.cs .
```

Determine the following before you write code:

1. **Version**: 1.8.x is current. 1.7/1.6 need upgrade care
   ([migration-and-compatibility.md](references/migration-and-compatibility.md)).
   All Hangfire packages must be on one version across every client and
   server.
2. **Host**: ASP.NET Core / Worker Service (`AddHangfire` + `AddHangfireServer`),
   or .NET Framework / OWIN / `Global.asax` / Windows Service
   (`GlobalConfiguration` + `BackgroundJobServer`).
3. **Storage**: SQL Server (default, open source), Redis (**Pro, paid**),
   InMemory (tests and dev only), or a community storage.
4. **Topology**: which processes enqueue (clients), which ones process
   (servers), and which queues each server listens to.
5. **Licensing**: does the project already reference `Hangfire.Pro*` or
   `Hangfire.Throttling`? If not, don't introduce paid features silently
   ([commercial-features.md](references/commercial-features.md)).

## Canonical setup (ASP.NET Core, SQL Server, new 1.8 install)

```bash
dotnet add package Hangfire.Core
dotnet add package Hangfire.AspNetCore
dotnet add package Hangfire.SqlServer
dotnet add package Microsoft.Data.SqlClient
dotnet add package Newtonsoft.Json   # >= 13.0.1; Hangfire.Core 1.8.25 otherwise pulls 11.0.1 (GHSA-5crp-9r3c-p9vr)
```

```csharp
using Hangfire;
using Hangfire.Dashboard; // GetHttpContext()

builder.Services.AddHangfire(c => c
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180) // new installs only
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(builder.Configuration.GetConnectionString("HangfireConnection")));

builder.Services.AddHangfireServer(o => o.Queues = new[] { "critical", "default" });

var app = builder.Build();
app.UseAuthentication();
app.UseAuthorization();
app.MapHangfireDashboardWithAuthorizationPolicy("HangfireDashboard", "/hangfire",
    new DashboardOptions { IsReadOnlyFunc = ctx => !ctx.GetHttpContext().User.IsInRole("HangfireAdmin") });
```

Set the log level for `"Hangfire": "Information"` in `appsettings.json`. The
complete, compiled program is in
[examples/AspNetCoreProgram.cs](examples/AspNetCoreProgram.cs).

## Creating jobs: inject `IBackgroundJobClient` / `IRecurringJobManager`

```csharp
jobs.Enqueue<IEmailSender>(x => x.SendWelcomeAsync(userId, CancellationToken.None));       // fire-and-forget
jobs.Enqueue<IReports>("reports", x => x.BuildAsync(reportId, CancellationToken.None));    // explicit queue (1.8)
jobs.Schedule<IReminders>(x => x.Remind(orderId), TimeSpan.FromDays(1));                  // delayed
var id = jobs.Enqueue<IImporter>(x => x.Import(fileId));
jobs.ContinueJobWith<INotifier>(id, x => x.Done(fileId));                                 // continuation (on success)
recurring.AddOrUpdate<IInvoices>("invoices:close-day", x => x.CloseDayAsync(CancellationToken.None),
    Cron.Daily(2, 30), new RecurringJobOptions { TimeZone = TimeZoneInfo.Utc });            // recurring, explicit id
```

The static `BackgroundJob` / `RecurringJob` facades are fine in scripts.
Prefer the interfaces in application code, because you can test them.

## Non-negotiable rules

- **Expression trees, not delegates.** Only the type, method, parameter
  types, and argument *values* are stored. No captured state, no
  `HttpContext`, no current user, no `ref`/`out`.
- **Pass ids, not entities.** Re-load data inside the job, and expect it to
  be stale, changed, or missing.
- **At-least-once execution.** Jobs must be **idempotent** (reentrant):
  retries, crashes, timeouts, and manual requeues all re-run them.
- **Async jobs** return `Task`, accept a `CancellationToken` (pass
  `CancellationToken.None` at enqueue time; Hangfire substitutes the real
  one), and never block on `.Result`.
- **Same storage + same code base** for every client and server. Deploy
  servers before clients when you add job methods. Keep old method
  signatures until their jobs drain.
- **Every queue needs a listening server.** Queue names are lowercase
  `[a-z0-9_-]`. SQL Server processes queues in alphabetical order, Redis in
  array order.
- **Dashboard is local-only by default.** Remote access needs `Authorization`
  filters or `MapHangfireDashboardWithAuthorizationPolicy`. Restrict it to a
  role, keep it read-only for viewers, and place it after authentication
  middleware.
- **Servers must stay alive.** Delayed and recurring jobs only fire while a
  server runs. Use IIS AlwaysRunning plus preload, Azure Always On, or a
  separate Worker Service.
- **Recurring jobs**: explicit, stable, unique ids. Use the 1.8 overloads
  (`AddOrUpdate(id, [queue,] call, cron, options)`, `TriggerJob`). Never use
  the obsolete implicit-id / `timeZone:` / `queue:` / `Trigger` forms.
- **Compatibility level**: raise `SetDataCompatibilityLevel` only after
  **all** servers run the new version. Don't turn on
  `UseRecommendedSerializerSettings` over existing custom JSON settings.
- In ASP.NET Core, use `services.AddHangfireServer()`.
  `app.UseHangfireServer()` is obsolete.
- Filters on jobs enqueued **by interface** belong on the **interface**.
- Global filters registered via `AddHangfire((sp, c) => ...)` live forever,
  so their dependencies must be Singleton or Transient.

## Decision guide

| Need | Use | Reference |
|---|---|---|
| Offload work from a request | `Enqueue` | [background-jobs.md](references/background-jobs.md) |
| Run later / at a time | `Schedule(TimeSpan / DateTimeOffset)` | [background-jobs.md](references/background-jobs.md) |
| Periodic work | `IRecurringJobManager.AddOrUpdate` + CRON | [recurring-jobs.md](references/recurring-jobs.md) |
| A then B | `ContinueJobWith` + `JobContinuationOptions` | [background-jobs.md](references/background-jobs.md#continuations) |
| Create many jobs atomically, fan-in | Pro `BatchJob` (paid) | [batches.md](references/batches.md) |
| Prioritize or isolate workloads | `[Queue]` / queue overloads + per-queue servers | [background-processing.md](references/background-processing.md#queues) |
| Limit concurrency | Dedicated server with small `WorkerCount`; `[DisableConcurrentExecution]` (best-effort); Ace `[Mutex]`/`[Semaphore]` (paid) | [background-processing.md](references/background-processing.md), [throttling.md](references/throttling.md) |
| Rate-limit an API | Ace fixed/sliding/dynamic windows (paid) or an in-job token bucket | [throttling.md](references/throttling.md) |
| Retry policy | `[AutomaticRetry(Attempts, DelaysInSeconds, ExceptOn, OnAttemptsExceeded)]` | [retries-and-error-handling.md](references/retries-and-error-handling.md) |
| Cross-cutting behavior / ambient context | Job filters + job parameters | [job-filters.md](references/job-filters.md) |
| Highest throughput | Hangfire.Pro.Redis (paid, `noeviction`) | [storage-redis-and-alternatives.md](references/storage-redis-and-alternatives.md) |
| Tests / local dev | `UseInMemoryStorage()` | [testing.md](references/testing.md) |

## Workflows

**Integrate into an app**: install packages → configure storage
([storage-sql-server.md](references/storage-sql-server.md)) → `AddHangfire` →
`AddHangfireServer` where processing should happen → Dashboard with
authorization ([dashboard-and-security.md](references/dashboard-and-security.md))
→ logging → register recurring jobs at startup
([examples/RecurringJobsRegistration.cs](examples/RecurringJobsRegistration.cs)).

**Write a job**: interface + implementation resolved by DI
([dependency-injection.md](references/dependency-injection.md)) → id
arguments → idempotency guard → `CancellationToken` → retry attribute on the
interface → unit test that verifies `IBackgroundJobClient.Create`
([examples/IdempotentJob.cs](examples/IdempotentJob.cs),
[examples/JobCreationTests.cs](examples/JobCreationTests.cs)).

**Distributed workers**: web tier = client + Dashboard. Worker Service(s) =
`AddHangfireServer` with queue-specific servers
([examples/WorkerServiceProgram.cs](examples/WorkerServiceProgram.cs)). Use
one storage and one code base, and size `WorkerCount` against the DB pool.

**Troubleshoot**: check logs (`Hangfire` at Information) → Dashboard Servers
page (any alive? which queues?) → the job's state history → the symptom table
in [troubleshooting.md](references/troubleshooting.md).

**Production review**: run the checklist in
[best-practices.md](references/best-practices.md#code-review-checklist-for-an-existing-hangfire-implementation)
and [deployment-and-production.md](references/deployment-and-production.md#production-readiness-checklist-engineering).

**Upgrade**: packages everywhere → schema migration → enable new config
([migration-and-compatibility.md](references/migration-and-compatibility.md)).

## Verified facts that differ from the official docs

- Default `WorkerCount` in 1.8.25 is `Math.Min(ProcessorCount * 5, 20)`. The
  docs say `ProcessorCount * 5`.
- `RecurringJob.Trigger`, `BackgroundJob.ContinueWith`, the implicit-id and
  optional-parameter `AddOrUpdate` overloads, and
  `IApplicationBuilder.UseHangfireServer` are `[Obsolete]`.
  `DashboardOptions.AuthorizationFilters` no longer exists (use
  `Authorization`).
- `SqlClientFactory` takes an instance (`SqlClientFactory.Instance`), not a
  type name. Recurring jobs default to the **UTC** time zone.
- The docs' CRON example `"0 12 * */2"` is invalid (4 fields).

The full errata list is in
[documentation-sources.md](references/documentation-sources.md#documentation-errata-found-during-validation).

## Reference map

| File | Contents |
|---|---|
| [architecture-and-installation.md](references/architecture-and-installation.md) | Client/storage/server model, requirements, packages |
| [aspnet-core-integration.md](references/aspnet-core-integration.md) | `AddHangfire`, `AddHangfireServer`, minimal hosting, Worker Service |
| [aspnet-framework-and-other-hosts.md](references/aspnet-framework-and-other-hosts.md) | OWIN, `Global.asax`, `Hangfire.AspNet`, console, Windows Service |
| [configuration-and-serialization.md](references/configuration-and-serialization.md) | `GlobalConfiguration`, compatibility levels, JSON, states, expiration |
| [background-jobs.md](references/background-jobs.md) | Enqueue, Schedule, continuations, arguments, job management |
| [recurring-jobs.md](references/recurring-jobs.md) | `AddOrUpdate`, CRON, time zones, 1.8 deprecations, overlap |
| [dependency-injection.md](references/dependency-injection.md) | `JobActivator`, DI scopes, no `HttpContext` |
| [background-processing.md](references/background-processing.md) | Servers, workers, queues, multiple servers, cancellation, shutdown |
| [storage-sql-server.md](references/storage-sql-server.md) | SQL Server options, schema, permissions, MSMQ (deprecated) |
| [storage-redis-and-alternatives.md](references/storage-redis-and-alternatives.md) | Pro.Redis, InMemory, choosing a storage |
| [retries-and-error-handling.md](references/retries-and-error-handling.md) | `AutomaticRetry`, failed jobs, idempotency |
| [job-filters.md](references/job-filters.md) | Filter interfaces, job parameters, built-in filters |
| [dashboard-and-security.md](references/dashboard-and-security.md) | Authorization, read-only, options, multiple dashboards |
| [logging-and-monitoring.md](references/logging-and-monitoring.md) | Logging, log levels, monitoring API, perf counters, progress |
| [testing.md](references/testing.md) | Mocking clients, InMemory integration tests |
| [deployment-and-production.md](references/deployment-and-production.md) | IIS always-running, Azure, production checklist |
| [migration-and-compatibility.md](references/migration-and-compatibility.md) | 1.7/1.8 upgrades, deprecations, version table |
| [batches.md](references/batches.md) | Pro batches (paid) |
| [throttling.md](references/throttling.md) | Ace throttling (paid) |
| [commercial-features.md](references/commercial-features.md) | Open-source vs Pro vs Ace |
| [best-practices.md](references/best-practices.md) | Documented practices, patterns, review checklist |
| [troubleshooting.md](references/troubleshooting.md) | Symptom → cause → fix |
| [documentation-sources.md](references/documentation-sources.md) | Coverage manifest, attribution, errata, validation status |

Examples live in [examples/](examples/README.md), and documentation images
in [assets/images/](assets/images/).
