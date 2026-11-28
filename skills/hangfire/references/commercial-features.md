# Open-Source vs. Commercial Features

Sources: `using-batches.html`, `using-redis.html`, `performance-counters.html`,
`throttling.html` (see [documentation-sources.md](documentation-sources.md)).

Hangfire's core is open source (LGPL v3, with commercial licensing
available). Some features ship only in paid package sets that come from
**private NuGet feeds**. Always check which one a feature needs before you
suggest it, and never put feed credentials in source control. Use
`nuget.config` with environment variables or CI secrets.

| Feature | Package | Product | Feed | Reference |
|---|---|---|---|---|
| Client, server, SQL Server storage, Dashboard, retries, filters, recurring jobs, continuations, queues | `Hangfire.Core`, `Hangfire.SqlServer`, `Hangfire.AspNetCore`, `Hangfire.NetCore`, `Hangfire.AspNet` | Open source | nuget.org | most of this skill |
| In-memory storage | `Hangfire.InMemory` | Open source | nuget.org | [storage-redis-and-alternatives.md](storage-redis-and-alternatives.md) |
| Batches, batch continuations, nested batches, batch cancellation | `Hangfire.Pro` | **Hangfire Pro** | Pro feed | [batches.md](batches.md) |
| Redis storage (cluster, Sentinel, ElastiCache Serverless) | `Hangfire.Pro.Redis` | **Hangfire Pro** | Pro feed | [storage-redis-and-alternatives.md](storage-redis-and-alternatives.md) |
| Windows performance counters | `Hangfire.Pro.PerformanceCounters` | **Hangfire Pro** | Pro feed | [logging-and-monitoring.md](logging-and-monitoring.md) |
| Mutexes, semaphores, fixed, sliding, and dynamic windows | `Hangfire.Throttling` | **Hangfire Ace** | **Ace feed** (separate from Pro) | [throttling.md](throttling.md) |

Feed setup instructions are on hangfire.io (not crawled):
<https://www.hangfire.io/pro/downloads.html#configuring-feed> and
<https://www.hangfire.io/ace/downloads.html>.

Agent rules:

- If a project doesn't reference a Pro or Ace package, propose the
  open-source alternative first. Name the commercial option explicitly as
  paid.
- Throttling and batches have **storage restrictions**: SQL Server,
  Pro.Redis, and InMemory only.
- Pro and Ace snippets in this skill were **not compiled**. Check them
  against the installed package's IntelliSense.
