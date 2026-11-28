# Architecture, Requirements, and Installation

Sources: `index.html`, `installation.html`, `getting-started/index.html`
(see [documentation-sources.md](documentation-sources.md)).

## Mental model

Hangfire runs method calls outside the request pipeline, reliably. It has
three parts:

![Hangfire workflow: client creates a job in storage and returns; server fetches and performs it](../assets/images/hangfire-workflow.png)

| Component | Responsibility | Main types |
|---|---|---|
| **Client** | Serializes a method call (type, method, parameter types, argument values) into a *background job* and saves it to storage. The call returns as soon as the job is persisted. | `BackgroundJob` (static facade), `IBackgroundJobClient` / `BackgroundJobClient`, `RecurringJob`, `IRecurringJobManager` / `RecurringJobManager` |
| **Storage** | Holds all job data (types, methods, arguments, states, queues). Nothing is kept only in process memory, so jobs survive restarts. | `JobStorage` and its implementations (`SqlServerStorage`, Redis (Pro), InMemory, community storages) |
| **Server** | A set of dedicated background threads (not thread-pool threads) that fetch jobs from storage and execute them. It also enqueues delayed and recurring jobs and expires old data. | `BackgroundJobServer`, `AddHangfireServer` (ASP.NET Core / Generic Host) |

Key consequences:

- Jobs are *expression trees*, not delegates. Only the method's identity and
  its argument **values** are stored. Locals, captured fields, `HttpContext`,
  ambient scopes, and the current user are **not** preserved.
- Client and server can live in different processes or machines. They must
  share **the same storage** and **the same code base**. If the server cannot
  resolve the job's type or method, the job fails.
- Fetching is reliable on every official storage. A job is removed from its
  queue only after processing completes. If the process dies, the job is
  retried after a restart (see
  [background-processing.md](background-processing.md)).

## Requirements (as documented)

- .NET Framework 4.5.1 or later, .NET Core 1.0 or later, or any platform
  compatible with .NET Standard 1.3. The 1.8 packages target `net451`,
  `net46`, `netstandard1.3`, and `netstandard2.0`. Hangfire 1.8 dropped the
  `net45` target.
- Persistent storage: SQL Server 2008 R2+ (any edition including LocalDB and
  Express) or Azure SQL, Redis ≥ 2.6.12 (via Hangfire.Pro.Redis), or another
  storage implementation.
- `Newtonsoft.Json` is used for serialization (the index page lists ≥ 5.0.1).
- Supported hosts: ASP.NET, ASP.NET Core, console apps, Windows Services,
  WCF, and frameworks such as Nancy or ServiceStack.

## NuGet packages

| Package | Purpose | Notes |
|---|---|---|
| `Hangfire.Core` | Core types: client, server, states, filters, Dashboard core | Always required. Enough for console apps and Windows Services. |
| `Hangfire.NetCore` | Generic Host integration (`AddHangfire`, `AddHangfireServer`, DI job activator, `Microsoft.Extensions.Logging` bridge) | Use for Worker Services and non-web .NET apps. |
| `Hangfire.AspNetCore` | Everything in `Hangfire.NetCore` plus Dashboard middleware (`UseHangfireDashboard`, `MapHangfireDashboard`) | In 1.8 it is built on `Hangfire.NetCore`. |
| `Hangfire.SqlServer` | SQL Server storage | In 1.8 you must reference `Microsoft.Data.SqlClient` **or** `System.Data.SqlClient` explicitly. |
| `Hangfire.AspNet` | ASP.NET (System.Web) bootstrapper: `UseHangfireAspNet` / `HangfireAspNet.Use` | .NET Framework only. |
| `Hangfire` | Meta-package: `Hangfire.Core` + `Hangfire.SqlServer` + `Microsoft.Owin.Host.SystemWeb` | **Only** for ASP.NET (System.Web) apps on SQL Server. Do not use it in console apps, services, or ASP.NET Core. |
| `Hangfire.InMemory` | In-process storage | API-verified (not in docs): `UseInMemoryStorage()`. Jobs are lost when the process restarts, so use it for tests and demos. |
| `Hangfire.SqlServer.Msmq` | MSMQ queues for SQL Server storage | Deprecated by the docs. Do not use it in new work. |
| `Hangfire.Pro`, `Hangfire.Pro.Redis`, `Hangfire.Pro.PerformanceCounters` | Batches, Redis storage, performance counters | Commercial, private feed. See [commercial-features.md](commercial-features.md). |
| `Hangfire.Throttling` | Concurrency and rate limiting | Commercial (Hangfire.Ace), separate private feed. |

### Install commands

```bash
# ASP.NET Core + SQL Server (documented set)
dotnet add package Hangfire.Core
dotnet add package Hangfire.AspNetCore
dotnet add package Hangfire.SqlServer
dotnet add package Microsoft.Data.SqlClient

# Worker Service / Generic Host without the Dashboard
dotnet add package Hangfire.Core
dotnet add package Hangfire.NetCore
dotnet add package Hangfire.SqlServer
dotnet add package Microsoft.Data.SqlClient
```

```xml
<ItemGroup>
  <PackageReference Include="Hangfire.Core" Version="1.8.*" />
  <PackageReference Include="Hangfire.SqlServer" Version="1.8.*" />
  <PackageReference Include="Hangfire.AspNetCore" Version="1.8.*" />
  <PackageReference Include="Microsoft.Data.SqlClient" Version="*" />
</ItemGroup>
```

> ⚠️ **Security (found during validation, not in the docs):** Hangfire.Core
> 1.8.25 resolves `Newtonsoft.Json` **11.0.1** transitively. NuGet audit flags
> that version with a high-severity advisory (GHSA-5crp-9r3c-p9vr). Add an
> explicit reference so that 13.0.1 or later is used:
> `<PackageReference Include="Newtonsoft.Json" Version="13.0.4" />` (or
> `dotnet add package Newtonsoft.Json`).

Engineering recommendation: the docs use floating versions (`1.8.*`, `*`).
For production, pin exact versions or use central package management. All
Hangfire 1.8 packages should be on the same patch level.

```powershell
# .NET Framework / Package Manager Console (as documented)
PM> Install-Package Hangfire            # ASP.NET + SQL Server only
PM> Install-Package Hangfire.Core       # everything else
PM> Install-Package Hangfire.SqlServer
```

![NuGet Package Manager search for Hangfire](../assets/images/package-manager.png)

> ⚠️ ASP.NET on IIS with custom (non-meta-package) installation: install
> `Microsoft.Owin.Host.SystemWeb`. Without it, graceful shutdown and the
> Dashboard misbehave.

## Minimal end-to-end sample (console, from the docs)

```csharp
using System;
using Hangfire;
using Hangfire.SqlServer;

GlobalConfiguration.Configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseColouredConsoleLogProvider()          // dev only, see logging-and-monitoring.md
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage("Database=Hangfire.Sample; Integrated Security=True;");

BackgroundJob.Enqueue(() => Console.WriteLine("Hello, world!"));

using (var server = new BackgroundJobServer())
{
    Console.ReadLine();
}
```

The docs point out that you can comment out the server part and run the
program several times. The jobs accumulate in storage, and they are all
processed once a server starts. This shows that client and server are
decoupled.

## Where to go next

- ASP.NET Core / Generic Host: [aspnet-core-integration.md](aspnet-core-integration.md)
- ASP.NET (System.Web), OWIN, console, Windows Service: [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md)
- Choosing storage: [storage-sql-server.md](storage-sql-server.md), [storage-redis-and-alternatives.md](storage-redis-and-alternatives.md)
