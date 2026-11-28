// Idempotent, cancellable job with a tailored retry policy.
//
// Validation: compiled against Hangfire.Core 1.8.25 on net10.0 (see
// ../references/documentation-sources.md#validation-status). The persistence
// abstraction is a placeholder for your own data access layer.
//
// Pattern sources: docs "Best Practices" (reentrancy), "Using Cancellation
// Tokens", "Dealing with Exceptions"; AutomaticRetry properties are
// API-verified (DelaysInSeconds, ExceptOn, OnAttemptsExceeded).

using Hangfire;

namespace HangfireExamples;

/// <summary>Job contract enqueued by clients. Keep it small and stable.</summary>
public interface IOrderJobs
{
    // Filters must be on the interface because jobs are enqueued by interface.
    [AutomaticRetry(Attempts = 5, DelaysInSeconds = new[] { 30, 120, 600, 1800, 3600 },
        ExceptOn = new[] { typeof(OrderNotConfirmableException) })]
    [JobDisplayName("Send confirmation for order {0}")]
    Task SendConfirmationAsync(int orderId, CancellationToken cancellationToken);
}

public sealed class OrderNotConfirmableException(string message) : Exception(message);

/// <summary>Your persistence boundary (EF Core, Dapper, ...).</summary>
public interface IOrderStore
{
    Task<OrderSnapshot?> FindAsync(int orderId, CancellationToken cancellationToken);

    /// <summary>
    /// Atomically marks the confirmation as sent if it was not already
    /// (e.g. UPDATE ... WHERE ConfirmationSentAt IS NULL). Returns false when
    /// another execution already did it.
    /// </summary>
    Task<bool> TryMarkConfirmationSentAsync(int orderId, string idempotencyKey, CancellationToken cancellationToken);
}

public sealed record OrderSnapshot(int Id, string CustomerEmail, bool IsCancelled, DateTimeOffset? ConfirmationSentAt);

public interface IEmailGateway
{
    /// <summary>The provider de-duplicates by <paramref name="idempotencyKey"/>.</summary>
    Task SendAsync(string to, string subject, string body, string idempotencyKey, CancellationToken cancellationToken);
}

public sealed class OrderJobs(IOrderStore orders, IEmailGateway email) : IOrderJobs
{
    public async Task SendConfirmationAsync(int orderId, CancellationToken cancellationToken)
    {
        // Arguments are ids: always re-load current data (it may have changed since enqueue).
        var order = await orders.FindAsync(orderId, cancellationToken);
        if (order is null || order.IsCancelled)
        {
            return; // permanent condition: do not throw, nothing to retry
        }

        if (order.ConfirmationSentAt is not null)
        {
            return; // already done by a previous attempt -> reentrant
        }

        // Stable key across retries so the external provider can drop duplicates.
        var idempotencyKey = $"order-confirmation:{orderId}";

        // Transient failures throw -> AutomaticRetry with backoff.
        // Shutdown cancellation throws OperationCanceledException -> Hangfire re-queues.
        await email.SendAsync(order.CustomerEmail, "Order confirmed",
            $"Your order #{orderId} is confirmed.", idempotencyKey, cancellationToken);

        await orders.TryMarkConfirmationSentAsync(orderId, idempotencyKey, cancellationToken);
    }
}

public static class OrderJobsEnqueueing
{
    /// <summary>Enqueue after the business transaction has committed.</summary>
    public static string EnqueueConfirmation(IBackgroundJobClient jobs, int orderId) =>
        // Any token is fine here; Hangfire replaces it at execution time.
        jobs.Enqueue<IOrderJobs>("critical", x => x.SendConfirmationAsync(orderId, CancellationToken.None));
}
