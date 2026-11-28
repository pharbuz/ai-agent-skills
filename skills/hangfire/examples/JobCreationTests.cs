// Unit tests for job *creation* (mock IBackgroundJobClient / IRecurringJobManager)
// and an integration test that actually executes a job on Hangfire.InMemory.
//
// Validation: compiled AND executed (all tests passed) with xUnit 2.x, Moq 4.x,
// Hangfire.Core 1.8.25 and Hangfire.InMemory 1.0.0 on net10.0, together with
// RecurringJobsRegistration.cs (see ../references/documentation-sources.md).
//
// Source: docs "Writing Unit Tests" (verify IBackgroundJobClient.Create),
// with the documented `job.Args[0] == id` comparison corrected to Equals(...).

using System.Collections.Concurrent;
using Hangfire;
using Hangfire.Common;
using Hangfire.InMemory;
using Hangfire.States;
using Moq;
using Xunit;

namespace HangfireExamples.Tests;

public sealed class CommentService(IBackgroundJobClient jobs)
{
    public string Create(int commentId) => jobs.Enqueue(() => CheckForSpam(commentId));

    public string RemindLater(int commentId) =>
        jobs.Schedule(() => CheckForSpam(commentId), TimeSpan.FromHours(1));

    public static void CheckForSpam(int commentId) => Processed.Add(commentId);

    public static readonly ConcurrentBag<int> Processed = new();
}

public class JobCreationTests
{
    [Fact]
    public void Create_EnqueuesCheckForSpam_WithCommentId()
    {
        var client = new Mock<IBackgroundJobClient>();
        var service = new CommentService(client.Object);

        service.Create(42);

        // Enqueue/Schedule are extension methods: verify the interface method Create(Job, IState).
        client.Verify(x => x.Create(
            It.Is<Job>(job => job.Type == typeof(CommentService)
                              && job.Method.Name == nameof(CommentService.CheckForSpam)
                              && Equals(job.Args[0], 42)),
            It.IsAny<EnqueuedState>()));
    }

    [Fact]
    public void RemindLater_SchedulesJob_InTheFuture()
    {
        var client = new Mock<IBackgroundJobClient>();
        var service = new CommentService(client.Object);

        service.RemindLater(7);

        client.Verify(x => x.Create(
            It.Is<Job>(job => Equals(job.Args[0], 7)),
            It.Is<ScheduledState>(s => s.EnqueueAt > DateTime.UtcNow.AddMinutes(59))));
    }

    [Fact]
    public void Registrar_RegistersRecurringJobs_WithStableIds()
    {
        var manager = new Mock<IRecurringJobManager>();

        new RecurringJobsRegistrar(manager.Object).Register();

        manager.Verify(x => x.AddOrUpdate(
            RecurringJobsRegistrar.DailySalesReport,
            It.Is<Job>(job => job.Method.Name == nameof(IReportJobs.BuildDailySalesReportAsync)
                              && job.Queue == "reports"),
            "30 2 * * *",
            It.Is<RecurringJobOptions>(o => o.TimeZone.Id == "Europe/Warsaw")));

        manager.Verify(x => x.AddOrUpdate(
            RecurringJobsRegistrar.PurgeUploads,
            It.IsAny<Job>(), Cron.Hourly(), It.IsAny<RecurringJobOptions>()));
    }

    [Fact]
    public async Task EnqueuedJob_IsExecuted_ByARealServer_OnInMemoryStorage()
    {
        // Fresh storage per test; never rely on JobStorage.Current in parallel tests.
        using var storage = new InMemoryStorage();
        var client = new BackgroundJobClient(storage);

        using (new BackgroundJobServer(new BackgroundJobServerOptions { WorkerCount = 1 }, storage))
        {
            var jobId = client.Enqueue(() => CommentService.CheckForSpam(1001));

            var monitoring = storage.GetMonitoringApi();
            var deadline = DateTime.UtcNow.AddSeconds(30);
            while (monitoring.JobDetails(jobId).History.FirstOrDefault()?.StateName != SucceededState.StateName)
            {
                Assert.True(DateTime.UtcNow < deadline, "Job did not succeed in time.");
                await Task.Delay(100);
            }
        }

        Assert.Contains(1001, CommentService.Processed);
    }
}
