# Background Processing: Servers, Workers, Queues, Cancellation

Sources: `background-processing/*` (index, processing-background-jobs,
configuring-degree-of-parallelism, configuring-queues,
placing-processing-into-another-process, running-multiple-server-instances),
`background-methods/using-cancellation-tokens.html`,
`upgrade-guides/upgrading-to-hangfire-1.7.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

## The server

`BackgroundJobServer` (or `AddHangfireServer` in ASP.NET Core / Generic
Host) hosts several components:

- **Workers**: listen on queues and perform jobs (a dedicated, limited
  thread pool, not the CLR thread pool).
- **Schedule poller**: moves due delayed jobs to their queues.
- **Recurring job scheduler**: enqueues due recurring jobs.
- **Expiration manager**: deletes expired data and keeps storage small.
- Heartbeats, server watchdog, and cancellation watcher.

The server does not depend on ASP.NET, so it can run in any process.
**Don't create a server** in an app instance that shouldn't process jobs.

### Graceful shutdown

- Always `Dispose()` a manually created server. `Dispose` **blocks** until
  the components stop, and workers put interrupted jobs back on their
  queues.
- Hangfire still survives an unexpected termination: interrupted jobs are
  retried later. This is slower and less clean.
- `StopTimeout` (1.7 guide): how long running jobs get to finish when the
  server stops before they are aborted. `ShutdownTimeout`: the overall
  wait. Both are `BackgroundJobServerOptions` properties.
- `BackgroundJobServer.SendStop()`, `WaitForShutdown(TimeSpan)`, and
  `WaitForShutdownAsync(CancellationToken)` are API-verified.
  `Start()` / `Stop()` are `[Obsolete]`.

```csharp
var options = new BackgroundJobServerOptions { StopTimeout = TimeSpan.FromSeconds(10) };
using var server = new BackgroundJobServer(options);
```

## `BackgroundJobServerOptions` (1.8.25)

| Property | Default / note |
|---|---|
| `WorkerCount` | Docs: `Environment.ProcessorCount * 5`. **Measured in 1.8.25: `Math.Min(ProcessorCount * 5, 20)`** (20 on a 10-core machine; the docs' own startup log also shows `Worker count: 20`) |
| `Queues` | `{ "default" }` |
| `ServerName` | Machine name. Since 1.5, server ids are made unique with a GUID |
| `SchedulePollingInterval` | 15 s (documented) |
| `CancellationCheckInterval` | 5 s (documented) |
| `StopTimeout`, `ShutdownTimeout` | Shutdown timings (the docs show `StopTimeout = 10s` as an example; the startup log shows `Shutdown timeout: 00:00:15`) |
| `HeartbeatInterval`, `ServerCheckInterval`, `ServerTimeout` | Server liveness detection (API-verified) |
| `IsLightweightServer` | API-verified. A server that runs workers only, without storage-wide processes such as the schedulers |
| `TaskScheduler` | `TaskScheduler.Default`. With `null`, async continuations run on the worker thread, which uses fewer threads but can deadlock code that blocks on `.Result` (1.7 guide) |
| `Activator`, `FilterProvider`, `TimeZoneResolver`, `WorkerThreadConfigurationAction`, `MaxDegreeOfParallelismForSchedulers` | Advanced (API-verified) |

## Degree of parallelism

```csharp
// ASP.NET Core
builder.Services.AddHangfireServer(o => o.WorkerCount = Environment.ProcessorCount * 5); // explicit: lifts the 20 cap

// Console / Windows Service
var server = new BackgroundJobServer(new BackgroundJobServerOptions
{
    WorkerCount = Environment.ProcessorCount * 5   // documented formula; 1.8.25 default caps it at 20
});
```

Engineering guidance:

- For **I/O-bound** jobs (HTTP, database, email), the default is usually
  fine.
- For **CPU-bound** jobs, use about `ProcessorCount`.
- Every worker can hold a storage connection. Size the database connection
  pool (`Max Pool Size`) for the total number of workers across all servers,
  plus Dashboard and client traffic.
- Use separate servers with small `WorkerCount` values on dedicated queues
  to cap concurrency for a resource. Hangfire.Ace throttling is the
  commercial alternative.

## Queues

```csharp
[Queue("alpha")]
public void SomeMethod() { }

