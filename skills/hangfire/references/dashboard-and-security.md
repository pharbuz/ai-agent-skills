# Dashboard UI and Security

Sources: `configuration/using-dashboard.html`,
`getting-started/aspnet-core-applications.html`,
`getting-started/aspnet-applications.html`,
`deployment-to-production/making-aspnet-app-always-running.html`, plus the
1.8.25 API (see [documentation-sources.md](documentation-sources.md)).

The Dashboard shows queues, jobs (with **method names and serialized
arguments**), servers, and recurring jobs. Unless it is read-only, it also
lets users **retry, delete, and trigger** jobs. Treat it as an admin
surface.

![Dashboard: job details with state history](../assets/images/first-job.png)

## Security defaults and rules

- **By default only local requests are allowed** (`LocalRequestsOnlyAuthorizationFilter`).
  Remote users are rejected (HTTP 401/403) until you configure
  authorization. This is the #1 cause of "Dashboard works locally but is
  denied in production".
- When you pass `Authorization` filters, they **replace** the default. Access
  is granted only if **all** filters return `true`.
- Place the Dashboard **after** authentication middleware. Otherwise the
  user identity isn't populated.
- Don't expose job arguments that contain secrets or PII. Arguments are
  visible in the Dashboard and stored in plain JSON. Pass identifiers
  instead.
- Engineering recommendations:
  - Require an authenticated user with a specific role or policy. Never use
    "any authenticated user" for multi-tenant or public apps (the docs mark
    this as "potentially dangerous").
  - Use `IsReadOnlyFunc` for support/ops roles that only need to look.
  - Don't enable `DisplayStorageConnectionString`, and don't set
    `IgnoreAntiforgeryToken = true` unless you understand the CSRF
    implications.
  - Serve the Dashboard only over HTTPS. Put it behind the same
    SSO/reverse-proxy protections as other admin tools.

## ASP.NET Core

### Authorization policy (endpoint routing)

API-verified, recommended for ASP.NET Core 3.0+.
`MapHangfireDashboardWithAuthorizationPolicy` maps the Dashboard so that the
named ASP.NET Core authorization policy, not the local-only filter, decides
access. That is its purpose as the name and signature describe it. The docs
don't cover it, so verify with a remote request after you deploy:

```csharp
builder.Services.AddAuthorization(options =>
{
    options.AddPolicy("HangfireAdmin", policy => policy
        .RequireAuthenticatedUser()
        .RequireRole("Admin"));
});

app.UseAuthentication();
app.UseAuthorization();

app.MapHangfireDashboardWithAuthorizationPolicy("HangfireAdmin", "/hangfire", new DashboardOptions
{
    DashboardTitle = "Jobs",
    IsReadOnlyFunc = ctx => !ctx.GetHttpContext().User.IsInRole("Admin")
});
```

The docs' caution: with `MapHangfireDashboard().RequireAuthorization(...)`,
**the default local-only filter still applies**, so remote users are still
rejected. Either use `MapHangfireDashboardWithAuthorizationPolicy`, or pass
your own `Authorization` filters.

### Custom `IDashboardAuthorizationFilter` (documented)

```csharp
public class MyAuthorizationFilter : IDashboardAuthorizationFilter
{
    public bool Authorize(DashboardContext context)
    {
        var httpContext = context.GetHttpContext();   // Hangfire.AspNetCore extension

        // Allow all authenticated users (potentially dangerous; prefer a role check).
        return httpContext.User.Identity?.IsAuthenticated ?? false;
    }
}

app.UseHangfireDashboard("/hangfire", new DashboardOptions
{
    Authorization = new[] { new MyAuthorizationFilter() }
});
```

A role-based version that is safe by default is in
[`../examples/DashboardAuthorization.cs`](../examples/DashboardAuthorization.cs).
For async checks, implement `IDashboardAsyncAuthorizationFilter`
(`Task<bool> AuthorizeAsync(DashboardContext)`), and set
`DashboardOptions.AsyncAuthorization` (API-verified).

