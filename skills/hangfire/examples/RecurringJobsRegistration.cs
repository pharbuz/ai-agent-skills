// Registering recurring jobs at startup with explicit ids, queues, and time zones.
//
// Validation: compiled against Hangfire.Core 1.8.25 on net10.0; the
// registration + TriggerJob/RemoveIfExists calls were also executed against
// Hangfire.InMemory 1.0.0 in a smoke test (see
// ../references/documentation-sources.md#validation-status).
//
// Sources: docs "Performing Recurrent Tasks" and the 1.8 upgrade guide
// ("Working with Deprecations"). MisfireHandling is API-verified only.

using Hangfire;

namespace HangfireExamples;

public interface IReportJobs
{
    Task BuildDailySalesReportAsync(CancellationToken cancellationToken);
}

public interface IMaintenanceJobs
{
    [DisableConcurrentExecution(timeoutInSeconds: 10 * 60)] // best-effort overlap guard
    Task PurgeExpiredUploadsAsync(CancellationToken cancellationToken);
}

/// <summary>Owns every recurring job id in the application (ids are a data contract).</summary>
public sealed class RecurringJobsRegistrar(IRecurringJobManager recurringJobs)
{
    public const string DailySalesReport = "reports:daily-sales";
    public const string PurgeUploads = "maintenance:purge-uploads";

    // Ids that existed in previous releases and must be cleaned up.
    private static readonly string[] RetiredIds = { "IReportJobs.BuildDailySalesReportAsync" };

    public void Register()
    {
        // AddOrUpdate is idempotent: safe to run on every startup and on every instance.
        recurringJobs.AddOrUpdate<IReportJobs>(
            DailySalesReport,
            "reports",                                   // explicit queue (1.8 overload)
            x => x.BuildDailySalesReportAsync(CancellationToken.None),
            "30 2 * * *",                                // 02:30 every day
            new RecurringJobOptions
            {
                // Business-time schedule; default is UTC.
                TimeZone = TimeZoneInfo.FindSystemTimeZoneById("Europe/Warsaw"),
            });

        recurringJobs.AddOrUpdate<IMaintenanceJobs>(
            PurgeUploads,
            x => x.PurgeExpiredUploadsAsync(CancellationToken.None),
            Cron.Hourly());

        foreach (var id in RetiredIds)
        {
            recurringJobs.RemoveIfExists(id);            // no exception when missing
        }
    }
}

public static class RecurringJobsOperations
{
    /// <summary>Run a recurring job now without shifting its schedule (1.8 API).</summary>
    public static string TriggerNow(string recurringJobId) => RecurringJob.TriggerJob(recurringJobId);
}