// 1.8+: explicit queue at creation time (storage support required)
client.Enqueue("alpha", () => SomeMethod());
```

```csharp
builder.Services.AddHangfireServer(options =>
{
    options.Queues = new[] { "alpha", "beta", "default" };
});
```

- Queue names: **lowercase letters, digits, underscore, and dash** (dash
  since 1.7.6). No uppercase letters or spaces.
- A server **only processes the queues it lists**. A job enqueued to a
  queue that no server listens to stays *Enqueued* forever. This is a
  classic "stuck job" cause.
- **Processing order depends on storage**:
  - Hangfire.SqlServer: alphanumeric order of the names. The array order
    is **ignored**.
  - Hangfire.Pro.Redis: array order. Lower index is processed first.
  - Portable trick: name queues so that alphabetical order matches priority
    (`a_critical`, `b_default`, `c_low`) if you need the same behavior on
    both. This is an engineering recommendation.
- `[Queue]` is applied at **creation** (state election). Changing the
  attribute later doesn't move jobs that already exist.
- Prefer the 1.8 explicit-queue overloads to `RecurringJobOptions.QueueName`
  (obsolete). The 1.8 upgrade guide says the explicit form also makes
  re-queueing put the job back on the same queue.

### Dedicated servers per workload

```csharp
builder.Services.AddHangfireServer(o =>
{
    o.ServerName = $"{Environment.MachineName}:default";
    o.Queues = new[] { "critical", "default" };
});

builder.Services.AddHangfireServer(o =>
{
    o.ServerName = $"{Environment.MachineName}:reports";
    o.Queues = new[] { "reports" };
    o.WorkerCount = 2;          // cap heavy report generation
});
```

## Multiple servers and distributed processing

- You can run **any number** of servers in one process, on one machine, or
  on many machines against the same storage. Coordination uses
  **distributed locks** in storage. Since 1.5 no extra configuration is
  needed, because server ids include a GUID. The old "set a unique
  `ServerName` per instance" guidance is obsolete. Setting `ServerName` is
  still useful for readability in the Dashboard.
- Hangfire is **web farm / web garden friendly** by default.
- All clients and servers must use the **same storage** and the **same code
  base** (job types and methods). In a rolling deployment, old servers may
  pick up jobs that reference new methods and fail with a "type/method not
  found" error. Plan deployments around this (see
  [best-practices.md](best-practices.md#evolving-job-signatures-safely)).

## Placing processing into another process

Good reasons (documented):

- Background work consumes too much CPU or memory and hurts the web app.
- Long-running jobs keep being aborted by app-pool recycles or deployments.

Doubtful reasons (documented): saving thread-pool threads (Hangfire already
uses its own threads), or web farm synchronization (already handled).

How: remove `AddHangfireServer` / `new BackgroundJobServer()` /
`app.UseHangfireServer()` from the web app, keep `AddHangfire` (client +
Dashboard), and host the server in a console app, Windows Service, or Worker
Service against the same storage. The client can reference only
**interfaces**, and the server provides the implementations.

## Cancellation tokens

Hangfire cancels a job's token when the **server is shutting down** (the job
is put back at the **front** of its queue and processed after restart), or
when the **job's state changes** while it is running (for example, it was
deleted from the Dashboard). Use tokens wherever possible. They shorten
shutdown time and avoid aborts.

### `CancellationToken` (1.7+, preferred)

```csharp
public async Task LongRunningMethod(CancellationToken token)
{
    for (var i = 0; i < int.MaxValue; i++)
    {
        await Task.Delay(TimeSpan.FromSeconds(1), token);
    }
}

// Any token works at enqueue time; it is replaced just before execution.
BackgroundJob.Enqueue<IService>(x => x.LongRunningMethod(CancellationToken.None));
```

- A background process polls storage for state changes of running jobs that
  take a token, every `CancellationCheckInterval` (default 5 s). It is fully
  asynchronous, so checking `token.IsCancellationRequested` in tight loops
  is cheap.
- Pass the token to every async API you call (`HttpClient`, EF Core,
  `Task.Delay`).
- When a job is cancelled due to shutdown, `OperationCanceledException` is
  expected. Don't catch and swallow it. Let it propagate so Hangfire can
  re-queue the job.

### `IJobCancellationToken` (obsolete, backward compatibility only)

```csharp
public void LongRunningMethod(IJobCancellationToken cancellationToken)
{
    for (var i = 0; i < int.MaxValue; i++)
    {
        cancellationToken.ThrowIfCancellationRequested();
        Thread.Sleep(TimeSpan.FromSeconds(1));
    }
}

BackgroundJob.Enqueue(() => LongRunningMethod(JobCancellationToken.Null));
```

Hangfire injects the real instance at runtime.
`IJobCancellationToken.ShutdownToken` exposes a regular `CancellationToken`
when you need to bridge to async APIs.
