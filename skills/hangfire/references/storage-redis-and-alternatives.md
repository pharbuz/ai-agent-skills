# Redis (Hangfire.Pro.Redis), In-Memory, and Choosing a Storage

Sources: `configuration/using-redis.html`, `index.html`,
`background-processing/throttling.html` (storage support lists), plus the
Hangfire.InMemory 1.0.0 API (see
[documentation-sources.md](documentation-sources.md)).

## Choosing a storage

| Storage | License | Strengths | Watch out for |
|---|---|---|---|
| **Hangfire.SqlServer** | Open source | Default; transactional; good tooling; works with Azure SQL; supported by Pro batches and Ace throttling | Polling-based (mitigated in 1.7+/1.8); DB load at high throughput |
| **Hangfire.Pro.Redis** | **Commercial (Hangfire Pro)** | Much higher throughput: the docs measured over 4× with empty jobs, and `BRPOPLPUSH` keeps fetch latency minimal | Needs correct Redis persistence and eviction settings; cloud defaults are often incompatible |
| **Hangfire.InMemory** | Open source | Zero setup, fast; supported by Pro batches and Ace throttling | Not persistent: everything is lost on restart, and it is single-process only. Use for tests, demos, and dev |
| Community storages (PostgreSQL, MongoDB, MySQL, ...) | Varies | Use what you already run | Not covered by the official docs. Feature support varies (queues, batches, throttling) |

![Background job throughput: Redis RDB and AOF vs SQL Server](../assets/images/storage-compare.png)

The chart (from the docs) compares create and perform rates. Redis with RDB
persistence is fastest, Redis with AOF is next, and SQL Server is the
slowest of the three. The chart shows no absolute numbers.

## Hangfire.Pro.Redis (commercial)

Requires a Hangfire Pro subscription and its private NuGet feed (see
<https://www.hangfire.io/pro/downloads.html#configuring-feed>). The snippets
in this section are **as documented, not compiled**.

```xml
<PackageReference Include="Hangfire.Pro.Redis" Version="3.*" />
```

### Mandatory Redis settings

Redis ≥ 2.6.12. Read Redis Persistence and Administration docs.

```text
# Hangfire expects that non-expired keys are never deleted,
# and expiring keys are never evicted before their expiration time.
maxmemory-policy noeviction
```

> ⚠️ **Azure Cache for Redis** and **AWS ElastiCache** ship with
> *non-compatible* defaults. Set `noeviction` explicitly.

Minimal Redis ACL for Hangfire (default `hangfire:` prefix):

```text
resetkeys ~hangfire:* resetchannels &hangfire:* nocommands +info +ping +echo +select +cluster +time +@read +@write +@set +@sortedset +@list +@hash +@string +@pubsub +@transaction +@scripting
```

### Connecting

```csharp
GlobalConfiguration.Configuration.UseRedisStorage();                     // localhost, defaults
services.AddHangfire(configuration => configuration.UseRedisStorage());   // ASP.NET Core

// StackExchange.Redis configuration string
GlobalConfiguration.Configuration
    .UseRedisStorage("contoso5.redis.cache.windows.net,abortConnect=false,ssl=true,password=...");
```

Read the password from configuration or a secret store. Never hard-code it.

### Redis Cluster

Hangfire uses transactions, so all keys must be in **one hash slot**. Use a
hash-tagged prefix, and list several endpoints for failover:

```csharp
GlobalConfiguration.Configuration.UseRedisStorage(
    "localhost:6379,localhost:6380,localhost:6381",
    new RedisStorageOptions { Prefix = "{hangfire-1}:" });
```

This puts all data on a single master. To use the whole cluster, run
**multiple `JobStorage` instances** with different hash tags on different
masters (check with `CLUSTER NODES` / `CLUSTER KEYSLOT`), and balance
clients across them (round-robin).

### Redis Sentinel (Pro.Redis ≥ 3.1.0)

```csharp
GlobalConfiguration.Configuration.UseRedisStorage(
    "sentinel1:10000,sentinel2:10000,sentinel3:10000,serviceName=mymaster");
```

Connections are re-established automatically on master change.

### AWS ElastiCache Serverless

Requires experimental single-`EVAL` transactions and a hash-tagged prefix:

```csharp
GlobalConfiguration.Configuration.UseRedisStorage("connection_string", new RedisStorageOptions
{
    UseExperimentalTransactions = true,
    Prefix = "{hangfire}:"
});
```

### `RedisStorageOptions`

| Option | Default | Description |
|---|---|---|
| `Prefix` | `hangfire:` | Key prefix. Use a unique prefix per environment on a shared Redis |
| `Database` | `null` | DB number; `null` uses `defaultDatabase` from the connection string |
| `MaxSucceededListLength` | `10000` | Visible succeeded jobs cap |
| `MaxDeletedListLength` | `1000` | Visible deleted jobs cap |
| `InvisibilityTimeout` | 30 min | **Obsolete since 2.4.0** |
| `SubscriptionIntegrityTimeout` | 1 h | **Obsolete since 2.1.3** |
| `UseExperimentalTransactions` | (see above) | For ElastiCache Serverless |

```csharp
var options = new RedisStorageOptions { Prefix = "hangfire:app1:" };
GlobalConfiguration.Configuration.UseRedisStorage("localhost", options);
```

(The docs' "key prefixes" example writes `Prefix = "hangfire:";` with a stray
semicolon, which doesn't compile.)

### Connection-string defaults that Hangfire overrides

| Option | Hangfire default |
|---|---|
| `sslProtocols` | `tls12` |
| `connectTimeout` | `15000` |
| `syncTimeout` | `30000` |
| `responseTimeout` | `300000` |
| `keepAlive` | `60` |
| `allowAdmin` | `true` |
| `tieBreaker` | `String.Empty` |
| `configurationChannel` | `String.Empty` |
| `preferIOCP` | `false` |
| `connectRetry` | `0` (external retries) |
| `abortOnConnectFail` | `true` (external retries) |

## Hangfire.InMemory (open source)

The docs reference it only in storage-support lists (Pro batches and Ace
throttling support "official **Hangfire.InMemory**"). The API below is
**compile-verified**, 1.0.0:

```csharp
builder.Services.AddHangfire(c => c
    .SetDataCompatibilityLevel(CompatibilityLevel.Version_180)
    .UseSimpleAssemblyNameTypeSerializer()
    .UseRecommendedSerializerSettings()
    .UseInMemoryStorage());   // or UseInMemoryStorage(new InMemoryStorageOptions { ... })
```

`InMemoryStorageOptions` properties: `IdType`, `MaxExpirationTime`,
`MaxStateHistoryLength`, `StringComparer`, `CommandTimeout`. Use it for
**integration tests and local development**, never for production data you
can't lose. It doesn't share state across processes.

## Multiple storages in one app

Pass storages explicitly instead of relying on `JobStorage.Current`:

```csharp
var storage1 = new SqlServerStorage("Connection1");
var storage2 = new SqlServerStorage("Connection2");

var client2 = new BackgroundJobClient(storage2);
using var server2 = new BackgroundJobServer(new BackgroundJobServerOptions(), storage2);

app.UseHangfireDashboard("/hangfire1", new DashboardOptions(), storage1);
app.UseHangfireDashboard("/hangfire2", new DashboardOptions(), storage2);
```
