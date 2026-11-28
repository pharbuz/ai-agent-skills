# Hangfire examples

These are copy-and-adapt C# files. All of them target Hangfire 1.8.25 on
.NET 10. Domain interfaces (`IOrderStore`, `IEmailGateway`, ...) are
placeholders for your own code.

| File | Shows | Validation |
|---|---|---|
| [AspNetCoreProgram.cs](AspNetCoreProgram.cs) | Minimal-hosting setup, SQL Server, policy-protected Dashboard, enqueue endpoint, health endpoint, recurring registration | Compiled (web project, with the files below). Not run against SQL Server |
| [WorkerServiceProgram.cs](WorkerServiceProgram.cs) | Dedicated processing process, per-queue servers, shutdown timeout | Compiled (worker project). Not run against SQL Server |
| [IdempotentJob.cs](IdempotentJob.cs) | Reentrant job, idempotency key, cancellation, tailored `AutomaticRetry` | Compiled |
| [RecurringJobsRegistration.cs](RecurringJobsRegistration.cs) | Explicit ids, queue overload, time zone, retired-id cleanup, `TriggerJob` | Compiled and exercised in tests |
| [DashboardAuthorization.cs](DashboardAuthorization.cs) | Role-based `IDashboardAuthorizationFilter`, read-only viewers | Compiled |
| [JobFilters.cs](JobFilters.cs) | Lifecycle logging, failure logging, correlation-id job parameter | Compiled. The correlation round-trip was executed on InMemory |
| [JobCreationTests.cs](JobCreationTests.cs) | xUnit + Moq creation tests, InMemory integration test | Compiled and **executed: all passed** |

Required packages: `Hangfire.Core`, `Hangfire.AspNetCore` (web) or
`Hangfire.NetCore` (worker), `Hangfire.SqlServer`, `Microsoft.Data.SqlClient`,
and an explicit `Newtonsoft.Json` ≥ 13.0.1. Tests also need `Hangfire.InMemory`,
`xunit`, and `Moq`.
