# Deployment and Production Readiness

Sources: `deployment-to-production/index.html`,
`deployment-to-production/making-aspnet-app-always-running.html`,
`background-methods/calling-methods-with-delay.html`,
`background-methods/performing-recurrent-tasks.html`,
`background-processing/placing-processing-into-another-process.html`, plus
engineering recommendations, which are labeled (see
[documentation-sources.md](documentation-sources.md)).

## The core problem: web-hosted servers sleep

A Hangfire server inside a web app starts only when the app starts. In IIS,
that means the **first request**. Idle timeouts and app-pool recycles then
shut it down. While it is down:

- **delayed** jobs are not moved to queues,
- **recurring** jobs are not enqueued,
- **enqueued** jobs are not processed.

This hurts small or low-traffic sites the most. For critical jobs, make the
server **always running**, or move it to a separate always-on process.

## IIS on-premises (ASP.NET / .NET Framework)

Requires IIS ≥ 7.5 / Windows Server ≥ 2008 R2.

1. Make sure the WAS and W3SVC services start automatically (the default).
2. Configure automatic startup for the application pool (the default).
3. Set the pool's start mode to **AlwaysRunning**, and enable a **service
   auto-start provider** that boots Hangfire.

Preload client plus a once-only bootstrapper (documented, abridged; see the
source for the full class):

```csharp
public class ApplicationPreload : System.Web.Hosting.IProcessHostPreloadClient
{
    public void Preload(string[] parameters) => HangfireBootstrapper.Instance.Start();
}

public class HangfireBootstrapper : IRegisteredObject
{
    public static readonly HangfireBootstrapper Instance = new HangfireBootstrapper();
    private readonly object _lockObject = new object();
    private bool _started;
    private BackgroundJobServer _backgroundJobServer;

    public void Start()
    {
        lock (_lockObject)
        {
            if (_started) return;
            _started = true;
            HostingEnvironment.RegisterObject(this);
            GlobalConfiguration.Configuration.UseSqlServerStorage("connection string");
            _backgroundJobServer = new BackgroundJobServer();
        }
    }

    public void Stop()
    {
        lock (_lockObject)
        {
            _backgroundJobServer?.Dispose();
            HostingEnvironment.UnregisterObject(this);
        }
    }

    void IRegisteredObject.Stop(bool immediate) => Stop();
}

// Global.asax.cs: also start in environments without auto-start (dev machines)
protected void Application_Start(object sender, EventArgs e) => HangfireBootstrapper.Instance.Start();
protected void Application_End(object sender, EventArgs e) => HangfireBootstrapper.Instance.Stop();
```

`applicationHost.config` (`%WINDIR%\System32\inetsrv\config\`). Save only
after **all** edits, because the pool restarts on save:

```xml
<applicationPools>
    <add name="MyAppWorkerProcess" managedRuntimeVersion="v4.0" startMode="AlwaysRunning" />
</applicationPools>

<sites>
    <site name="MySite" id="1">
        <application path="/" serviceAutoStartEnabled="true"
                              serviceAutoStartProvider="ApplicationPreload" />
    </site>
</sites>

<!-- After </sites> and after <webLimits> -->
<serviceAutoStartProviders>
    <add name="ApplicationPreload" type="WebApplication1.ApplicationPreload, WebApplication1" />
</serviceAutoStartProviders>
```

With `AlwaysRunning`, the idle timeout no longer applies. To verify: recycle
the pool, wait about 5 minutes, then check that the Dashboard's *Servers*
page shows a server that started about 5 minutes ago. If the app doesn't
load, check *Event Viewer → Windows Logs → Application*.

If you map the Dashboard in this setup, use
`Authorization = new[] { new LocalRequestsOnlyAuthorizationFilter() }`. The
docs show the removed `AuthorizationFilters` property.

## ASP.NET Core on IIS (documented steps)

1. Application pool: **.NET CLR Version v4.0.30319** (not "No Managed Code",
   because preload doesn't work with that) and **Integrated** pipeline.
   (The accompanying screenshot shows "No Managed Code". Follow the text.)
2. Pool *Advanced Settings*: **Start Mode = AlwaysRunning**,
   **Idle Time-out = 0**.
3. Application *Advanced Settings*: **Preload Enabled = True**.
4. *Configuration Editor → system.webServer/applicationInitialization*:
   `doAppInitAfterRestart = True`, and add an entry with `hostName` = your
   host and `initializationPage` = your Dashboard path (e.g. `/hangfire`).

![IIS app pool advanced settings: Start Mode AlwaysRunning, Idle Time-out 0](../assets/images/iis-pool-setting.png)
![IIS application Advanced Settings menu](../assets/images/iis-advanced-settings.png)
![IIS Preload Enabled = True](../assets/images/iis-preload-enabled.png)

## Azure App Service

Turn on **Always On** (*Configuration → General settings*). It doesn't work
on Free plans.

![Azure Always On switch](../assets/images/always-on.png)

## When "always on" isn't possible

Documented options: run the server in a **separate process** (console,
Windows Service, or Worker Service, on the same or another host), or ping
the site regularly with an external monitor (e.g. Pingdom). Engineering
recommendation: for containers, Kubernetes, and other cloud platforms, run a
dedicated Worker Service deployment for processing (`AddHangfireServer`),
and keep the web tier client-only, or client plus Dashboard.

## Production readiness checklist (engineering)

**Storage and configuration**

- [ ] Persistent storage (not InMemory). Backups configured. Connection pool
      sized for all workers.
- [ ] Explicit, consistent package versions across all clients and servers.
- [ ] `SetDataCompatibilityLevel` matches the **oldest** running version in
      the cluster (see [migration-and-compatibility.md](migration-and-compatibility.md)).
- [ ] SQL Server: schema migration strategy decided (`PrepareSchemaIfNecessary`,
      `EnableHeavyMigrations`, or DBA-managed `Install.sql`). Least-privilege
      DB user.
- [ ] Redis: `maxmemory-policy noeviction`, persistence (RDB/AOF) on, and a
      unique `Prefix` per environment.

**Processing**

- [ ] Servers run where they stay alive (always-on web app or a separate
      worker process).
- [ ] Every queue that is used has at least one server listening.
- [ ] `WorkerCount` matches the workload (I/O vs CPU) and DB capacity.
- [ ] Graceful shutdown: servers are disposed or hosted. `StopTimeout` and
      the host shutdown timeout let jobs observe cancellation.
- [ ] Rolling deploys: new job types and methods are deployed to servers
      **before** clients enqueue them. Old method signatures stay until old
      jobs drain.

**Jobs**

- [ ] Arguments are small ids. No secrets or PII in arguments.
- [ ] Jobs are idempotent (at-least-once). Long jobs accept
      `CancellationToken`.
- [ ] Retry policy reviewed per job type (`Attempts`, `ExceptOn`,
      `OnAttemptsExceeded`).
- [ ] Recurring jobs have explicit, stable ids and explicit time zones, and
      are registered at startup.

**Security and operations**

- [ ] The Dashboard requires authorization (a role or policy) and HTTPS.
      Read-only for non-admins.
- [ ] `Hangfire` log category at `Information`. Alerts on errors, Failed
      count, queue length, and "no servers".
- [ ] A process for reviewing and requeueing or deleting Failed jobs (they
      don't expire).
