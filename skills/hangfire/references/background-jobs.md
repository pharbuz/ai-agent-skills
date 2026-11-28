# Background Jobs: Fire-and-Forget, Delayed, Continuations, Arguments

Sources: `background-methods/index.html`, `calling-methods-in-background.html`,
`calling-methods-with-delay.html`, `passing-arguments.html`,
`writing-unit-tests.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

## Two client APIs

| API | Use when |
|---|---|
| `BackgroundJob` static facade | Scripts, samples, legacy code. Uses `JobStorage.Current` |
| `IBackgroundJobClient` (default `BackgroundJobClient`) | **Application code.** It is injected by DI in ASP.NET Core / Generic Host, and you can mock it in tests (see [testing.md](testing.md)) |

`BackgroundJob` is a thin facade over `IBackgroundJobClient`. All the
methods below exist on both: as statics on `BackgroundJob`, and as
extension methods on `IBackgroundJobClient`. Every creation method returns
the **job id** (`string`).

## Fire-and-forget

```csharp
// Static method
BackgroundJob.Enqueue(() => Console.WriteLine("Hello, world!"));

// Instance method, activated by the JobActivator / DI container
client.Enqueue<IEmailSender>(x => x.Send(userId, "Welcome"));

// Async method (Task-returning methods are supported)
client.Enqueue<IReportService>(x => x.BuildAsync(reportId, CancellationToken.None));

// Explicit queue (1.8+, API-verified; storage must support it)
client.Enqueue<IReportService>("reports", x => x.BuildAsync(reportId, CancellationToken.None));
```

What `Enqueue` does, in order: serialize the method and arguments → create
the job → save it to storage → put it on its queue → return. It does **not**
run the method. A worker then fetches the job and hides it from other
workers, performs it with all filters, and removes it from the queue **only
after** processing finishes. If the process dies, compensation logic
re-queues the job:

| Storage | Fetch / recovery behavior (documented) |
|---|---|
| SQL Server | SQL transactions or sliding invisibility. With `SlidingInvisibilityTimeout` (default 5 min in 1.8), an abandoned job becomes visible again after the timeout. With the legacy transactional fetch, it is returned immediately |
| MSMQ (deprecated) | Transactional queues, immediate fetch |
| Redis (Pro) | Blocking `BRPOPLPUSH`, immediate fetch. Docs: after process termination, jobs are re-queued after an invisibility timeout (30 min, an option that is obsolete since Pro.Redis 2.4.0) |

## Delayed (scheduled) jobs

```csharp
BackgroundJob.Schedule(() => Console.WriteLine("Hello, world"), TimeSpan.FromDays(1));

// Absolute time (API-verified)
client.Schedule<IReminderService>(x => x.Remind(orderId), DateTimeOffset.UtcNow.AddHours(2));
```

The server's schedule poller moves due jobs to their queues. It checks every
`SchedulePollingInterval`, which defaults to **15 seconds**:

```csharp
var options = new BackgroundJobServerOptions { SchedulePollingInterval = TimeSpan.FromMinutes(1) };
var server = new BackgroundJobServer(options);
```

Delayed jobs run late, or not at all, when no server is running. In IIS,
disable the idle timeout and use application auto-start (see
[deployment-and-production.md](deployment-and-production.md)).

## Continuations

API-verified. Continuations are mentioned in the docs only inside batches.

```csharp
var parentId = client.Enqueue<IImporter>(x => x.Import(fileId));

// Runs after the parent succeeds (default)
client.ContinueJobWith<INotifier>(parentId, x => x.ImportFinished(fileId));

// Runs after the parent reaches any final state (Succeeded or Deleted)
client.ContinueJobWith<ICleanup>(parentId, x => x.DeleteTempFiles(fileId),
    JobContinuationOptions.OnAnyFinishedState);

// Runs only if the parent was deleted (1.8; useful for "catch"-like flows)
client.ContinueJobWith<IAlerts>(parentId, x => x.ImportAbandoned(fileId),
    JobContinuationOptions.OnlyOnDeletedState);
```

- `JobContinuationOptions`: `OnlyOnSucceededState` (default),
  `OnAnyFinishedState`, `OnlyOnDeletedState`. The 1.8 upgrade guide
  mentions "more options for continuations to implement even
  try/catch/finally semantics".
- The continuation stays in the **Awaiting** state until the parent
  finishes.
- A **Failed** parent is not finished. Its continuations wait until the
  parent is retried and succeeds, or is deleted.
- `BackgroundJob.ContinueWith(...)` is `[Obsolete]`. Use `ContinueJobWith`.
- Continuations across *batches* are a Pro feature (see
  [batches.md](batches.md)).

## Managing existing jobs (API-verified)

```csharp
client.Delete(jobId);                         // moves to Deleted (final) state
client.Requeue(jobId);                        // moves to Enqueued, e.g. after fixing a bug
client.Reschedule(jobId, TimeSpan.FromMinutes(30));
client.ChangeState(jobId, new EnqueuedState("critical"));
```

`Delete`, `Requeue`, and `Reschedule` also have `fromState` overloads. These
only perform the transition when the job is currently in that state, which
makes them safe against races.

## Passing arguments

Arguments are serialized with Newtonsoft.Json. Arrays, collections, and
custom objects all work, but:

- `ref` and `out` parameters are **not supported**.
- Keep arguments **small**: store data in your database and pass the
  **id** (`Method(int entityId)`, not `Method(Entity entity)`).
- Arguments can become **stale**. A job may run days or weeks later, and
  the record may have been changed or deleted in the meantime. Re-load the
  data inside the job, and handle "not found".
- Expressions are evaluated at enqueue time. Each argument expression (for
  example `DateTime.Now` or `model.Id`) is computed by the client, and its
  value is stored.

```csharp
// Good: small, stable, re-loaded inside the job
client.Enqueue<ICommentNotifier>(x => x.NotifyNewComment(comment.Id));
```

## Job identity, display names, and metadata

- The job id is a storage-specific string (for SQL Server, a `bigint` as a
  string).
- `[JobDisplayName("Send invoice {0}")]` on a method customizes how the job
  is shown in the Dashboard (API-verified).
- Inside a job, you can get `PerformContext` by declaring a parameter of
  that type and passing `null` when you enqueue. Hangfire injects the real
  instance at execution time (API-verified type with `BackgroundJob.Id`,
  `GetJobParameter<T>`, and `SetJobParameter`). Also,
  `IJobCancellationToken` is replaced at runtime (documented).

## Async jobs

`Task`-returning methods are supported directly (`Expression<Func<Task>>`
overloads). Awaiting inside jobs is fine. Never block with `.Result` /
`.GetAwaiter().GetResult()`: the 1.7 guide warns this can deadlock when
`BackgroundJobServerOptions.TaskScheduler` is `null`. Accept a
`CancellationToken` parameter and enqueue it with `CancellationToken.None`.
See [background-processing.md](background-processing.md#cancellation-tokens).
