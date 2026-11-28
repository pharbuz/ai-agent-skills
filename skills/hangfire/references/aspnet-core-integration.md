# ASP.NET Core and Generic Host Integration

Sources: `getting-started/aspnet-core-applications.html`,
`configuration/configuring-logging.html`,
`background-processing/configuring-queues.html`,
`background-methods/using-cancellation-tokens.html`, plus the Hangfire
1.8.25 public API (see [documentation-sources.md](documentation-sources.md)).

## What `Hangfire.AspNetCore` / `Hangfire.NetCore` give you

- `services.AddHangfire(config => ...)` registers Hangfire services, the
  `GlobalConfiguration` callback, `IBackgroundJobClient`,
  `IRecurringJobManager`, a DI-based `JobActivator`, and logging through
  `Microsoft.Extensions.Logging`. In ASP.NET Core, "global configuration is
  hidden inside the `AddHangfire` method".
- `services.AddHangfireServer(...)` adds the processing server as an
  `IHostedService`. It starts and stops with the host, which gives graceful
  shutdown.
- `app.UseHangfireDashboard(...)` / `endpoints.MapHangfireDashboard(...)`
  serve the Dashboard UI (Dashboard requires `Hangfire.AspNetCore`).

## Recommended setup (minimal hosting)

The docs show the older `Startup` class. The code below is the same
configuration translated to `WebApplication` minimal hosting (engineering
translation, compiled against 1.8.25):

```csharp
using Hangfire;
using Hangfire.SqlServer;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddHangfire(configuration => configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(builder.Configuration.GetConnectionString("HangfireConnection")));

// Processing server as IHostedService. Omit in apps that only enqueue jobs.
builder.Services.AddHangfireServer();

var app = builder.Build();

app.UseRouting();
app.UseAuthentication();
app.UseAuthorization();

// Local requests only unless you configure authorization (dashboard-and-security.md).
app.MapHangfireDashboard();

app.MapPost("/send/{userId:int}", (int userId, IBackgroundJobClient jobs) =>
{
    var jobId = jobs.Enqueue<IEmailSender>(x => x.SendWelcome(userId));
    return Results.Accepted(value: jobId);
});

app.Run();
```

> **New installations only.** The docs note that
> `SetDataCompatibilityLevel(Version_180)`, `UseSimpleAssemblyNameTypeSerializer()`,
> and `UseRecommendedSerializerSettings()` may be incompatible with existing
> data and older servers. When upgrading, follow
> [migration-and-compatibility.md](migration-and-compatibility.md) instead.

### `appsettings.json`

```json
{
  "ConnectionStrings": {
    "HangfireConnection": "Server=.\\sqlexpress;Database=HangfireTest;Integrated Security=SSPI;"
  },
  "Logging": {
    "LogLevel": {
      "Default": "Warning",
      "Hangfire": "Information"
    }
  }
}
```

`Information` for the `Hangfire` category shows server start/stop and
storage initialization. Those messages are the most important ones when
"nothing is processed". With `Microsoft.Data.SqlClient` ≥ 4, encryption is on
by default. If you get certificate errors on a dev box, add
`TrustServerCertificate=True` (dev only), or set up proper TLS.

The database must exist. Hangfire creates its own tables automatically, but
the login needs permission to create them (see
[storage-sql-server.md](storage-sql-server.md)).

```sql
CREATE DATABASE [HangfireTest]
GO
```

### Expected startup log (from the docs)

```text
info: Hangfire.SqlServer.SqlServerStorage[0]
    Start installing Hangfire SQL objects...
    Hangfire SQL objects installed.
    Using job storage: 'SQL Server: .\@AspNetCoreTest'
info: Hangfire.BackgroundJobServer[0]
    Starting Hangfire Server...
    Using the following options for Hangfire Server:
        Worker count: 20
        Listening queues: 'default'
        Shutdown timeout: 00:00:15
        Schedule polling interval: 00:00:15
```

The docs' sample log above shows `Queue poll interval: 00:00:15`. With 1.8
defaults on the latest schema, you should expect the options auto-detected by
`SqlServerStorage` instead. On Ctrl+C you should see
`Hangfire Server stopped.` If you kill the process instead, some jobs are
delayed until they are re-fetched.

Then browse to `http://localhost:<port>/hangfire`:

![Dashboard job details after the first job succeeded](../assets/images/first-job.png)

