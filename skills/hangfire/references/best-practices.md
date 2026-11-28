# Best Practices, Patterns, and Review Checklist

Sources: `best-practices.html`, `tutorials/send-email.html`,
`tutorials/highlight.html`, `background-methods/passing-arguments.html`,
`placing-processing-into-another-process.html`, plus engineering
recommendations, which are labeled (see
[documentation-sources.md](documentation-sources.md)).

## Documented best practices

1. **Make job arguments small and simple.** Arguments are serialized to
   JSON and stored. Pass ids and re-load the entity inside the job:
   `Method(int entityId)`, not `Method(Entity entity)`.
2. **Make background methods reentrant.** A job can be interrupted
   (exception or shutdown) and run again. Guard side effects with persisted
   state:

   ```csharp
   public void Method(int deliveryId)
   {
       if (_emailService.IsNotDelivered(deliveryId))
       {
           _emailService.Send("person@example.com", "Hello!");
           _emailService.SetDelivered(deliveryId);
       }
   }
   ```

3. **Expect latency.** There is always a delay between enqueue and
   execution (the highlighter tutorial). The UI must handle the "not done
   yet" state: show a placeholder and poll, or push a notification when the
   job is done.
4. **Use Hangfire instead of in-process threads for request offloading.**
   `async` actions don't return a response early, and raw background
   threads or the thread pool in ASP.NET lose work on recycle. Hangfire
   persists jobs and retries aborted ones (send-email tutorial). The
   tutorial measured enqueueing at about 6 ms versus about 2 s for a
   synchronous web-service call.
5. **Don't run long-running work in-process unless it can die at any
   instruction and be re-run.** With Hangfire, aborted jobs restart
   automatically.
6. **Same storage, same code base** for every client and server.

## Recommended patterns (engineering)

### Thin job entry points

Enqueue a small interface method that delegates to your domain or
application service. This keeps the serialized contract (type + method +
parameter types) small and stable:

```csharp
public interface IOrderJobs
{
    [AutomaticRetry(Attempts = 5)]
    Task SendConfirmationAsync(int orderId, CancellationToken token);
}
```

### Evolving job signatures safely

Jobs already in storage reference **exact** type names, method names, and
parameter types. When you change them:

- **Add** a new method (e.g. `SendConfirmationV2Async`) and keep the old one
  until all old jobs and recurring definitions have drained. Mark the old
  one `[Obsolete]`, and remove it in a later release.
- Don't rename or move job types or interfaces without keeping the old type
  around. With the default type serializer, renaming the assembly also
  breaks jobs. `UseSimpleAssemblyNameTypeSerializer` avoids breakage from
  version numbers only.
- Re-run `AddOrUpdate` for recurring jobs at startup. This updates their
  stored method.
- In rolling deployments, deploy **servers first**, then clients that
  enqueue the new methods.

### Transactional enqueue (outbox-like)

`Enqueue` writes to Hangfire's storage, not to your business transaction.
If you save an order and then enqueue its confirmation, a crash between the
two loses the job, or enqueues a job for an order that was rolled back.
Options:

- Enqueue **after** a successful commit, and make the job tolerate a
  missing entity.
- Or write an outbox row in the same transaction, and have a recurring job
  enqueue pending rows idempotently.
- For many jobs that must be created atomically, Pro batches give
  all-or-nothing creation (see [batches.md](batches.md)).

### Long-running jobs

- Accept a `CancellationToken`. Check it, and pass it to every async call.
- Checkpoint progress in your database so a restarted job resumes instead
  of starting over.
- Split huge workloads into many small jobs (a fan-out of ids). Use
  continuations, or Pro batches with a batch continuation, to fan back in.
- Isolate them on a dedicated queue/server with a small `WorkerCount`, and
  keep them away from web tiers that recycle often.

### Multi-tenant context

Pass `tenantId` explicitly as an argument, or capture it as a job parameter
with a client/server filter pair (see [job-filters.md](job-filters.md)).
Never read tenant or user from `HttpContext` inside jobs.

### What *not* to do

- Don't enqueue lambdas that capture large objects or `this` from a
  controller. Use static methods, or instance methods on DI-resolvable
  services.
- Don't store secrets, tokens, or PII in arguments. They are visible in the
  Dashboard and in storage.
- Don't call `.Result` / `.Wait()` inside jobs. Make them `async`.
- Don't create a `BackgroundJobServer` per request, or several servers by
  accident. For example, don't configure in both `Startup` and
  `Global.asax`.
- Don't use `Hangfire.InMemory` in production. Don't use the console log
  provider in production.
- Don't expose the Dashboard without authorization.

## Code review checklist for an existing Hangfire implementation

**Setup**

- [ ] Package versions aligned. The correct SQL client is referenced (1.8).
- [ ] Configuration happens once, before use. There is one source of
      configuration (no `Startup` + `Global.asax` duplication).
- [ ] `SetDataCompatibilityLevel`, `UseSimpleAssemblyNameTypeSerializer`,
      and `UseRecommendedSerializerSettings` match the cluster's oldest
      version and any existing JSON customization.
- [ ] Storage options are intentional (SQL Server schema migration
      strategy; Redis prefix and eviction).
- [ ] Logging is wired (`Hangfire` at `Information`).

**Jobs**

- [ ] Jobs are enqueued via `IBackgroundJobClient` / `IRecurringJobManager`
      (testable), against interfaces.
- [ ] Arguments are ids or small DTOs, with no `ref`/`out` and no secrets.
- [ ] Jobs are idempotent and handle a missing or changed entity.
- [ ] Async jobs take a `CancellationToken` and don't block.
- [ ] The retry policy fits each job (permanent errors aren't retried
      pointlessly; `OnAttemptsExceeded`).
- [ ] No `HttpContext` or request-scoped dependencies in the job graph.

**Recurring jobs**

- [ ] Explicit unique ids. No obsolete implicit-id or optional-parameter
      overloads.
- [ ] CRON is valid. The time zone is explicit where business time
      matters.
- [ ] Overlap considered (`DisableConcurrentExecution`, idempotency).

**Processing and operations**

- [ ] Servers run in an always-on process. All queues have listeners.
      Queue names are lowercase.
- [ ] `WorkerCount` is sized, and the DB pool is sized to match.
- [ ] Graceful shutdown is configured.
- [ ] The Dashboard has authorization, HTTPS, and read-only mode for
      non-admins.
- [ ] Monitoring: Failed count, queue length, server heartbeats.

Use [troubleshooting.md](troubleshooting.md) when one of these checks fails
in a running system.
