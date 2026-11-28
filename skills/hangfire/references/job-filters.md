# Job Filters, Lifecycle, and Extensibility

Sources: `extensibility/index.html`, `extensibility/using-job-filters.html`,
`background-methods/index.html` (job parameters), `tutorials/send-email.html`,
`background-processing/throttling.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

Hangfire's processes (creation, performance, state changes) use the
*chain-of-responsibility* pattern. You can intercept them with **job
filters**, much like ASP.NET MVC action filters.

## Filter interfaces and when they run

| Interface | Methods | Runs in | Typical use |
|---|---|---|---|
| `IClientFilter` | `OnCreating(CreatingContext)`, `OnCreated(CreatedContext)` | Client, while the job is created | Capture ambient data as **job parameters** (tenant, correlation id, culture); cancel creation (`context.Canceled = true`) |
| `IServerFilter` | `OnPerforming(PerformingContext)`, `OnPerformed(PerformedContext)` | Worker, around the method call | Restore ambient context, timing, logging; cancel execution (`Canceled = true`, which moves the job to **Deleted** in 1.8, previously **Succeeded**) |
| `IElectStateFilter` | `OnStateElection(ElectStateContext)` | During a state transition, before the state is chosen | Change the candidate state (`AutomaticRetry`, `Queue`, `LatencyTimeout` work this way) |
| `IApplyStateFilter` | `OnStateApplied`, `OnStateUnapplied` (with `IWriteOnlyTransaction`) | When a state is applied or unapplied, inside the storage transaction | Bookkeeping, alerts on Failed, metrics |
| `IClientExceptionFilter` / `IServerExceptionFilter` | Exception hooks | Client / server | API-verified |

In 1.7+, `CreatingContext.InitialState` / `CreatedContext.InitialState` are
`null` for recurring-job creation. Use `IElectStateFilter` /
`IApplyStateFilter` to see the initial state (1.7 breaking change).

## Writing a filter (documented sample, modernized)

```csharp
public class LogEverythingAttribute : JobFilterAttribute,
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
```

`ILog` / `LogProvider` come from `Hangfire.Logging`. The documented sample
compiles against 1.8.25 (see [`../examples/JobFilters.cs`](../examples/JobFilters.cs)).

## Applying filters

```csharp
[LogEverything]                       // type level
public class EmailService
{
    [LogEverything]                   // method level
    public static void Send() { }
}

GlobalJobFilters.Filters.Add(new LogEverythingAttribute());              // global
GlobalConfiguration.Configuration.UseFilter(new LogEverythingAttribute()); // global (fluent)
```

> When the job is enqueued **by interface** (`Enqueue<IEmailService>(...)`),
> put the attribute on the **interface** or its methods. Attributes on the
> implementation class are not seen, because the job's type is the
> interface.

Filter **scopes**: Global, Type, Method. Use `Order` (from
`JobFilterAttribute`) to control ordering among filters.

Engineering cautions:

- Filters are **singletons** in practice (attribute instances or global
  instances). Keep them thread-safe and stateless, and don't capture scoped
  services.
- `IApplyStateFilter` runs inside the storage transaction. Keep it fast,
  and don't do remote I/O there.
- Filters run for **every** job they apply to, including internal ones
  (recurring job instances, continuations).

## Job parameters: carrying context across the boundary

Only the method call is serialized. To carry *ambient* context (tenant,
correlation id, culture), write it as a job parameter in a client filter and
read it back in a server filter. That is how `CaptureCultureAttribute` works:
it captures `CurrentCulture` / `CurrentUICulture` at creation and restores
them during execution.

```csharp
public sealed class CorrelationIdFilter : JobFilterAttribute, IClientFilter, IServerFilter
{
    private static readonly AsyncLocal<string?> Current = new();
    public static string? CorrelationId { get => Current.Value; set => Current.Value = value; }

    public void OnCreating(CreatingContext context)
    {
        if (CorrelationId is { } id) context.SetJobParameter("CorrelationId", id);
    }

    public void OnCreated(CreatedContext context) { }

    public void OnPerforming(PerformingContext context) =>
        CorrelationId = context.GetJobParameter<string>("CorrelationId");

    public void OnPerformed(PerformedContext context) => CorrelationId = null;
}
```

(Engineering example, compile-verified. `SetJobParameter` / `GetJobParameter`
are API-verified.)

## Built-in filters

| Filter | Purpose | Source |
|---|---|---|
| `AutomaticRetryAttribute` | Retries with backoff (global default 10 attempts) | Documented, see [retries-and-error-handling.md](retries-and-error-handling.md) |
| `QueueAttribute("name")` | Choose the queue at creation | Documented, see [background-processing.md](background-processing.md#queues) |
| `CaptureCultureAttribute` | Preserve culture across the boundary | Documented |
| `DisableConcurrentExecutionAttribute(timeoutInSeconds)` | Holds a storage **distributed lock** around the job's execution (`OnPerforming`/`OnPerformed`). Engineering note, not in the docs: an execution that can't get the lock within the timeout throws, so it fails and goes through normal retries | Mentioned in the throttling docs as best-effort; API-verified ctor `(int timeoutInSeconds)`, `(string resource, int timeoutSec)` |
| `LatencyTimeoutAttribute(timeoutInSeconds)` | A state-election filter for jobs that waited too long before processing. Check the package XML docs for exact semantics | API-verified only |
| `JobDisplayNameAttribute("...")` | Dashboard display name (format placeholders `{0}` = args) | API-verified |

> ⚠️ The throttling docs warn that `DisableConcurrentExecution` "heavily relies
> on an active connection, which may be broken (and lock is released) without
> any notification". It reduces overlap but does **not** guarantee mutual
> exclusion. Design for idempotency.

## Other extension points

- `JobActivator` / `JobActivatorScope`: object creation (see
  [dependency-injection.md](dependency-injection.md)).
- `IJobFilterProvider` (`UseFilterProvider`): resolve filters from DI. The
  Hangfire.Ace throttling setup has an overload that takes one.
- Custom states (`IState`, `IStateHandler`), custom storages (`JobStorage`),
  and additional background processes (`IBackgroundProcess`, passed to
  `AddHangfireServer` / `BackgroundJobServer`). These are API-verified
  extension points that the docs don't describe beyond mentioning them.
- Dashboard: metrics (`UseDashboardMetric`), stylesheets, JavaScript, job
  details renderers.
- Community extensions: <https://www.hangfire.io/extensions.html> (not
  crawled).
