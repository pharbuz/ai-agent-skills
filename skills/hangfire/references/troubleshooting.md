# Troubleshooting

Symptom-driven guide. Each entry gives the likely causes in order of
frequency, the checks to run, and the fix. Sources are the documentation
pages cited inline. Items marked *(engineering)* are not stated in the docs.

## First steps for any problem

1. **Logs**: set the `Hangfire` category to `Information`. Use `Debug`
   temporarily for "why isn't anything processed" (see
   [logging-and-monitoring.md](logging-and-monitoring.md)).
2. **Dashboard → Servers**: is any server alive? Which queues does it
   listen to, and with how many workers?
3. **Dashboard → Jobs**: what is the job's state, and what does its state
   history say (server, worker, exception)?

## Jobs stay in *Enqueued* (never processed)

| Cause | Check / fix |
|---|---|
| No server running (not registered, or app idle/recycled in IIS) | Servers page is empty. Add `AddHangfireServer` or `new BackgroundJobServer()`. Make the app always running, or move processing to a worker ([deployment-and-production.md](deployment-and-production.md)) |
| No server listens to the job's queue | Compare the job's queue with `BackgroundJobServerOptions.Queues`. Add the queue, or a server for it ([background-processing.md](background-processing.md#queues)) |
| Invalid queue name (uppercase, spaces) | Use lowercase letters, digits, `_`, `-` only |
| Server uses a different storage/connection string/schema or Redis prefix than the client | Compare storage configuration in both processes. The Dashboard of each storage shows its own data |
| All workers busy with long jobs | Processing count equals the worker count. Add workers or servers, or isolate long jobs on their own queue |
| SQL Server polling delay | Older options with a large `QueuePollInterval`. Use the 1.8 defaults, or `SlidingInvisibilityTimeout` + `QueuePollInterval = TimeSpan.Zero` |

## Delayed or recurring jobs don't fire on time

- No server is running when they're due. They're enqueued only by a live
  server (schedule poller every 15 s; recurring scheduler about every
  minute). In IIS, enable AlwaysRunning, preload, and idle timeout 0, or
  use Azure Always On.
- Wrong time zone. Recurring jobs use UTC unless `RecurringJobOptions.TimeZone`
  is set *(engineering)*.
- Invalid CRON (e.g. the 4-field docs example `"0 12 * */2"`). Check the
  *Recurring Jobs* page for errors and next execution.
- Duplicate or overwritten ids. A single job exists per id (and ids may be
  case-sensitive). Multiple `AddOrUpdate` calls with the same id overwrite
  each other.
- 1.8 implicit-id migration created a second recurring job. Remove the
  orphaned id with `RemoveIfExists`.

## Jobs fail immediately with type/method load errors

- Client and server code bases differ (different deploy versions, a renamed
  type or method, a missing assembly on the server). Deploy the same code,
  or keep the old signatures (see
  [best-practices.md](best-practices.md#evolving-job-signatures-safely)).
- Assembly version mismatch with the default type serializer. Consider
  `UseSimpleAssemblyNameTypeSerializer` (new installs or after upgrade).
- The job was enqueued against a concrete class that isn't in the server
  process. Enqueue against interfaces that the server implements.

## Activation errors (`JobActivator` / DI)

- No parameterless constructor and no DI activator. Use `AddHangfire`
  (ASP.NET Core) or `UseActivator` ([dependency-injection.md](dependency-injection.md)).
- A dependency is registered per HTTP request (`InRequestScope`,
  `InstancePerHttpRequest`, or `IHttpContextAccessor` usage). No request
  exists in a job, so register a non-request lifetime.
- A filter registered via `AddHangfire((provider, c) => ...)` depends on a
  **Scoped** service. It must be Singleton or Transient.

## Jobs run more than once / duplicates

Expected under **at-least-once** semantics. Causes: retries after an
exception, server crash or shutdown (re-queued), invisibility timeout
expiry during very long jobs, manual Requeue, overlapping recurring runs,
or a non-atomic loop of `Enqueue` calls interrupted midway. Fixes: make jobs
idempotent ([retries-and-error-handling.md](retries-and-error-handling.md)),
use `DisableConcurrentExecution` (best-effort), and consider Pro batches
for atomic creation or Ace mutexes for exclusion.

## Jobs stuck in *Processing*

- The server died mid-job. The job returns to the queue after the storage's
  invisibility/recovery mechanism runs (SQL Server sliding invisibility: 5
  min by default in 1.8; the Redis docs mention 30 min for older versions).
  On SQL Server this needs no action. Check Servers for dead entries,
  which are removed after server timeout.
- The job is genuinely long-running or hung (waiting on I/O without a
  timeout). Add timeouts and `CancellationToken` support.
- Deleting a running job from the Dashboard only cancels it **cooperatively**,
  through its `CancellationToken` (polled every `CancellationCheckInterval`).
  Code that ignores the token keeps running.

## Many jobs in *Failed*

- Look at the exception details on the Failed page. Fix the bug, deploy,
  then **Requeue** ("fix-deploy-retry").
- Failed jobs **never expire**. Delete jobs that can't be fixed, or use
  `AutomaticRetry(OnAttemptsExceeded = AttemptsExceededAction.Delete)` for
  disposable work.
- Retry storms against an outage: tune `DelaysInSeconds`, and use
  `ExceptOn` for permanent errors.
- Throttled jobs (Ace) end up Failed if `UseThrottling()` was not called, or
  if a semaphore doesn't exist.

## Dashboard problems

| Symptom | Cause / fix |
|---|---|
| 401/403 in production, works locally | Default local-only authorization. Configure `Authorization` filters or `MapHangfireDashboardWithAuthorizationPolicy` ([dashboard-and-security.md](dashboard-and-security.md)) |
| `RequireAuthorization()` added but still denied | `MapHangfireDashboard` still has the local-only filter. Use the policy overload, or custom filters |
| Authenticated user still denied | The Dashboard is registered **before** the authentication middleware. Move it after |
| ASP.NET (System.Web): strange Dashboard or graceful-shutdown issues | Install `Microsoft.Owin.Host.SystemWeb` |
| `EntryPointNotFoundException ... OwinStartupAttribute` | `Hangfire.AspNet` with `Global.asax` only. Add `owin:AutomaticAppStartup=false`, or add a Startup class |
| No Dashboard with `Global.asax` setup | Dashboard needs the OWIN Startup path |
| Broken links behind a reverse proxy / sub-path | Set `PrefixPath` / `AppPath` *(engineering)* |
| Retry/Delete buttons fail with 403 | Antiforgery token not accepted (cookies/proxy). Fix the antiforgery setup rather than setting `IgnoreAntiforgeryToken` *(engineering)* |

## SQL Server issues

- **Startup fails: permission denied creating objects**: the login can't
  create the `HangFire` schema/tables. Grant the documented least privileges,
  or pre-create the schema and set `PrepareSchemaIfNecessary = false`.
- **SSL/certificate errors after upgrading to 1.8**: Microsoft.Data.SqlClient
  encrypts by default. Use a trusted certificate, or
  `TrustServerCertificate=true` (dev only), or stay on
  `System.Data.SqlClient`.
- **"No SQL client" / provider errors in 1.8**: reference
  `Microsoft.Data.SqlClient` or `System.Data.SqlClient` explicitly.
- **Deadlocks or long locks during upgrade**: heavy migrations. Apply them
  manually in `SINGLE_USER` mode off-hours ([migration-and-compatibility.md](migration-and-compatibility.md)).
- **High DB load**: polling interval, too many workers, large arguments,
  huge succeeded/deleted history. Tune `WorkerCount`, keep arguments small,
  and shorten `WithJobExpirationTimeout` if needed.

## Redis (Pro) issues

- **Jobs or keys disappear**: an eviction policy other than `noeviction`
  (common on Azure Cache / ElastiCache defaults).
- **CROSSSLOT / transaction errors on a cluster**: use a hash-tagged
  `Prefix` (`"{hangfire-1}:"`).
- **Environments see each other's jobs**: shared Redis with the same
  `Prefix`. Use a unique prefix per environment.
- **ElastiCache Serverless transaction errors**: set
  `UseExperimentalTransactions = true` and use a hash-tagged prefix.

## Shutdown and deployment issues

- Jobs aborted or restarted on every deploy: long jobs without
  `CancellationToken`, or `StopTimeout` / host shutdown timeout too short.
  Make jobs cancellable and resumable, or move them to a long-lived worker
  process.
- Jobs after an upgrade fail on old servers: compatibility level raised
  before all servers were upgraded. Lower it until every server runs the
  new version.
- Async jobs deadlock: `.Result` / `.GetAwaiter().GetResult()` combined with
  `TaskScheduler = null`. Use `await` throughout.

## Logging shows nothing

- .NET Framework: no supported logging library detected (falls back to
  `NoOpLogger`), or several are present. Call `UseSerilogLogProvider()` etc.
  explicitly.
- .NET Core: the `Hangfire` log category is filtered below `Information`.
- Client-only process: client methods don't log, they throw.
