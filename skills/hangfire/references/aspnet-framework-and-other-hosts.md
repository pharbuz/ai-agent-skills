# ASP.NET (System.Web), OWIN, Console, and Windows Service Hosts

Sources: `getting-started/aspnet-applications.html`, `configuration/index.html`,
`background-processing/processing-jobs-in-web-app.html`,
`processing-jobs-in-console-app.html`, `processing-jobs-in-windows-service.html`
(see [documentation-sources.md](documentation-sources.md)).

These hosts are .NET Framework-centric. The snippets in this file are **as
documented, not compiled**, because `Hangfire.AspNet` / OWIN /
`System.Web` cannot be built on modern .NET.

## Common rule: configure first, then start servers

`GlobalConfiguration.Configuration` must be set up **before** any other
Hangfire call: before creating jobs, starting servers, or mapping the
Dashboard. Configuration methods chain:

```csharp
GlobalConfiguration.Configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage("<name or connection string>");
```

## ASP.NET with `Hangfire.AspNet` (recommended for System.Web)

Packages: `Hangfire.Core`, `Hangfire.SqlServer`, `Hangfire.AspNet`,
`Microsoft.Data.SqlClient`.

Configure in **either** the OWIN `Startup` class **or** `Global.asax.cs`,
not both. If you do both, the first call wins, but you may end up with
multiple processing servers.

### OWIN `Startup` (gives you Server + Dashboard)

```csharp
// Startup.cs
using Hangfire;
using Hangfire.SqlServer;

public class Startup
{
    private IEnumerable<IDisposable> GetHangfireServers()
    {
        GlobalConfiguration.Configuration
            .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
            .UseSimpleAssemblyNameTypeSerializer()
            .UseRecommendedSerializerSettings()
            .UseSqlServerStorage("Server=.\\SQLEXPRESS; Database=HangfireTest; Integrated Security=True;");

        yield return new BackgroundJobServer();
    }

    public void Configuration(IAppBuilder app)
    {
        app.UseHangfireAspNet(GetHangfireServers);
        app.UseHangfireDashboard();   // local requests only by default
    }
}
```

### `Global.asax.cs` (Server only, no Dashboard)

```csharp
public class MvcApplication : System.Web.HttpApplication
{
    private IEnumerable<IDisposable> GetHangfireServers()
    {
        GlobalConfiguration.Configuration
            .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
            .UseSimpleAssemblyNameTypeSerializer()
            .UseRecommendedSerializerSettings()
            .UseSqlServerStorage("Server=.\\SQLEXPRESS; Database=HangfireTest; Integrated Security=True;");

        yield return new BackgroundJobServer();
    }

    protected void Application_Start()
    {
        AreaRegistration.RegisterAllAreas();
        RouteConfig.RegisterRoutes(RouteTable.Routes);

        HangfireAspNet.Use(GetHangfireServers);
    }
}
```

The Dashboard UI is available **only** through the OWIN `Startup` path.
`Hangfire.AspNet` depends on `Microsoft.Owin.Host.SystemWeb`, which looks
for an OWIN Startup class. If you use only `Global.asax.cs` and see the
following error:

```text
EntryPointNotFoundException: The following errors occurred while attempting to load the app.
    - No assembly found containing an OwinStartupAttribute.
    - No assembly found containing a Startup or [AssemblyName].Startup class.
```

disable OWIN startup detection in `web.config`:

```xml
<appSettings>
  <add key="owin:AutomaticAppStartup" value="false"/>
</appSettings>
```

Running in Debug (F5) and calling `Debug.WriteLine` from a job prints to the
Output window:

![Visual Studio Output window showing job output](../assets/images/debug-output.png)

## ASP.NET without `Hangfire.AspNet` (manual `BackgroundJobServer`)

```csharp
public class Global : HttpApplication
{
    private BackgroundJobServer _backgroundJobServer;

    protected void Application_Start(object sender, EventArgs e)
    {
        GlobalConfiguration.Configuration.UseSqlServerStorage("DbConnection");
        _backgroundJobServer = new BackgroundJobServer();
    }

    protected void Application_End(object sender, EventArgs e)
    {
        _backgroundJobServer.Dispose();   // graceful shutdown
    }
}
```

### OWIN extension methods (`IAppBuilder`)

```csharp
[assembly: OwinStartup(typeof(MyWebApplication.Startup))]
public class Startup
{
    public void Configuration(IAppBuilder app)
    {
        GlobalConfiguration.Configuration.UseSqlServerStorage("<name or connection string>");
        app.UseHangfireDashboard();
        app.UseHangfireServer();
    }
}
```

`app.UseHangfireServer()` (OWIN) creates and starts a `BackgroundJobServer`.
It registers `Dispose` on app shutdown using the cancellation token stored in
the `host.OnAppDisposing` environment key. **Requires**
`Microsoft.Owin.Host.SystemWeb` under IIS. Without it, graceful shutdown
doesn't work. In VS 2013+, add the class via *Add → OWIN Startup Class*:

![Visual Studio Add OWIN Startup Class dialog](../assets/images/add-owin-startup.png)

Supported web frameworks include WebForms, MVC, Web API, OWIN frameworks
(Nancy, Simple.Web), and non-OWIN frameworks (ServiceStack). Hangfire doesn't
depend on `System.Web`.

For IIS app-pool recycling, idle timeouts, and auto-start, see
[deployment-and-production.md](deployment-and-production.md). This matters a
lot for delayed and recurring jobs in web-hosted servers.

## Console application

Install `Hangfire.Core` plus a storage package. Do **not** install the
`Hangfire` meta-package: it pulls in `Microsoft.Owin.Host.SystemWeb`.

```csharp
using System;
using Hangfire;
using Hangfire.SqlServer;

GlobalConfiguration.Configuration.UseSqlServerStorage("connection_string");

using (var server = new BackgroundJobServer())
{
    Console.WriteLine("Hangfire Server started. Press any key to exit...");
    Console.ReadKey();
}
```

Engineering recommendation: on modern .NET, prefer a Worker Service with
`AddHangfireServer` (see
[aspnet-core-integration.md](aspnet-core-integration.md#worker-service-generic-host-server)).
It handles SIGTERM and graceful shutdown for you.

## Windows Service (.NET Framework `ServiceBase`)

```csharp
using System.ServiceProcess;
using Hangfire;
using Hangfire.SqlServer;

public partial class Service1 : ServiceBase
{
    private BackgroundJobServer _server;

    public Service1()
    {
        InitializeComponent();
        GlobalConfiguration.Configuration.UseSqlServerStorage("connection_string");
    }

    protected override void OnStart(string[] args) => _server = new BackgroundJobServer();
    protected override void OnStop() => _server.Dispose();
}
```

Add an installer through the designer's context menu, then install it with
`installutil <yourproject>.exe`. If the service fails to start, check the
Windows Event Viewer.

![Add Installer context menu for a Windows Service](../assets/images/add-installer.png)

Engineering recommendation: on .NET 6+, use a Worker Service with
`UseWindowsService()` (from `Microsoft.Extensions.Hosting.WindowsServices`)
and `AddHangfireServer`.
