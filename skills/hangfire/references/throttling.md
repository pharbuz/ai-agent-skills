# Concurrency and Rate Limiting (Hangfire.Throttling / Hangfire Ace, commercial)

Source: `background-processing/throttling.html` (see
[documentation-sources.md](documentation-sources.md)).

> **Commercial.** `Hangfire.Throttling` is part of **Hangfire.Ace** and ships
> on a separate private feed (different from Hangfire Pro). The snippets in
> this file are **as documented, not compiled**.

## What it is (and isn't)

Throttlers are state-changing **job filters**. They limit how many jobs run
concurrently, or how many run per time window, **without** dedicated
queues or worker pools. A throttled job is **rescheduled** (default: 1
minute later) or **deleted**, so the worker is freed for other jobs. The
goal is to reduce load on external resources such as databases and
third-party APIs.

> ⚠️ **Best-effort only.** Throttlers act on *different* jobs. Nothing reliably
> prevents the *same* job from running twice (the reasons are retries,
> failover, and abandoned fetches). `DisableConcurrentExecution` narrows the
> window, but it depends on a live connection that can drop silently.
> Correctness requires **transactions / CAS / idempotent jobs**.

## Requirements and setup

- Storages: Hangfire.SqlServer (≥ 1.7 recommended), Hangfire.Pro.Redis
  (≥ 2.4.0 recommended), and Hangfire.InMemory (≥ 0.7.0 recommended). Other
  storages are not supported.

```xml
<PackageReference Include="Hangfire.Throttling" Version="1.*" />
```

```csharp
GlobalConfiguration.Configuration
    .UseXXXStorage()
    .UseThrottling();   // REQUIRED, or throttled jobs eventually end in Failed

GlobalConfiguration.Configuration
    .UseXXXStorage()
    .UseThrottling(ThrottlingAction.RetryJob, TimeSpan.FromMinutes(1)); // default action + min retry delay (≥ 15 s)

// With a DI-resolved filter provider (ASP.NET Core):
GlobalConfiguration.Configuration
    .UseXXXStorage()
    .UseThrottling(provider.Resolve<IJobFilterProvider>, ThrottlingAction.RetryJob, TimeSpan.FromMinutes(1));
```

## Resource identifiers and the manager

Most primitives must be created first through `IThrottlingManager`, under a
**resource identifier**: a string of at most **100 characters**, kept simple
and lowercase. `AddOrUpdate*` methods are idempotent, so call them at
startup.

```csharp
using Hangfire.Throttling;

IThrottlingManager manager = new ThrottlingManager();
manager.AddOrUpdateSemaphore("orders", new SemaphoreOptions(limit: 20));
```

> The docs use both `new SemaphoreOptions(limit: 20)` and
> `new SemaphoreOptions(maxCount: 100)`. Check the actual parameter name
> with IntelliSense in your installed version.

## Applying throttlers

```csharp
[Semaphore("orders")]                              // applies to all methods
public interface IOrderProcessingJobsV1
{
    int CreateOrder();

    [Mutex("orders:{0}")]                          // per-order mutex + the semaphore
    void ProcessOrder(long orderId);

    [Throttling(ThrottlingAction.DeleteJob, minimumDelayInSeconds: 120)]
    void CancelOrder(long orderId);                // delete instead of reschedule when throttled
}
```

- A worker must acquire **all** applicable throttlers. If any one fails, the
  job is throttled.
- A throttler stays held until the job leaves Processing (*Relaxed*
  mode, the default), or until the job reaches a final state (*Strict*
  mode).
- Throttler release and the job's state transition happen in **one
  transaction**.

### Strict mode

```csharp
[Mutex("orders:{0}")]
[Throttling(StrictMode = true)]
Task ProcessOrderAsync(long orderId);
```

In Strict mode, mutexes and semaphores are released only when the job is
**Succeeded or Deleted** (not Failed). This keeps other jobs from seeing
partial side effects. It affects concurrency limiters only.

### Removing throttlers safely

For **concurrency limiters**, switch to release-only mode first. Remove the
attribute only after the in-flight jobs have drained:

```csharp
[Mutex("orders:{0}", Mode = ThrottlerMode.Release)]   // default: ThrottlerMode.AcquireAndRelease
Task ProcessOrderAsync(long orderId);
```

Rate limiters do nothing on release, so you can remove their attributes
directly.

## Concurrency limiters

### Mutex

Only one job holding a given resource id runs at a time. Mutexes are
created dynamically, so no manager call is needed. Ids can use argument
placeholders:

```csharp
[Mutex("my-resource")] public void FirstMethod() { }
[Mutex("my-resource")] public void SecondMethod() { }       // shares the same mutex

[Mutex("orders:{0}")] public void ProcessOrder(long orderId) { }
[Mutex("newsletters:{0}:{1}")] public void ProcessNewsletter(int tenantId, long newsletterId) { }
```

- Not suited to hundreds of jobs contending for one mutex: rescheduling
  adds delay, and scheduling isn't fair.
