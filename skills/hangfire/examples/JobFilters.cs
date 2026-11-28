// Job filters: lifecycle logging, failure logging, and carrying a correlation
// id across the client/server boundary via job parameters.
//
// Validation: compiled against Hangfire.Core 1.8.25 on net10.0; the
// CorrelationIdFilter round-trip was executed against Hangfire.InMemory 1.0.0
// in a smoke test (see ../references/documentation-sources.md#validation-status).
//
// Sources: docs "Using Job Filters" (LogEverythingAttribute, modernized to
// non-obsolete accessors), "Sending Mail in Background" tutorial
// (LogFailureAttribute), "Background Methods" (job parameters).

using Hangfire.Client;
using Hangfire.Common;
using Hangfire.Logging;
using Hangfire.Server;
using Hangfire.States;
using Hangfire.Storage;

namespace HangfireExamples;

public sealed class LogEverythingAttribute : JobFilterAttribute,
    IClientFilter, IServerFilter, IElectStateFilter, IApplyStateFilter
{
    private static readonly ILog Logger = LogProvider.GetCurrentClassLogger();

    public void OnCreating(CreatingContext context) =>
        Logger.InfoFormat("Creating a job based on method `{0}`...", context.Job.Method.Name);

    public void OnCreated(CreatedContext context) =>
        Logger.InfoFormat("Job based on method `{0}` has been created with id `{1}`",
            context.Job.Method.Name, context.BackgroundJob?.Id);

    public void OnPerforming(PerformingContext context) =>
        Logger.InfoFormat("Starting to perform job `{0}`", context.BackgroundJob.Id);

    public void OnPerformed(PerformedContext context) =>
        Logger.InfoFormat("Job `{0}` has been performed", context.BackgroundJob.Id);

    public void OnStateElection(ElectStateContext context)
    {
        if (context.CandidateState is FailedState failedState)
        {
            Logger.WarnFormat("Job `{0}` has been failed due to an exception `{1}`",
                context.BackgroundJob.Id, failedState.Exception);
        }
    }

    public void OnStateApplied(ApplyStateContext context, IWriteOnlyTransaction transaction) =>
        Logger.InfoFormat("Job `{0}` state was changed from `{1}` to `{2}`",
            context.BackgroundJob.Id, context.OldStateName, context.NewState.Name);

    public void OnStateUnapplied(ApplyStateContext context, IWriteOnlyTransaction transaction) =>
        Logger.InfoFormat("Job `{0}` state `{1}` was unapplied.",
            context.BackgroundJob.Id, context.OldStateName);
}

/// <summary>Logs only when a job lands in the Failed state (retries exhausted).</summary>
public sealed class LogFailureAttribute : JobFilterAttribute, IApplyStateFilter
{
    private static readonly ILog Logger = LogProvider.GetCurrentClassLogger();

    public void OnStateApplied(ApplyStateContext context, IWriteOnlyTransaction transaction)
    {
        if (context.NewState is FailedState failedState)
        {
            Logger.ErrorException(
                $"Background job #{context.BackgroundJob.Id} was failed with an exception.",
                failedState.Exception);
        }
    }

    public void OnStateUnapplied(ApplyStateContext context, IWriteOnlyTransaction transaction)
    {
    }
}

/// <summary>
/// Captures an ambient correlation id when a job is created and restores it
/// while the job runs. Register globally:
/// <c>GlobalJobFilters.Filters.Add(new CorrelationIdFilter());</c>
/// </summary>
public sealed class CorrelationIdFilter : JobFilterAttribute, IClientFilter, IServerFilter
{
    private const string ParameterName = "CorrelationId";
    private static readonly AsyncLocal<string?> Current = new();

    public static string? CorrelationId
    {
        get => Current.Value;
        set => Current.Value = value;
    }

    public void OnCreating(CreatingContext context)
    {
        if (CorrelationId is { } id)
        {
            context.SetJobParameter(ParameterName, id);
        }
    }

    public void OnCreated(CreatedContext context)
    {
    }

    public void OnPerforming(PerformingContext context) =>
        CorrelationId = context.GetJobParameter<string>(ParameterName);

    public void OnPerformed(PerformedContext context) => CorrelationId = null;
}
