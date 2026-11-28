# Logging, Monitoring, and Progress Tracking

Sources: `configuration/configuring-logging.html`,
`deployment-to-production/performance-counters.html`,
`background-processing/tracking-progress.html`, `tutorials/highlight.html`,
plus the 1.8.25 API (see [documentation-sources.md](documentation-sources.md)).

## Why logging matters

The Dashboard only shows what was written to storage. Connectivity
problems, storage timeouts, and server start/stop events are visible **only
in logs**. Exceptions are thrown in background threads and can go
unnoticed. Client methods don't log: they **throw** on errors. Servers log.

## .NET Core / ASP.NET Core

`Hangfire.NetCore` / `Hangfire.AspNetCore` route Hangfire logs to
`Microsoft.Extensions.Logging` automatically when you call `AddHangfire`.
Raise the `Hangfire` category to `Information` so you see server lifetime
events:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Warning",
      "Hangfire": "Information"
    }
  }
}
```

## .NET Framework (LibLog-based)

Hangfire uses LibLog. It auto-detects, by reflection and in this order:
**Serilog, NLog, Log4Net, EntLib Logging, Loupe, Elmah**. Auto-wiring works
when only one of them is referenced. To choose explicitly (the last call
wins):

```csharp
GlobalConfiguration.Configuration
    .UseSerilogLogProvider();   // or UseNLogLogProvider(), UseLog4NetLogProvider(),
                                // UseEntLibLogProvider(), UseLoupeLogProvider(), UseElmahLogProvider()
```

If the required assembly is missing, these calls can throw at runtime. If no
logger is found, Hangfire logs nothing (`NoOpLogger`).

### Console logger (development only)

```csharp
GlobalConfiguration.Configuration.UseColouredConsoleLogProvider();
```

Don't use it in production. It takes a global lock on every write.

### Custom log provider

```csharp
using Hangfire.Logging;

public class CustomLogger : ILog
{
    public string Name { get; set; }

    public bool Log(LogLevel logLevel, Func<string> messageFunc, Exception exception = null)
    {
        if (messageFunc == null)
        {
            // LibLog probes "is this level enabled?" with a null messageFunc.
            return logLevel > LogLevel.Info;
        }

        Console.WriteLine($"{logLevel}: {Name} {messageFunc()} {exception}");
        return true;
    }
}

public class CustomLogProvider : ILogProvider
{
    // Names are usually type names, e.g. "Hangfire.Server.RecurringJobScheduler".
    public ILog GetLogger(string name) => new CustomLogger { Name = name };
}

GlobalConfiguration.Configuration.UseLogProvider(new CustomLogProvider());
```

## Log level semantics (documented)

| Level | Meaning in Hangfire |
|---|---|
| `Trace` | Debugging Hangfire internals |
| `Debug` | Why processing doesn't work. High volume. Enable temporarily |
| `Info` | **Recommended minimum.** Server start/stop, the most important events. Hangfire logs as little as possible from here up |
| `Warn` | Processing delayed. An automatic retry will follow (e.g. a job retry attempt) |
| `Error` | A process or job can't do its work due to a lasting external error, usually after several retries. Usually no restart needed: Hangfire retries automatically |
| `Fatal` | The server will stop processing, and manual intervention is required. Almost unused |

Alerting suggestion (engineering): alert on `Error`/`Fatal` from `Hangfire.*`
categories, on server-stop events outside deployments, and on growing
Failed-job or queue-length counts (below).

## Programmatic monitoring (API-verified)

`JobStorage.Current.GetMonitoringApi()` returns `IMonitoringApi`. You can
build health checks or metrics exporters on top of it:

```csharp
var monitoring = JobStorage.Current.GetMonitoringApi();
var stats = monitoring.GetStatistics();     // Enqueued, Failed, Processing, Scheduled, Servers, ...
long failed = monitoring.FailedCount();
long enqueued = monitoring.EnqueuedCount("default");
var servers = monitoring.Servers();         // heartbeat, queues, worker count
```

In DI apps, inject `JobStorage` (registered by `AddHangfire`) instead of
using `JobStorage.Current`. A health-check example is in
[`../examples/AspNetCoreProgram.cs`](../examples/AspNetCoreProgram.cs).

## Performance counters (Hangfire Pro, Windows only)

**Commercial**, package `Hangfire.Pro.PerformanceCounters`. As documented,
not compiled.

1. On **every machine**: `hangfire-perf ipc` installs or updates the
   counters, and `hangfire-perf upc` uninstalls them.
2. Initialize: `PerformanceCounters.Initialize("unique-app-id");` or, in an
   OWIN Startup, `app.UseHangfirePerformanceCounters();`.
3. Add the IIS/ASP.NET identity to the **Performance Monitor Users** group.

Counters: Creation Process Executions (and /Sec), Performance Process
Executions (and /Sec), Transitions to Succeeded State (and /Sec),
Transitions to Failed State/Sec.

![Performance Monitor showing Hangfire counters](../assets/images/perfmon.png)

## Tracking job progress from the UI

Background work has **latency** (the time between enqueue and execution),
which you can reduce but never eliminate. The UI must handle "not done yet"
(the highlighter tutorial). Two documented approaches:

1. **Polling**: the client polls an endpoint that checks a result column
   (e.g. `HighlightedCode == null` → `204 No Content`). For progress
   percentages, add a `Status` or `Progress` column that the job updates.
2. **Server push**: the job notifies clients when it is done. The docs use
   classic ASP.NET SignalR (`GlobalHost.ConnectionManager.GetHubContext<THub>()`).
   In ASP.NET Core, inject `IHubContext<THub>` into the job class instead
   (engineering translation).

```csharp
public sealed class HighlightJob(AppDbContext db, IHubContext<SnippetHub> hub)
{
    public async Task HighlightSnippetAsync(int snippetId, CancellationToken token)
    {
        var snippet = await db.CodeSnippets.FindAsync([snippetId], token);
        if (snippet is null) return;

        snippet.HighlightedCode = await HighlightAsync(snippet.SourceCode, token);
        snippet.HighlightedAt = DateTime.UtcNow;
        await db.SaveChangesAsync(token);

        await hub.Clients.Group($"snippet:{snippetId}")
            .SendAsync("highlight", snippetId, snippet.HighlightedCode, token);
    }
}
```

When a client subscribes after the job has already finished, send the
current result right away. Otherwise it waits forever (documented hub
pattern).
