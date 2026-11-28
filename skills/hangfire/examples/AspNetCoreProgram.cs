// ASP.NET Core (minimal hosting) + SQL Server storage + secured Dashboard +
// enqueue endpoint + Hangfire health endpoint + recurring job registration.
//
// Validation: compiled against Hangfire.Core/AspNetCore/SqlServer 1.8.25 and
// Microsoft.Data.SqlClient on net10.0 together with IdempotentJob.cs,
// RecurringJobsRegistration.cs and DashboardAuthorization.cs. The DI wiring
// (IBackgroundJobClient, IRecurringJobManager, JobStorage) was smoke-tested
// with Hangfire.InMemory; it was NOT run against a live SQL Server.
//
// Packages: Hangfire.Core, Hangfire.AspNetCore, Hangfire.SqlServer, Microsoft.Data.SqlClient,
// and an explicit Newtonsoft.Json >= 13.0.1 (Hangfire.Core 1.8.25 otherwise resolves
// Newtonsoft.Json 11.0.1, flagged by NuGet audit as GHSA-5crp-9r3c-p9vr).

using Hangfire;
using Hangfire.Dashboard;            // GetHttpContext() extension for DashboardContext
using HangfireExamples;
using Microsoft.AspNetCore.Authentication.Cookies;

var builder = WebApplication.CreateBuilder(args);

var hangfireConnection = builder.Configuration.GetConnectionString("HangfireConnection")
    ?? throw new InvalidOperationException("Connection string 'HangfireConnection' is missing.");

// 1. Client + storage (new 1.8 installation; for upgrades see migration-and-compatibility.md)
builder.Services.AddHangfire(configuration => configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(hangfireConnection));

// 2. Processing server (IHostedService). Remove in a client-only web tier.
builder.Services.AddHangfireServer(options =>
{
    options.ServerName = $"{Environment.MachineName}:web";
    options.Queues = new[] { "critical", "default", "reports" }; // SQL Server orders queues alphabetically
});

// 3. Job implementations are resolved from DI (scope per job execution).
builder.Services.AddScoped<IOrderJobs, OrderJobs>();
builder.Services.AddSingleton<RecurringJobsRegistrar>();
// builder.Services.AddScoped<IOrderStore, ...>(); builder.Services.AddScoped<IEmailGateway, ...>();

// 4. Authentication/authorization for the Dashboard
builder.Services.AddAuthentication(CookieAuthenticationDefaults.AuthenticationScheme).AddCookie();
builder.Services.AddAuthorization(options =>
{
    options.AddPolicy("HangfireDashboard", policy => policy
        .RequireAuthenticatedUser()
        .RequireRole(HangfireRoles.Admin, HangfireRoles.Viewer));
});

var app = builder.Build();

app.UseHttpsRedirection();
app.UseAuthentication();
app.UseAuthorization();

// Dashboard after auth middleware; policy replaces the local-only default.
app.MapHangfireDashboardWithAuthorizationPolicy("HangfireDashboard", "/hangfire", new DashboardOptions
{
    DashboardTitle = "Background jobs",
    IsReadOnlyFunc = context => !context.GetHttpContext().User.IsInRole(HangfireRoles.Admin),
});

// Enqueue via the injected, mockable client; pass ids, not entities.
app.MapPost("/orders/{orderId:int}/confirmation", (int orderId, IBackgroundJobClient jobs) =>
{
    var jobId = OrderJobsEnqueueing.EnqueueConfirmation(jobs, orderId);
    return Results.Accepted(value: new { jobId });
});

// Minimal Hangfire health signal: at least one live server and Failed count.
app.MapGet("/health/hangfire", (JobStorage storage) =>
{
    var stats = storage.GetMonitoringApi().GetStatistics();
    return stats.Servers > 0
        ? Results.Ok(new { stats.Servers, stats.Enqueued, stats.Processing, stats.Failed })
        : Results.Problem("No active Hangfire servers.", statusCode: StatusCodes.Status503ServiceUnavailable);
}).RequireAuthorization("HangfireDashboard");

// Idempotent recurring job registration on every startup.
app.Services.GetRequiredService<RecurringJobsRegistrar>().Register();

app.Run();
