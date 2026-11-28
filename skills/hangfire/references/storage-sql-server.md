# SQL Server Storage (and the deprecated MSMQ extension)

Sources: `configuration/using-sql-server.html`,
`configuration/using-sql-server-with-msmq.html`, upgrade guides, plus the
Hangfire.SqlServer 1.8.25 API (see
[documentation-sources.md](documentation-sources.md)).

SQL Server is the **default** Hangfire storage. Supported engines:
**SQL Server 2008 R2+** (any edition, including LocalDB and Express) and
**Azure SQL**. It does not use stored procedures or triggers, which keeps it
compatible with Azure SQL.

## Packages and the SQL client

```xml
<ItemGroup>
  <PackageReference Include="Hangfire.SqlServer" Version="1.8.*" />
  <PackageReference Include="Microsoft.Data.SqlClient" Version="*" />   <!-- preferred -->
  <!-- or: <PackageReference Include="System.Data.SqlClient" Version="*" /> -->
</ItemGroup>
```

- Hangfire.SqlServer 1.8 has **no** explicit SQL client dependency. You
  must reference one yourself.
- If both are present, `Microsoft.Data.SqlClient` wins. To force a
  provider:

```csharp
GlobalConfiguration.Configuration.UseSqlServerStorage("connection_string", new SqlServerStorageOptions
{
    SqlClientFactory = Microsoft.Data.SqlClient.SqlClientFactory.Instance
    // or System.Data.SqlClient.SqlClientFactory.Instance
});
```

> The docs write `SqlClientFactory = Microsoft.Data.SqlClient.SqlClientFactory`.
> The property type is `DbProviderFactory`, so you must pass the singleton
> `SqlClientFactory.Instance`. The corrected form above is compile-verified.

> ⚠️ `Microsoft.Data.SqlClient` ≥ 4.0 **encrypts by default**. Connection
> errors after an upgrade usually mean you need a trusted server
> certificate, or `TrustServerCertificate=true` (acceptable for dev only).
> The alternative is to stay on `System.Data.SqlClient`.

## Configuration

```csharp
GlobalConfiguration.Configuration
    .UseSqlServerStorage("db_connection")                               // connection string *name* (app/web.config)
    .UseSqlServerStorage(@"Server=.\sqlexpress; Database=Hangfire; Integrated Security=SSPI;");
```

### Hangfire 1.8: options are auto-detected

In 1.8, `SqlServerStorage` queries the current schema version on
initialization and applies the recommended options for that schema. To
avoid the network call at startup:

```csharp
new SqlServerStorageOptions { TryAutoDetectSchemaDependentOptions = false } // default: true
```

1.8 also switched the default fetch method to **sliding invisibility
timeout** (5 minutes).

### Hangfire 1.7: recommended options for new installs

```csharp
GlobalConfiguration.Configuration
    .UseSqlServerStorage("db_connection", new SqlServerStorageOptions
    {
        CommandBatchMaxTimeout = TimeSpan.FromMinutes(5),
        SlidingInvisibilityTimeout = TimeSpan.FromMinutes(5),
        QueuePollInterval = TimeSpan.Zero,
        UseRecommendedIsolationLevel = true,
        DisableGlobalLocks = true // requires Schema 7
    });
```

### `SqlServerStorageOptions` (1.8.25 public properties)

