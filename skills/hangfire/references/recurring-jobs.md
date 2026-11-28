# Recurring Jobs and CRON Schedules

Sources: `background-methods/performing-recurrent-tasks.html`,
`upgrade-guides/upgrading-to-hangfire-1.8.html` (Deprecations), plus the
1.8.25 API (see [documentation-sources.md](documentation-sources.md)).

## Basics

```csharp
RecurringJob.AddOrUpdate("easyjob", () => Console.Write("Easy!"), Cron.Daily);
```

- `AddOrUpdate` **creates or updates** the recurring job with that id.
  Calling it at every startup is the normal pattern, because it is
  idempotent.
- A server component (the recurring job scheduler) checks recurring jobs on
  a **minute-based** interval and enqueues each due occurrence as a normal
  **fire-and-forget** job. That job then has the usual retries, states, and
  Dashboard visibility.
- A server must be **always running**. If no server is running, nothing is
  scheduled. In IIS, see
  [deployment-and-production.md](deployment-and-production.md).
- Ids must be **unique** (same id = same job; the last call wins). Ids **may
  be case-sensitive** depending on storage, so use one consistent casing.

## Use explicit ids and the new overloads (1.8)

These overloads are deprecated in 1.8 (`[Obsolete]`, verified):

| Deprecated | Replacement |
|---|---|
| `AddOrUpdate(() => ..., cron)` (implicit id `{TypeName}.{MethodName}`) | `AddOrUpdate("my-id", () => ..., cron)` |
| Optional parameters `timeZone:` / `queue:` | `new RecurringJobOptions { TimeZone = ... }` and the `queue` positional overload |
| `RecurringJobOptions.QueueName` | `AddOrUpdate("my-id", "critical", () => ..., cron)` |
| `RecurringJob.Trigger(id)` | `RecurringJob.TriggerJob(id)` (returns the created job id) |

```csharp
// Preferred 1.8 forms
RecurringJob.AddOrUpdate("Console.WriteLine", () => Console.WriteLine("Hi"), Cron.Daily);

RecurringJob.AddOrUpdate("my-id", () => Console.WriteLine("Hi"), Cron.Daily, new RecurringJobOptions
{
    TimeZone = TimeZoneInfo.Local
});

RecurringJob.AddOrUpdate("my-id", "critical", () => Console.WriteLine("Hi"), Cron.Daily);
```

When migrating from implicit ids, keep the **old** id so you don't create a
duplicate. For non-generic methods, it is `{TypeName}.{MethodName}`. For
generic methods, the docs advise reading the id from the Dashboard's
*Recurring Jobs* page. Then remove any orphaned ids with `RemoveIfExists`.

## Managing recurring jobs

```csharp
RecurringJob.RemoveIfExists("some-id");        // no exception if missing
string jobId = RecurringJob.TriggerJob("some-id"); // run now (1.8)
```

When you trigger a job manually, the run is **not** recorded in the
recurring job and does **not** shift its schedule. Example: a weekly
Wednesday job triggered on Friday still runs next Wednesday.

## Use `IRecurringJobManager` in application code

`RecurringJob` is a facade over `RecurringJobManager`. In DI apps, inject
`IRecurringJobManager` (registered by `AddHangfire`):

```csharp
public sealed class RecurringJobsRegistrar(IRecurringJobManager recurringJobs)
{
    public void Register()
    {
        recurringJobs.AddOrUpdate<IInvoiceService>(
            "invoices:nightly-close",
            x => x.CloseDayAsync(CancellationToken.None),
            Cron.Daily(2, 30),
            new RecurringJobOptions { TimeZone = TimeZoneInfo.Utc });

        recurringJobs.AddOrUpdate<ICleanupService>(
            "cleanup:temp-files", "maintenance",
            x => x.PurgeAsync(CancellationToken.None),
            Cron.Hourly());
    }
}
```

The documented low-level form uses a `Job` object:

```csharp
var manager = new RecurringJobManager();
manager.AddOrUpdate("some-id", Job.FromExpression(() => Method()), Cron.Yearly());
```

A complete registration pattern is in
[`../examples/RecurringJobsRegistration.cs`](../examples/RecurringJobsRegistration.cs).

## CRON expressions

The `Cron` helper returns standard CRON strings (API-verified members):
`Minutely()`, `Hourly([minute])`, `Daily([hour[, minute]])`,
`Weekly([dayOfWeek[, hour[, minute]]])`, `Monthly([day[, hour[, minute]]])`,
`Yearly([month[, day[, hour[, minute]]]])`, `Never()`, and
`MinuteInterval(n)` / `HourInterval(n)` / `DayInterval(n)` /
`MonthInterval(n)`. Prefer an explicit CRON string when the interval doesn't
divide its unit evenly. For example, `*/7` minutes restarts at every hour
boundary.

`Cron.Daily` (a method group) and `Cron.Daily()` (a string) both work,
because overloads accept `Func<string>` as well as `string`.

You can pass any standard 5-field CRON expression
(`minute hour day-of-month month day-of-week`):

| Expression | Meaning |
|---|---|
| `"*/15 * * * *"` | Every 15 minutes |
| `"0 */2 * * *"` | Every 2 hours on the hour |
| `"30 2 * * *"` | Daily at 02:30 |
| `"0 9 * * 1-5"` | Weekdays at 09:00 |
| `"0 0 1 * *"` | First day of each month at midnight |

> ⚠️ The docs' example `"0 12 * */2"` has only **four** fields. In 1.8.25,
> `AddOrUpdate` **throws** for it (verified at runtime), so do not copy it.
> Invalid CRON fails at registration, which makes startup registration a
> useful early check.

Engineering notes (not stated in the docs):

- Hangfire 1.7+ parses CRON with the Cronos library. Cronos also accepts a
  6-field form with **seconds**. The recurring scheduler still checks
  roughly once a minute, so sub-minute schedules are not precise.
- Unless you set `RecurringJobOptions.TimeZone`, schedules are evaluated in
  **UTC**. Set the time zone explicitly when business time matters,
  especially around DST.

## Misfire handling (API-verified, undocumented)

`RecurringJobOptions.MisfireHandling` takes a `MisfireHandlingMode` value:
`Relaxed`, `Strict`, or `Ignorable`. It controls what happens to occurrences
that were missed while no server was running. Behavior is not described on
docs.hangfire.io. Before you change it from the default, check the release
notes or the XML docs that ship with the package.

## Avoiding overlapping runs

A recurring job only *enqueues* a normal job when it is due. If the previous
run is still processing, the next occurrence can run **concurrently**.
Options:

- `[DisableConcurrentExecution(timeoutInSeconds)]` on the method takes a
  distributed lock for the duration of the job (see
  [job-filters.md](job-filters.md#built-in-filters)). The throttling page
  warns that it only "narrows the safety violation surface". It does not
  guarantee exclusivity.
- Make the job idempotent and check a "last processed" watermark in your
  database (recommended in all cases).
- Hangfire.Ace `[Mutex("...")]` (commercial, see
  [throttling.md](throttling.md)).
