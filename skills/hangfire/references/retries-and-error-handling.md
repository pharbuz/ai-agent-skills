# Automatic Retries, Exceptions, and Failed Jobs

Sources: `background-processing/dealing-with-exceptions.html`,
`best-practices.html`, `tutorials/send-email.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

## What happens when a job throws

1. The exception is caught. Hangfire never lets job or filter exceptions
   crash the process.
2. Hangfire *tries* to move the job to **Failed**. State election runs
   filters, which may change the target state.
3. The global `AutomaticRetryAttribute` intercepts the transition. If
   attempts remain, it **schedules** the job again with an increasing delay
   and logs a **warning**.
4. After the attempts are exhausted, the job ends in **Failed** (logged as
   an **error**) by default. Failed jobs **do not expire**. They stay
   until you retry (requeue) or delete them from the Dashboard or the API.

Internal Hangfire errors (storage connectivity, and so on) are also logged.
In the worst case, background processing stops after **10** retry attempts
with an increasing delay. Enable logging so you notice this (see
[logging-and-monitoring.md](logging-and-monitoring.md)).

![Failed jobs page with Requeue and Delete actions and exception details](../assets/images/failed-job.png)

## `AutomaticRetryAttribute`

The global default is **10 attempts** (`AutomaticRetryAttribute.DefaultRetryAttempts`).

```csharp
// No retries for this job
[AutomaticRetry(Attempts = 0)]
public void BackgroundMethod() { }

// More retries
[AutomaticRetry(Attempts = 20)]
public static void NotifyNewComment(int commentId) { }

// Change the global default
GlobalJobFilters.Filters.Add(new AutomaticRetryAttribute { Attempts = 5 });
```

Properties (API-verified, 1.8.25):

| Property | Use |
|---|---|
| `Attempts` | Max retry attempts (`0` = fail immediately) |
| `DelaysInSeconds` | Explicit delay per attempt, e.g. `new[] { 10, 60, 300 }` |
| `DelayInSecondsByAttemptFunc` | Custom backoff `Func<long, int>` |
| `OnAttemptsExceeded` | `AttemptsExceededAction.Fail` (default) or `AttemptsExceededAction.Delete` |
| `OnlyOn` / `ExceptOn` | Retry only for, or never for, specific exception types |
| `LogEvents` | Toggle retry log messages |

```csharp
[AutomaticRetry(Attempts = 5, DelaysInSeconds = new[] { 30, 120, 600, 1800, 3600 },
    ExceptOn = new[] { typeof(ArgumentException) })]
public async Task SyncCustomerAsync(int customerId, CancellationToken token) { /* ... */ }

// Fire-and-forget telemetry: drop instead of piling up in Failed
[AutomaticRetry(Attempts = 3, OnAttemptsExceeded = AttemptsExceededAction.Delete)]
public void PushMetrics() { }
```

### Global registration with DI (ASP.NET Core)

```csharp
builder.Services.AddSingleton(new AutomaticRetryAttribute { Attempts = 5 });

builder.Services.AddHangfire((provider, configuration) => configuration
    .UseSqlServerStorage(connectionString)
    .UseFilter(provider.GetRequiredService<AutomaticRetryAttribute>()));
```

`GlobalJobFilters.Filters` already contains the default
`AutomaticRetryAttribute`. The docs simply `Add` another instance.
Engineering recommendation: remove the default first so that only one
global retry policy exists. `JobFilterCollection.Remove<T>()` is
API-verified.

```csharp
GlobalJobFilters.Filters.Remove<AutomaticRetryAttribute>();
GlobalJobFilters.Filters.Add(new AutomaticRetryAttribute { Attempts = 5 });
```

Attribute precedence follows filter scopes (global → type → method). A
method-level `[AutomaticRetry]` overrides the global one for that job.

## Design jobs for retries: reentrancy and idempotency

Retries mean **at-least-once** execution. A job may run more than once:
after an exception, after a server crash mid-job, after an invisibility
timeout, or when someone clicks Requeue. The docs call this making methods
**reentrant**.

Documented example:

```csharp
// Risky: a failure after Send (or a retry) sends a duplicate
public void Method()
{
    _emailService.Send("person@example.com", "Hello!");
}

// Reentrant: check-then-act guarded by persisted state
public void Method(int deliveryId)
{
    if (_emailService.IsNotDelivered(deliveryId))
    {
        _emailService.Send("person@example.com", "Hello!");
        _emailService.SetDelivered(deliveryId);
    }
}
```

Engineering checklist for idempotent jobs:

- Pass a **business id** (`orderId`, `deliveryId`) and record completion in
  the same transaction as the side effect, when you can.
- Use unique constraints or upserts in your database to absorb duplicates.
- Send an **idempotency key** to external APIs (payment providers and
  similar).
- Split multi-step work into steps that you can repeat safely, or into
  continuations.
- Don't rely on `DisableConcurrentExecution` or throttling mutexes for
  correctness. The docs say they are best-effort.
- Let `OperationCanceledException` from shutdown propagate. Hangfire
  re-queues the job.

See [`../examples/IdempotentJob.cs`](../examples/IdempotentJob.cs).

## Transient vs. permanent errors

| Error type | Handling |
|---|---|
| Transient (network blip, deadlock, 503) | Let it throw, and rely on automatic retries with backoff |
| Permanent (validation, missing entity that will never exist) | Don't throw to retry. Return early, log, or move to `Deleted`. Use `ExceptOn` to skip retries for known permanent exception types |
| Bug in job code | Exhaust retries → Failed. Fix and deploy, then click **Requeue** on the Failed page ("fix-deploy-retry", from the email tutorial) |

## Logging failures

A filter that logs only final failures (from the tutorial):

```csharp
public class LogFailureAttribute : JobFilterAttribute, IApplyStateFilter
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

    public void OnStateUnapplied(ApplyStateContext context, IWriteOnlyTransaction transaction) { }
}
```

The tutorial uses `context.JobId`. In 1.8, `context.BackgroundJob.Id` is the
non-obsolete accessor. Register it globally with
`GlobalConfiguration.Configuration.UseFilter(new LogFailureAttribute())`, or
per method with `[LogFailure]`.