## Legacy `Startup` form (as documented)

```csharp
public void ConfigureServices(IServiceCollection services)
{
    services.AddHangfire(configuration => configuration
        .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
        .UseSimpleAssemblyNameTypeSerializer()
        .UseRecommendedSerializerSettings()
        .UseSqlServerStorage(Configuration.GetConnectionString("HangfireConnection")));

    services.AddHangfireServer();
    services.AddMvc();
}

public void Configure(IApplicationBuilder app, IBackgroundJobClient backgroundJobs, IWebHostEnvironment env)
{
    app.UseRouting();
    app.UseAuthorization();
    app.UseEndpoints(endpoints =>
    {
        endpoints.MapControllers();
        endpoints.MapHangfireDashboard();      // endpoint routing: Hangfire.AspNetCore ≥ 1.7.8
    });

    backgroundJobs.Enqueue(() => Console.WriteLine("Hello world from Hangfire!"));
}
```

`app.UseHangfireDashboard()` (middleware form) also works. Call it after
`UseStaticFiles` and after your authentication middleware.

## Server options in ASP.NET Core

```csharp
builder.Services.AddHangfireServer(options =>
{
    options.ServerName = $"{Environment.MachineName}:web";
    options.WorkerCount = 20;   // 1.8.25 default: Math.Min(ProcessorCount * 5, 20)
    options.Queues = new[] { "critical", "default" };
    options.CancellationCheckInterval = TimeSpan.FromSeconds(5); // documented default
});
```

The `AddHangfireServer` overloads are API-verified:
`()`, `(Action<BackgroundJobServerOptions>)`,
`(Action<IServiceProvider, BackgroundJobServerOptions>)`, `(JobStorage)`, and
overloads with `additionalProcesses`. You may register **several servers**,
for example a dedicated server for a slow queue with a small `WorkerCount`.
See [background-processing.md](background-processing.md).

> ⚠️ `IApplicationBuilder.UseHangfireServer()` is `[Obsolete]` in
> Hangfire.AspNetCore 1.8. Many doc pages still show `app.UseHangfireServer`.
> Translate those calls to `services.AddHangfireServer`.

## Using DI services inside configuration

API-verified overload (also shown in `dealing-with-exceptions`):

```csharp
builder.Services.AddSingleton<AutomaticRetryAttribute>(_ => new AutomaticRetryAttribute { Attempts = 3 });

builder.Services.AddHangfire((provider, configuration) => configuration
    .UseSqlServerStorage(builder.Configuration.GetConnectionString("HangfireConnection"))
    .UseFilter(provider.GetRequiredService<AutomaticRetryAttribute>()));
```

Documented caveat: `AddHangfire` writes to the **global** configuration (the
global filter collection). Anything you resolve here lives for the lifetime
of the app. Register such dependencies as **Singleton or Transient**, never
Scoped.

## Client-only apps

An app that only creates jobs needs `AddHangfire` with the **same storage**,
and no `AddHangfireServer`. The Dashboard is optional. Another process
(console, Worker Service, other web app) runs the server with the same code
base for job types. See
[background-processing.md](background-processing.md#placing-processing-into-another-process).

## Worker Service (Generic Host) server

API-verified with `Hangfire.NetCore`:

```csharp
using Hangfire;

var builder = Host.CreateApplicationBuilder(args);

builder.Services.AddHangfire(c => c
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(builder.Configuration.GetConnectionString("HangfireConnection")));

builder.Services.AddHangfireServer(o => o.Queues = new[] { "reports", "default" });
builder.Services.AddScoped<IReportGenerator, ReportGenerator>();

builder.Build().Run();
```

See [`../examples/WorkerServiceProgram.cs`](../examples/WorkerServiceProgram.cs)
and [`../examples/AspNetCoreProgram.cs`](../examples/AspNetCoreProgram.cs).

## Dependency injection in jobs

With `AddHangfire`, instance-method jobs (`Enqueue<T>(x => x.Method())`) are
activated from the ASP.NET Core container. `AspNetCoreJobActivator` opens a
`JobActivatorScope` (backed by a DI scope) for each job execution, so scoped
services such as `DbContext` resolve per job. This is behavior of the
API-verified types, and the docs do not describe it. There is no
`HttpContext` during job execution. See
[dependency-injection.md](dependency-injection.md).
