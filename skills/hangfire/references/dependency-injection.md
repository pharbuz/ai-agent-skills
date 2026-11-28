# Dependency Injection and Job Activation

Sources: `background-methods/passing-dependencies.html`,
`background-methods/using-ioc-containers.html`,
`getting-started/aspnet-core-applications.html`, plus the 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

## How instance jobs are activated

```csharp
BackgroundJob.Enqueue<EmailSender>(x => x.Send(13, "Hello!"));
```

When a worker runs an instance-method job, it first creates an instance of
`EmailSender` through the current **`JobActivator`**:

| Host | Activator |
|---|---|
| No configuration | `JobActivator` default: `Activator.CreateInstance`, so the type **needs a public parameterless constructor** |
| ASP.NET Core / Generic Host with `services.AddHangfire(...)` | `AspNetCoreJobActivator` (in `Hangfire.NetCore`): resolves from the `IServiceProvider` and creates a scope per job (API-verified type) |
| Third-party container | `GlobalConfiguration.Configuration.UseActivator(new MyActivator(...))` or a package extension like `UseNinjectActivator(kernel)` |

Static method jobs have no activation step. They can only obtain
dependencies through `new`, service location, factories, or singletons. The
docs discourage these because they hurt testability.

## ASP.NET Core: register services normally

```csharp
builder.Services.AddScoped<IEmailSender, SmtpEmailSender>();
builder.Services.AddDbContext<AppDbContext>(...);

// Enqueue by interface; the implementation is resolved when the job runs
client.Enqueue<IEmailSender>(x => x.SendWelcome(userId));
```

Guidance:

- **Enqueue against interfaces** (`Enqueue<IEmailSender>`). The serialized
  job then refers to the interface. The client may reference only the
  contracts, while the server process provides implementations (a pattern
  the docs suggest for separate processes).
- Filters applied as attributes must be on the **interface** (or its
  methods) when the job is enqueued by interface. See
  [job-filters.md](job-filters.md).
- Scoped services (for example `DbContext`) are scoped to a single job
  execution. Don't cache them in singletons.

## Custom `JobActivator` (documented)

```csharp
public class ContainerJobActivator : JobActivator
{
    private readonly IContainer _container;

    public ContainerJobActivator(IContainer container) => _container = container;

    public override object ActivateJob(Type type) => _container.Resolve(type);
}

GlobalConfiguration.Configuration.UseActivator(new ContainerJobActivator(container));
```

For per-job lifetimes, override `BeginScope(JobActivatorContext)` and return
a `JobActivatorScope` subclass (API-verified types; the docs show only
`ActivateJob`). Integration packages for common containers are listed at
<https://www.hangfire.io/extensions.html#ioc-containers>.

## `HttpContext` and request scopes are not available

> ⚠️ Request information is **not** available while a job type is being
> instantiated. Dependencies registered **per HTTP request**
> (`InstancePerHttpRequest` in Autofac, `InRequestScope` in Ninject, ...)
> throw during job activation.

So the **entire dependency graph must be resolvable outside a request**.
Either register those services without request scope, or use a separate
container or child scope that supports a non-request lifetime.

Common fixes:

- Replace `IHttpContextAccessor`-based "current user" or "current tenant"
  services in job code with explicit arguments (`tenantId`, `userId`).
- Pass correlation ids as arguments, or capture them in a client filter as
  job parameters (see [job-filters.md](job-filters.md)).

## Default-constructor pattern (no container)

```csharp
public class EmailSender
{
    private readonly IDbContext _dbContext;
    private readonly IEmailService _emailService;

    public EmailSender() : this(new DbContext(), new EmailService()) { }   // used by default activator

    internal EmailSender(IDbContext dbContext, IEmailService emailService)  // used by tests
    {
        _dbContext = dbContext;
        _emailService = emailService;
    }
}
```

With a container, you can remove the parameterless constructor.

## Filters and DI

`AddHangfire((provider, config) => config.UseFilter(provider.GetRequiredService<T>()))`
registers the filter **globally**, for the lifetime of the app. Any
dependencies it holds must be **Singleton or Transient**, not Scoped
(documented in `dealing-with-exceptions`).