| Option | Notes |
|---|---|
| `PrepareSchemaIfNecessary` | `true`: install/migrate tables at startup |
| `EnableHeavyMigrations` | `false`: heavy schema migrations (6/7, 8/9) only run when this is `true` |
| `SchemaName` | Default `HangFire` |
| `QueuePollInterval` | `TimeSpan.Zero` allowed with `SlidingInvisibilityTimeout` (long-polling-like behavior) |
| `SlidingInvisibilityTimeout` | How long a fetched job stays invisible without a heartbeat (1.8 default 5 min) |
| `CommandBatchMaxTimeout`, `CommandTimeout`, `TransactionTimeout` | Timeouts |
| `UseRecommendedIsolationLevel`, `DisableGlobalLocks` | 1.7-era recommendations (Schema 7 for global locks) |
| `JobExpirationCheckInterval`, `CountersAggregateInterval`, `DeleteExpiredBatchSize`, `InactiveStateExpirationTimeout` | Housekeeping |
| `DashboardJobListLimit` | Cap list sizes in the Dashboard |
| `SqlClientFactory` | Choose the client provider |
| `TryAutoDetectSchemaDependentOptions` | 1.8 auto-detection |
| `UseFineGrainedLocks`, `UseIgnoreDupKeyOption`, `UseTransactionalAcknowledge`, `DisableFetchSemaphores`, `DefaultQueueProvider`, `ImpersonationFunc` | Advanced. API-verified only, behavior not documented |
| `InvisibilityTimeout`, `TransactionIsolationLevel`, `UsePageLocksOnDequeue` | **Obsolete** |

## Schema installation

Tables are created and migrated **automatically** by the `SqlServerStorage`
constructor, using `Install.sql` (shipped in the package's `tools` folder):

![Hangfire SQL Server tables: Counter, Hash, Job, JobParameter, JobQueue, List, Schema, Server, Set, State](../assets/images/sql-schema.png)

To manage the schema yourself (DBA-controlled migrations):

```csharp
GlobalConfiguration.Configuration.UseSqlServerStorage("<conn>", new SqlServerStorageOptions
{
    PrepareSchemaIfNecessary = false
});
```

Then apply `Install.sql` from the package's `tools` folder yourself, using
your migration tooling.

### Least-privilege database user (documented)

```sql
CREATE USER [HangFire] WITH PASSWORD = 'strong_password_for_hangfire'
GO
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE [name] = 'HangFire') EXEC ('CREATE SCHEMA [HangFire]')
GO
ALTER AUTHORIZATION ON SCHEMA::[HangFire] TO [HangFire]
GO
GRANT CREATE TABLE TO [HangFire]
GO
```

This uses a contained database user that can alter only the `HangFire`
schema, and can still apply future migrations. Keep the password in a
secret store, not in source code. Engineering recommendation: use a
dedicated database, or at least a dedicated schema, for Hangfire. Back it up
like any other state that matters to the business.

## Polling and latency

- Classic SQL Server storage **polls** for new jobs.
- 1.7+: with `SlidingInvisibilityTimeout` set, `QueuePollInterval =
  TimeSpan.Zero` is allowed and recommended. 1.8 applies this automatically
  on new schemas.
- If your jobs tolerate some delay, a larger poll interval lowers database
  load.

## Heavy migrations and upgrades

See [migration-and-compatibility.md](migration-and-compatibility.md). In
short: `Schema 6/7` (1.7) and `Schema 8/9` (1.8) are not applied
automatically unless `EnableHeavyMigrations = true`. On busy systems, run
`DefaultInstall.sql` manually in `SINGLE_USER` mode during off-hours.

## MSMQ extension (deprecated)

`Hangfire.SqlServer.Msmq` replaced SQL table queues with transactional MSMQ
queues. The docs say it **"will be deprecated soon"**: SQL Server 1.7+ with
recommended settings achieves long-polling, and MSMQ adds infrastructure,
consistency risks, and DTC complexity. **Do not use it for new work.**

Facts you need for legacy systems:

- Create the queues manually on each host and grant permissions. Default
  queue storage limit is 1,048,576 KB (~2M jobs).
- Configuration (`.UseMsmqQueues(@"FormatName:Direct=OS:localhost\hangfire-{0}", "critical", "default")`)
  goes right after `UseSqlServerStorage`.
- Only **transactional** MSMQ queues are supported. One server cannot mix
  SQL Server queues and MSMQ queues. To migrate, run two servers (an old one
  on `SqlServerStorage` with SQL queues, a new one on MSMQ queues) until the
  SQL queues drain, which you can see in the Dashboard.

To migrate **off** MSMQ, apply the same idea in reverse: run a server on the
MSMQ configuration until its queues drain, while new jobs go to SQL queues.
This is an engineering recommendation derived from the documented
transition.
