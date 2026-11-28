// Dashboard authorization for ASP.NET Core: deny by default, role-based,
// read-only for viewers.
//
// Validation: compiled against Hangfire.Core/Hangfire.AspNetCore 1.8.25 on
// net10.0 (see ../references/documentation-sources.md#validation-status).
//
// Sources: docs "Using Dashboard UI" (IDashboardAuthorizationFilter,
// GetHttpContext, IsReadOnlyFunc, "all filters must pass"); option names are
// API-verified (DashboardOptions 1.8.25).

using Hangfire;
using Hangfire.Dashboard;

namespace HangfireExamples;

public static class HangfireRoles
{
    public const string Admin = "HangfireAdmin";
    public const string Viewer = "HangfireViewer";
}

/// <summary>
/// Grants access only to authenticated users in the admin or viewer role.
/// Replaces the default local-requests-only filter when passed in
/// <see cref="DashboardOptions.Authorization"/>.
/// </summary>
public sealed class RoleBasedDashboardAuthorizationFilter : IDashboardAuthorizationFilter
{
    public bool Authorize(DashboardContext context)
    {
        var user = context.GetHttpContext().User;

        return user.Identity?.IsAuthenticated == true
               && (user.IsInRole(HangfireRoles.Admin) || user.IsInRole(HangfireRoles.Viewer));
    }
}

public static class HangfireDashboardOptionsFactory
{
    public static DashboardOptions Create() => new()
    {
        Authorization = new[] { new RoleBasedDashboardAuthorizationFilter() },

        // Viewers can look but not retry/delete/trigger.
        IsReadOnlyFunc = context => !context.GetHttpContext().User.IsInRole(HangfireRoles.Admin),

        DashboardTitle = "Background jobs",
        DisplayStorageConnectionString = false, // never leak connection strings
        // IgnoreAntiforgeryToken stays false (default): keep CSRF protection on.
    };
}

// Usage (middleware form; place AFTER UseAuthentication/UseAuthorization):
//   app.UseHangfireDashboard("/hangfire", HangfireDashboardOptionsFactory.Create());
//
// Or with an ASP.NET Core policy (endpoint routing):
//   app.MapHangfireDashboardWithAuthorizationPolicy("HangfireDashboard", "/hangfire",
//       new DashboardOptions { IsReadOnlyFunc = ... });