- If a job holding a mutex is terminated, it re-enters the mutex when
  retried. The mutex is held until the job reaches a final state.

### Semaphore

At most N concurrent jobs. A semaphore must be created first, and dynamic
ids are **not** allowed.

```csharp
manager.AddOrUpdateSemaphore("newsletter", new SemaphoreOptions(maxCount: 100));

[Semaphore("newsletter")] public void SendMonthlyNewsletter() { }
[Semaphore("newsletter")] public void SendDailyNewsletter() { }

manager.RemoveSemaphoreIfExists("newsletter");   // throws InvalidOperationException if jobs still hold it
```

- If you lower `maxCount` while jobs are running, the limit is temporarily
  exceeded and then converges.
- A missing semaphore makes the job fail at runtime.
- Multiple executions of the *same* job count as one.

### Throttling batches

Mutexes (Throttling 1.3+) and semaphores (1.4+) can use a **job parameter**
as the owner instead of the job id. Use `ParameterName = "BatchId"` to
protect an entire Pro batch:

```csharp
[Mutex("orders-api", Mode = ThrottlerMode.Acquire, ParameterName = "BatchId")]
public static void StartBatch() { }

[Mutex("orders-api", Mode = ThrottlerMode.Release, ParameterName = "BatchId")]
public static void CompleteBatch() { }

BatchJob.StartNew(batch =>
{
    var startId = batch.Enqueue(() => StartBatch());
    var bodyId = batch.ContinueJobWith(startId, nested =>
    {
        for (var i = 0; i < 5; i++) nested.Enqueue(() => Thread.Sleep(5000));
    });
    batch.ContinueBatchWith(bodyId, () => CompleteBatch(),
        options: BatchContinuationOptions.OnAnyFinishedState);   // release even on non-success
});
```

## Rate limiters

### Fixed window

N executions per fixed interval (minimum interval 1 s). It stores only the
interval timestamp and a counter.

```csharp
manager.AddOrUpdateFixedWindow("github", new FixedWindowOptions(5000, TimeSpan.FromHours(1)));

[FixedWindow("github")] public void ProcessCommits() { }

manager.RemoveFixedWindowIfExists("github");   // remove attributes first
```

Bursts can reach 2N across an interval boundary (4 runs at 12:59 and 4 more
at 13:00):

![Fixed window: jobs 1–4 in interval 1, 5–8 in interval 2, 9 throttled](../assets/images/fixed-window.png)

### Sliding window

The interval is split into **buckets**, and the limit holds across every
bucket-aligned interval:

```csharp
manager.AddOrUpdateSlidingWindow("dropbox", new SlidingWindowOptions(
    limit: 4, interval: TimeSpan.FromHours(1), buckets: 3));

[SlidingWindow("dropbox")] public void ProcessFiles() { }

manager.RemoveSlidingWindowIfExists("dropbox");
```

![Sliding window with three buckets: job 5 throttled; 6–9 delayed to a later bucket](../assets/images/sliding-window.png)

More buckets give smoother limiting. The minimum bucket length is 1 s.
Small violations are still possible by design, because per-job timestamps
aren't stored.

### Dynamic window (per-argument, e.g. per tenant)

```csharp
[DynamicWindow("newsletter", "tenant:{0}")]
public void SendNewsletter(long tenantId, string template) { }

// Fixed sub-windows: 4/hour per tenant, up to 1000 sub-windows
manager.AddOrUpdateDynamicWindow("newsletter", new DynamicWindowOptions(
    limit: 4, interval: TimeSpan.FromHours(1), buckets: 1));

// Sliding sub-windows
manager.AddOrUpdateDynamicWindow("newsletter", new DynamicWindowOptions(
    limit: 4, interval: TimeSpan.FromHours(1), buckets: 60));

// Capacity: max 20 executions across at most 5 sub-windows of 4
manager.AddOrUpdateDynamicWindow("newsletter", new DynamicWindowOptions(
    capacity: 20, limit: 4, interval: TimeSpan.FromHours(1), buckets: 60));

// Rebalancing: per-tenant limit between 2 and 20 depending on active tenants
manager.AddOrUpdateDynamicWindow("newsletter", new DynamicWindowOptions(
    capacity: 20, minLimit: 2, maxLimit: 20, interval: TimeSpan.FromHours(1), buckets: 60));

manager.RemoveDynamicWindowIfExists("newsletter");
```

Rebalancing example (capacity 20/hour): 1 tenant → 20; 2 → 10 each;
3 → 7, 7, 6; 4 → 5 each; 10 → 2 each. This gives fair sharing for
multi-tenant workloads.

## Open-source alternatives (engineering)

If you can't use Hangfire.Ace:

- Cap concurrency with **dedicated queues and servers** with a small
  `WorkerCount` (see [background-processing.md](background-processing.md)).
- Use `[DisableConcurrentExecution]` for best-effort mutual exclusion.
- Enforce rate limits inside the job, with a token bucket in your database
  or Redis. When the limit is hit, reschedule with `IBackgroundJobClient.Schedule`
  and return.