> Cookie authentication and the Dashboard: the Dashboard sends XHR/POST
> requests (for retry and delete). With antiforgery enabled (the default),
> those need a valid token. Keep `IgnoreAntiforgeryToken = false`.

### `MapHangfireDashboardWithNoAuthorizationFilters`

API-verified. It disables **all** Dashboard filters. Use it only when another
layer, such as `RequireAuthorization` on the endpoint or a reverse proxy,
enforces access. Never expose it unprotected.

## OWIN / ASP.NET (System.Web)

Requires `Microsoft.Owin.Host.SystemWeb` under IIS.

```csharp
[assembly: OwinStartup(typeof(MyWebApplication.Startup))]
public class Startup
{
    public void Configuration(IAppBuilder app)
    {
        app.UseCookieAuthentication(/* ... */);   // authentication first
        app.UseHangfireDashboard("/hangfire", new DashboardOptions
        {
            Authorization = new[] { new MyOwinAuthorizationFilter() }
        });                                        // Hangfire last
    }
}

public class MyOwinAuthorizationFilter : IDashboardAuthorizationFilter
{
    public bool Authorize(DashboardContext context)
    {
        var owinContext = new OwinContext(context.GetOwinEnvironment()); // Microsoft.Owin
        return owinContext.Authentication.User.Identity.IsAuthenticated;
    }
}
```

The docs' always-running sample uses `AuthorizationFilters = new[] { new LocalRequestsOnlyAuthorizationFilter() }`.
That property does not exist in 1.8. Use `Authorization`.

Ready-made filters (user, role, claims, and basic auth) are available in the
community package **Hangfire.Dashboard.Authorization**
(<https://github.com/HangfireIO/Hangfire.Dashboard.Authorization>). If you
use basic auth, only use it over HTTPS.

## `DashboardOptions` (1.8.25)

| Option | Purpose |
|---|---|
| `Authorization` / `AsyncAuthorization` | Access filters (all must pass) |
| `IsReadOnlyFunc` | `Func<DashboardContext,bool>`. When it returns true, the user can't change anything (off by default) |
| `AppPath` | "Back to site" link (default: app root). For a sub-folder app on .NET Framework: `VirtualPathUtility.ToAbsolute("~")` |
| `PrefixPath` | Prefix for generated URLs (useful behind reverse proxies with path rewriting) |
| `DashboardTitle`, `FaviconPath`, `DarkModeEnabled` | Branding/UI (1.8 added dark mode) |
| `StatsPollingInterval`, `DefaultRecordsPerPage` | UI refresh and paging |
| `DisplayNameFunc` | Custom job display names |
| `DisplayStorageConnectionString` | Show the connection string in the UI. Keep it off |
| `IgnoreAntiforgeryToken` | Disable antiforgery checks. Keep it off |
| `TimeZoneResolver`, `ServerPossiblyAbortedThreshold` | Misc |

## URL mapping, multiple dashboards

```csharp
app.UseHangfireDashboard("");          // map to root
app.UseHangfireDashboard("/jobs");     // custom path (default "/hangfire")

var storage1 = new SqlServerStorage("Connection1");
var storage2 = new SqlServerStorage("Connection2");
app.UseHangfireDashboard("/hangfire1", new DashboardOptions(), storage1);
app.UseHangfireDashboard("/hangfire2", new DashboardOptions(), storage2);
```

## Dashboard features you'll use when operating

- **Jobs**: Enqueued / Scheduled / Processing / Succeeded / Failed / Deleted /
  Awaiting lists, with per-job state history (server, worker, latency,
  duration).
- **Retries**: jobs waiting for an automatic retry.
- **Recurring Jobs**: ids, CRON, next/last execution, *Trigger now*, delete.
- **Servers**: active servers, their queues and worker counts, and
  heartbeats. If no servers are listed, nothing is processing.
- Failed jobs page: *Requeue jobs* / *Delete selected* with exception
  details.
