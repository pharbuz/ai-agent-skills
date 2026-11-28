# Batches and Batch Continuations (Hangfire Pro, commercial)

Source: `background-methods/using-batches.html`, and the batch section of
`background-processing/throttling.html` (see
[documentation-sources.md](documentation-sources.md)).

> **Pro only.** Requires a Hangfire Pro subscription and the private feed.
> The snippets below are **as documented, not compiled**, because the
> package was not available for validation.

## What batches solve

A loop of `Enqueue` calls is not atomic. If storage fails at `i == 500`,
500 jobs already exist and may already be running, and re-running the loop
sends duplicates. A **batch** creates all of its jobs **atomically**: if
creation fails, none of them are processed.

```csharp
BatchJob.StartNew(x =>
{
    for (var i = 0; i < 1000; i++)
    {
        x.Enqueue(() => SendEmail(i));
    }
});
```

(Engineering note: the loop variable is evaluated when each expression is
created, so every job gets its own `i`.)

## Setup

```powershell
PM> Install-Package Hangfire.Pro
```

```csharp
GlobalConfiguration.Configuration.UseBatches();                       // filters + Dashboard pages
GlobalConfiguration.Configuration.UseBatches(TimeSpan.FromDays(2));   // retention of succeeded batches (default 7 days)
```

Supported storages: **Hangfire.InMemory, Hangfire.SqlServer,
Hangfire.Pro.Redis** only. Batches need extra storage methods.

## Continuations

```csharp
var id1 = BatchJob.StartNew(/* ... */);
var id2 = BatchJob.ContinueBatchWith(id1, x =>
{
    x.Enqueue(() => MarkCampaignFinished());
    x.Enqueue(() => NotifyAdministrator());
});
```

A batch continuation runs when **all** jobs of the parent batch are
finished. Inside a batch you can also `Schedule`, `ContinueJobWith`, and
chain continuations:

```csharp
var batchId = BatchJob.StartNew(x =>
{
    x.Enqueue(() => Console.Write("1a... "));
    var id1 = x.Schedule(() => Console.Write("1b... "), TimeSpan.FromSeconds(1));
    var id2 = x.ContinueJobWith(id1, () => Console.Write("2... "));
    x.ContinueJobWith(id2, () => Console.Write("3... "));
});

BatchJob.ContinueBatchWith(batchId, x => x.Enqueue(() => Console.WriteLine("4...")));
```

The throttling page also shows
`batch.ContinueBatchWith(id, () => ..., options: BatchContinuationOptions.OnAnyFinishedState)`,
which runs a continuation even if some jobs ended non-successfully.

## Nested batches (Pro 2.0+)

```csharp
BatchJob.StartNew(parent =>
{
    parent.Enqueue(() => Console.WriteLine("First"));
    parent.StartNew(child => child.Enqueue(() => Console.WriteLine("Second")));
});
```

- There is no limit on nesting depth. The whole hierarchy is created in
  **one transaction**.
- A parent is **succeeded** when all children (jobs and batches) succeeded.
  It is **finished** when all children are in a final state.
- Continuations can target multiple nested batches at once.
- Pro 2.1.0+: continuations **inside** batches, for both batches and jobs
  (`parent.ContinueBatchWith(nested1, ...)`, `parent.ContinueJobWith(nested2, nested => ...)`).

## Modifying batches (Pro 2.0+)

```csharp
var batchId = BatchJob.StartNew(batch => batch.Enqueue(() => Console.WriteLine("First")));
BatchJob.Attach(batchId, batch => batch.Enqueue(() => Console.WriteLine("Second")));
```

- When you attach to a finished batch, it moves back to *started*.
- An empty batch (`BatchJob.StartNew(batch => { })`) is *completed* until
  something is attached.
- Pattern for processing a huge list: start a batch with one job that
  receives `batch.Id`, add the continuation, then `Attach` per-record jobs
  from inside that job.

```csharp
var batchId = BatchJob.StartNew(batch => batch.Enqueue(() => ProcessHugeList(batch.Id, listId)));
BatchJob.ContinueBatchWith(batchId, batch => batch.Enqueue(() => SendNotification(listId)));

// inside ProcessHugeList(string batchId, int listId)
BatchJob.Attach(batchId, batch =>
{
    foreach (var record in records)
    {
        batch.Enqueue(() => ProcessRecord(listId, record.Id));
    }
});
```

(The docs' version has an extra `)` on the `ProcessRecord` line.)

## Mixing batches and plain jobs (Pro 2.0+)

```csharp
var backgroundJob = new BackgroundJobClient();
var batchId = BatchJob.StartNew(/* ... */);
backgroundJob.ContinueBatchWith(batchId, () => Console.WriteLine("Continuation"));   // job after batch

var jobId = BackgroundJob.Enqueue(() => Console.WriteLine("Antecedent"));
BatchJob.ContinueJobWith(jobId, batch => batch.Enqueue(() => Console.WriteLine("Continuation"))); // batch after job
```

## Cancellation

```csharp
var batchId = BatchJob.StartNew(/* a lot of jobs */);
BatchJob.Cancel(batchId);   // or the Dashboard button
```

`Cancel` only sets a flag on the batch, so it is cheap even for millions of
jobs. When each job is about to execute, a filter checks the flag and moves
the job to **Deleted**.

## Throttling a whole batch (requires Hangfire.Ace)

See [throttling.md](throttling.md#throttling-batches).
