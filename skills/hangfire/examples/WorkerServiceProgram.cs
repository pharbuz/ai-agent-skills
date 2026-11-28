// Dedicated processing process (Generic Host / Worker Service). The web tier
// keeps AddHangfire (client + Dashboard) without AddHangfireServer.
//
// Validation: compiled against Hangfire.Core/NetCore/SqlServer 1.8.25 on
// net10.0 (Microsoft.NET.Sdk.Worker) together with IdempotentJob.cs and
// RecurringJobsRegistration.cs. Not run against a live SQL Server.
//
// Packages: Hangfire.Core, Hangfire.NetCore, Hangfire.SqlServer, Microsoft.Data.SqlClient
// Windows Service hosting: add Microsoft.Extensions.Hosting.WindowsServices
// and call builder.Services.AddWindowsService().

using Hangfire;
using HangfireExamples;

var builder = Host.CreateApplicationBuilder(args);

var hangfireConnection = builder.Configuration.GetConnectionString("HangfireConnection")
    ?? throw new InvalidOperationException("Connection string 'HangfireConnection' is missing.");

// Must target the SAME storage (and same job code base) as the clients.
builder.Services.AddHangfire(configuration => configuration
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseSqlServerStorage(hangfireConnection));

// General-purpose server.
builder.Services.AddHangfireServer(options =>
{
    options.ServerName = $"{Environment.MachineName}:general";
    options.Queues = new[] { "critical", "default" };
});

// Isolated server for heavy reports: caps concurrency without commercial throttling.
builder.Services.AddHangfireServer(options =>
{
    options.ServerName = $"{Environment.MachineName}:reports";
    options.Queues = new[] { "reports" };
    options.WorkerCount = 2;
});

// Give running jobs time to observe their CancellationToken on shutdown.
builder.Services.Configure<HostOptions>(o => o.ShutdownTimeout = TimeSpan.FromSeconds(30));

builder.Services.AddScoped<IOrderJobs, OrderJobs>();
// builder.Services.AddScoped<IOrderStore, ...>(); builder.Services.AddScoped<IEmailGateway, ...>();

builder.Build().Run();
