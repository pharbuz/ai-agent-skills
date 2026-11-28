# Testing Hangfire Code

Sources: `background-methods/writing-unit-tests.html`,
`background-methods/passing-dependencies.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

## Three layers to test

| Layer | What to verify | How |
|---|---|---|
| **Job logic** | The method does the right thing, and is idempotent and cancellable | Plain unit tests. Call the method directly. Hangfire adds nothing (except `IJobCancellationToken`, which you can stub, or `JobCancellationToken.Null`) |
| **Job creation** | Your code enqueues the right method with the right arguments, queue, and state | Mock `IBackgroundJobClient` / `IRecurringJobManager` |
| **Wiring** | Configuration, DI activation, filters, and serialization round-trips actually work | Integration test with `Hangfire.InMemory` (or a disposable SQL Server) and a real `BackgroundJobServer` |

## Make enqueuing testable

Don't call the static `BackgroundJob` in code under test. Depend on
`IBackgroundJobClient`. `BackgroundJob` is just a facade over it, and
ASP.NET Core registers it in DI.

```csharp
public class HomeController : Controller
{
    private readonly IBackgroundJobClient _jobClient;

    public HomeController(IBackgroundJobClient jobClient) => _jobClient = jobClient;

    public IActionResult Create(Comment comment)
    {
        // ...
        _jobClient.Enqueue(() => CheckForSpam(comment.Id));
        return Ok();
    }

    public static void CheckForSpam(int commentId) { }
}
```

## Verify the created job with Moq (documented pattern, corrected)

All `Enqueue`/`Schedule`/`ContinueJobWith` helpers are **extension methods**
that end up calling `IBackgroundJobClient.Create(Job job, IState state)`.
Verify that call:

```csharp
[Fact]
public void CheckForSpamJob_ShouldBeEnqueued()
{
    var client = new Mock<IBackgroundJobClient>();
    var controller = new HomeController(client.Object);
    var comment = new Comment { Id = 42 };

    controller.Create(comment);

    client.Verify(x => x.Create(
        It.Is<Job>(job => job.Method.Name == nameof(HomeController.CheckForSpam)
                          && Equals(job.Args[0], comment.Id)),
        It.IsAny<EnqueuedState>()));
}
```

- `job.Method` identifies the method only. Use `job.Type` to check the
  declaring type.
- The docs' original used `job.Args[0] == comment.Id`. That compares a boxed
  `object` by reference, so it never matches a value type. Use `Equals(...)`.
- For delayed jobs, verify `It.IsAny<ScheduledState>()` and inspect
  `ScheduledState.EnqueueAt`. For continuations, use `AwaitingState`. For an
  explicit queue, check `EnqueuedState.Queue`.

Moq can't intercept extension methods directly. Always verify `Create`.

The same idea works without a mocking library, using a small fake (see
[`../examples/JobCreationTests.cs`](../examples/JobCreationTests.cs), which
was compiled and run).

## Recurring job registration

Mock `IRecurringJobManager` and verify
`AddOrUpdate(string recurringJobId, Job job, string cronExpression, RecurringJobOptions options)`.
That is the interface method that the extension overloads call. You can
also assert the ids your registrar uses, since ids are part of your data
contract.

## Integration tests with Hangfire.InMemory

```csharp
var storage = new InMemoryStorage();
var client = new BackgroundJobClient(storage);
using var server = new BackgroundJobServer(
    new BackgroundJobServerOptions { WorkerCount = 1, SchedulePollingInterval = TimeSpan.FromSeconds(1) },
    storage);

var jobId = client.Enqueue(() => TestJobs.Record("hello"));

// Poll the job's state through the monitoring API until it reaches a final state.
var monitoring = storage.GetMonitoringApi();
```

Tips (engineering):

- Use a **fresh storage instance per test**. Avoid `JobStorage.Current` and
  `GlobalConfiguration` in parallel tests, because they are process-wide
  statics.
- Pass the storage explicitly to `BackgroundJobClient` / `BackgroundJobServer`.
- Dispose the server at the end of each test (graceful shutdown).
- Expect asynchronous completion. Poll with a timeout instead of `Thread.Sleep`.
- For serialization tests, round-trip arguments through `Job.FromExpression`
  and check that `job.Args` contains what you expect. Keep argument types
  simple.
