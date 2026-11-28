# Documentation Sources, Coverage Manifest, and Errata

This skill is distilled from the official Hangfire documentation at
<https://docs.hangfire.io/en/latest/>. The public API was cross-checked
against the Hangfire 1.8.25 NuGet packages. Use this file to trace any
statement in the skill back to its source page, and to see what could not be
verified.

## Attribution and license

- Source: *Hangfire Documentation*, © Hangfire OÜ / Sergey Odinokov and
  contributors, <https://docs.hangfire.io>. Source repository:
  <https://github.com/HangfireIO/Hangfire.Documentation> (commit `e28fd85`,
  2025-11-18).
- License: the site footer says the documentation is "licensed under the
  CC BY 4.0". The footer link itself points to the CC BY **2.0** deed
  (`creativecommons.org/licenses/by/2.0/`). Both versions require
  attribution. This skill paraphrases and reorganizes the content (changes
  were made), keeps short code fragments, and attributes every page below.
- Images in [`../assets/images/`](../assets/images/) are unmodified copies of
  documentation images from `https://docs.hangfire.io/en/latest/_images/` and
  fall under the same license and attribution.
- Hangfire itself is licensed LGPL v3 (open source) or under commercial terms.
  Hangfire Pro and Hangfire Ace are commercial products. See
  [commercial-features.md](commercial-features.md).

## Research method

1. Breadth-first crawl of `https://docs.hangfire.io/en/latest/`, following
   every internal `*.html` link from the root, `getting-started/index.html`,
   `genindex.html`, and `search.html`, with a 1 request/second delay.
   `robots.txt` and `sitemap.xml` return 404, so no crawl rules or sitemap
   were available.
2. Cloned the Sphinx/RST source repository. Then compared each live page's
   extracted text with its RST source. Every content page matched, and the
   only differences were RST markup and link targets.
3. Found one page in the source tree that is not linked from any navigation
   (`installation.rst`), fetched it from the live site, and added it to the
   inventory.
4. Downloaded every `<img>` that the pages reference, and viewed each one.
5. Captured a headless-Chrome screenshot of every page (1280×6000 viewport).
   The screenshots are kept only in the research cache (see Limitations).
6. Dumped the public API of Hangfire.Core / Hangfire.NetCore /
   Hangfire.AspNetCore / Hangfire.SqlServer 1.8.25 and Hangfire.InMemory
   1.0.0 by reflection. Then compiled the skill's examples against those
   packages (see [Validation status](#validation-status)).

## Page inventory (47 URLs: 45 content pages + 2 generated pages)

Status `200` means the page was fetched and fully read. "Mapped to" names the
reference file(s) that cover its content.

| # | Page (relative to `/en/latest/`) | Status | Mapped to |
|---|---|---|---|
| 1 | `index.html` (also served at `/en/latest/`) | 200 | [architecture-and-installation.md](architecture-and-installation.md) |
| 2 | `installation.html` (orphan, not in the TOC) | 200 | [architecture-and-installation.md](architecture-and-installation.md) |
| 3 | `getting-started/index.html` | 200 | [architecture-and-installation.md](architecture-and-installation.md), [configuration-and-serialization.md](configuration-and-serialization.md) |
| 4 | `getting-started/aspnet-core-applications.html` | 200 | [aspnet-core-integration.md](aspnet-core-integration.md) |
| 5 | `getting-started/aspnet-applications.html` | 200 | [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md) |
| 6 | `configuration/index.html` | 200 | [configuration-and-serialization.md](configuration-and-serialization.md), [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md) |
| 7 | `configuration/using-sql-server.html` | 200 | [storage-sql-server.md](storage-sql-server.md) |
| 8 | `configuration/using-sql-server-with-msmq.html` | 200 | [storage-sql-server.md](storage-sql-server.md) |
| 9 | `configuration/using-redis.html` | 200 | [storage-redis-and-alternatives.md](storage-redis-and-alternatives.md) |
| 10 | `configuration/using-dashboard.html` | 200 | [dashboard-and-security.md](dashboard-and-security.md) |
| 11 | `configuration/configuring-logging.html` | 200 | [logging-and-monitoring.md](logging-and-monitoring.md) |
| 12 | `background-methods/index.html` | 200 | [background-jobs.md](background-jobs.md) |
| 13 | `background-methods/calling-methods-in-background.html` | 200 | [background-jobs.md](background-jobs.md) |
| 14 | `background-methods/calling-methods-with-delay.html` | 200 | [background-jobs.md](background-jobs.md) |
| 15 | `background-methods/performing-recurrent-tasks.html` | 200 | [recurring-jobs.md](recurring-jobs.md) |
| 16 | `background-methods/passing-arguments.html` | 200 | [background-jobs.md](background-jobs.md) |
| 17 | `background-methods/passing-dependencies.html` | 200 | [dependency-injection.md](dependency-injection.md) |
| 18 | `background-methods/using-ioc-containers.html` | 200 | [dependency-injection.md](dependency-injection.md) |
| 19 | `background-methods/using-cancellation-tokens.html` | 200 | [background-processing.md](background-processing.md) |
| 20 | `background-methods/writing-unit-tests.html` | 200 | [testing.md](testing.md) |
| 21 | `background-methods/using-batches.html` | 200 | [batches.md](batches.md) |
| 22 | `background-processing/index.html` | 200 | [background-processing.md](background-processing.md) |
| 23 | `background-processing/processing-background-jobs.html` | 200 | [background-processing.md](background-processing.md) |
| 24 | `background-processing/processing-jobs-in-web-app.html` | 200 | [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md) |
| 25 | `background-processing/processing-jobs-in-console-app.html` | 200 | [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md) |
| 26 | `background-processing/processing-jobs-in-windows-service.html` | 200 | [aspnet-framework-and-other-hosts.md](aspnet-framework-and-other-hosts.md) |
| 27 | `background-processing/dealing-with-exceptions.html` | 200 | [retries-and-error-handling.md](retries-and-error-handling.md) |
| 28 | `background-processing/tracking-progress.html` | 200 | [logging-and-monitoring.md](logging-and-monitoring.md) |
| 29 | `background-processing/configuring-degree-of-parallelism.html` | 200 | [background-processing.md](background-processing.md) |
| 30 | `background-processing/placing-processing-into-another-process.html` | 200 | [background-processing.md](background-processing.md) |
| 31 | `background-processing/running-multiple-server-instances.html` | 200 | [background-processing.md](background-processing.md) |
| 32 | `background-processing/configuring-queues.html` | 200 | [background-processing.md](background-processing.md) |
| 33 | `background-processing/throttling.html` | 200 | [throttling.md](throttling.md) |
| 34 | `best-practices.html` | 200 | [best-practices.md](best-practices.md) |
| 35 | `deployment-to-production/index.html` | 200 | [deployment-and-production.md](deployment-and-production.md) |
| 36 | `deployment-to-production/making-aspnet-app-always-running.html` | 200 | [deployment-and-production.md](deployment-and-production.md) |
| 37 | `deployment-to-production/performance-counters.html` | 200 | [logging-and-monitoring.md](logging-and-monitoring.md), [commercial-features.md](commercial-features.md) |
| 38 | `extensibility/index.html` | 200 | [job-filters.md](job-filters.md) |
| 39 | `extensibility/using-job-filters.html` | 200 | [job-filters.md](job-filters.md) |
| 40 | `tutorials/index.html` | 200 | [best-practices.md](best-practices.md) |
| 41 | `tutorials/send-email.html` | 200 | [best-practices.md](best-practices.md), [job-filters.md](job-filters.md), [retries-and-error-handling.md](retries-and-error-handling.md) |
| 42 | `tutorials/highlight.html` | 200 | [best-practices.md](best-practices.md), [logging-and-monitoring.md](logging-and-monitoring.md) |
| 43 | `upgrade-guides/index.html` | 200 | [migration-and-compatibility.md](migration-and-compatibility.md) |
| 44 | `upgrade-guides/upgrading-to-hangfire-1.7.html` | 200 | [migration-and-compatibility.md](migration-and-compatibility.md) |
| 45 | `upgrade-guides/upgrading-to-hangfire-1.8.html` | 200 | [migration-and-compatibility.md](migration-and-compatibility.md) |
| 46 | `genindex.html` (Sphinx generated, empty index) | 200 | — (no content) |
| 47 | `search.html` (Sphinx generated search page) | 200 | — (no content) |

Totals: 47 URLs discovered, 47 fetched, 0 failed. 45 content pages were
analyzed, and every one is mapped to at least one reference file.

### Links to pages that do not exist (documentation errors, not crawl failures)

- `getting-started/index.rst` has a `:doc:` link to `/storages/index`. No such
  page exists.
- `background-methods/calling-methods-in-background.rst` links to the
  `../quick-start` document. No such page exists.

### Out of scope (linked, not crawled)

The pages link to 111 external URLs, including hangfire.io product pages, the
private NuGet feeds for Pro/Ace, Microsoft docs, Redis docs, StackExchange.Redis
docs, and blog posts. They are outside `docs.hangfire.io/en/latest/`, so they
were not crawled. The skill relies only on what the documentation pages state
about them.

## Image inventory (31 images downloaded, 0 failed)

| Image | Used on | Included in skill | Technical content |
|---|---|---|---|
| `hangfire-workflow.png` | index | ✅ | Client → Storage → Server flow: 1 create, 2 return, 3 fetch, 4 perform |
| `first-job.png` | getting-started (both) | ✅ | Dashboard job details: states Created→Enqueued→Processing→Succeeded, latency/duration, captured `CurrentCulture`/`CurrentUICulture` parameters, auto-expiry notice |
| `failed-job.png` | dealing-with-exceptions | ✅ | Failed jobs page with "Requeue jobs" / "Delete selected" and exception details |
| `debug-output.png` | getting-started/aspnet-applications | ✅ | VS Output window showing job output |
| `sql-schema.png` | using-sql-server | ✅ | SQL Server tables: `HangFire.Counter`, `Hash`, `Job`, `JobParameter`, `JobQueue`, `List`, `Schema`, `Server`, `Set`, `State` |
| `storage-compare.png` | using-redis | ✅ | Throughput bar chart: Redis RDB > Redis AOF >> SQL Server (no axis values) |
| `fixed-window.png` | throttling | ✅ | Fixed window: jobs 1–4 in interval 1, 5–8 in interval 2, 9 throttled |
| `sliding-window.png` | throttling | ✅ | Sliding window with 3 buckets: job 5 throttled, 6–9 delayed to next bucket |
| `iis-pool-setting.png` | always-running | ✅ | App pool: Start Mode = AlwaysRunning, Idle Time-out = 0 (see errata) |
| `iis-advanced-settings.png` | always-running | ✅ | IIS app "Advanced Settings" menu |
| `iis-preload-enabled.png` | always-running | ✅ | Preload Enabled = True |
| `always-on.png` | always-running | ✅ | Azure "Always On" switch |
| `perfmon.png` | performance-counters | ✅ | Performance Monitor with Hangfire counters |
| `add-owin-startup.png` | using-dashboard | ✅ | VS "Add OWIN Startup Class" dialog |
| `add-installer.png` | windows-service | ✅ | VS "Add Installer" context menu |
| `package-manager.png` | installation (orphan) | ✅ | NuGet Package Manager search for Hangfire |
| `newproj.png`, `addcontrollername.png`, `addview.png`, `solutionafterview.png` | tutorials/highlight | ❌ | Visual Studio 2012 scaffolding steps. No Hangfire-specific information |
| `smcodeprof.png`, `mdcodeprof.png`, `lgcodeprof.png`, `jobprof.png` | tutorials/highlight | ❌ | MiniProfiler timings: synchronous service call vs. "Job enqueue" step (the text says ~2s vs 6ms) |
| `_static/logo.svg`, `_static/pluralsight.png`, `_static/udemy.png` | theme | ❌ | Branding and course advertisements |
| 4 × `www.hangfire.io/shields/nuget/...svg` | upgrade 1.7 | ❌ | Live NuGet version badges (dynamic) |

## Page screenshots

47 full-width screenshots (one per URL, 1280×6000 viewport) were captured with
headless Chrome. Together they are about 21 MB. They were reviewed to check
the rendered layout (admonitions, tables, and highlighted lines), but they are
**not** shipped in the skill: they repeat the text already captured and would
make the skill much larger. Pages longer than 6000 px (`throttling`,
`tutorials/highlight`, `tutorials/send-email`) are cut off at the bottom of
the screenshot. Their full text was still read from the HTML and RST.

## Documentation errata found during validation

Each item was found by reading the docs or by compiling against Hangfire
1.8.25. The skill uses the corrected form.

1. **Invalid CRON example.** `performing-recurrent-tasks` shows
   `"0 12 * */2"`. That has four fields, but Hangfire expects 5 (or 6, with
   seconds). In 1.8.25, `AddOrUpdate` throws for it (verified at runtime).
2. **`RecurringJob.Trigger` is obsolete in 1.8.** Use
   `RecurringJob.TriggerJob(id)`, which returns the created job id.
3. **`DashboardOptions.AuthorizationFilters` no longer exists** in 1.8.25. It
   appears in the always-running OWIN sample. Use
   `DashboardOptions.Authorization`.
4. **`IApplicationBuilder.UseHangfireServer` is obsolete** in
   Hangfire.AspNetCore 1.8. Several pages still show it. In ASP.NET Core, use
   `services.AddHangfireServer(...)` instead. The OWIN `IAppBuilder` overloads
   are a separate API.
5. **`BackgroundJob.ContinueWith` is obsolete.** Use `ContinueJobWith`.
6. **Redis key-prefix sample does not compile.** It has a stray semicolon:
   `Prefix = "hangfire:";`.
7. **Unit-test sample compares a boxed argument with `==`.** The expression
   `job.Args[0] == comment.Id` compares an `object` with an `int`, so it is a
   reference comparison and never true for value types. Use
   `Equals(job.Args[0], comment.Id)` or compare after casting (see
   [testing.md](testing.md)).
8. **Global filter registration sample is incomplete.** In
   `dealing-with-exceptions`, the
   `services.AddHangfire((provider, configuration) => ...)` snippet is
   missing `);`. It also assumes that `AutomaticRetryAttribute` has been
   registered in DI.
9. **Inconsistent `SemaphoreOptions` constructor parameter names**
   (`limit:` vs `maxCount:`) in the throttling page. Hangfire.Throttling is
   distributed on a private feed and could not be checked. Treat both forms
   as unverified.
10. **IIS screenshot contradicts the text.** For ASP.NET Core on IIS, the text
    says to set the pool to ".NET CLR Version v4.0.30319" because "No Managed
    Code" prevents preload, but `iis-pool-setting.png` shows "No Managed
    Code".
11. **Interface method with a body.** The job-filter sample declares
    `void Send() { }` inside an interface. That is a typo: interface members
    in that sample should have no body.
12. **Default worker count is capped.** The parallelism page says the default
    `WorkerCount` is `Environment.ProcessorCount * 5`. In Hangfire.Core
    1.8.25 a new `BackgroundJobServerOptions` returns
    `Math.Min(ProcessorCount * 5, 20)`. This was measured at runtime: 20 on a
    10-core machine. The docs' own startup log also shows `Worker count: 20`.
13. **`SqlClientFactory` sample does not compile.** It assigns a type name
    (`SqlClientFactory = Microsoft.Data.SqlClient.SqlClientFactory`) and sets
    the same property twice in one initializer. Use
    `Microsoft.Data.SqlClient.SqlClientFactory.Instance`.
14. **Transitive Newtonsoft.Json advisory.** Hangfire.Core 1.8.25 resolves
    `Newtonsoft.Json` 11.0.1 unless something else raises it. NuGet audit
    reports a high-severity advisory for that version (GHSA-5crp-9r3c-p9vr).
    Reference `Newtonsoft.Json` ≥ 13.0.1 explicitly. This is not in the docs;
    it was found while building the examples.
15. **Legacy hosting model.** The ASP.NET Core getting-started page uses
    `Startup`, `IHostingEnvironment`, and `UseMvc`. The skill shows the
    equivalent minimal-hosting (`WebApplication`) setup and labels it as an
    engineering translation.

## Validation status

- Compiler-confirmed: the obsolete members (CS0618: `RecurringJob.Trigger`,
  `BackgroundJob.ContinueWith`, `IApplicationBuilder.UseHangfireServer`, the
  implicit-id `AddOrUpdate`), the missing `DashboardOptions.AuthorizationFilters`
  (CS0117), and the `SqlClientFactory` type-name assignment (CS0119).
- Runtime-confirmed with Hangfire.InMemory (11 xUnit tests, all passed): the
  example tests; `RecurringJobOptions.TimeZone` defaults to UTC; server
  defaults (`SchedulePollingInterval` 15 s, `CancellationCheckInterval` 5 s,
  `Queues = {"default"}`, `WorkerCount = Math.Min(ProcessorCount*5, 20)`,
  10 retry attempts); `AddHangfire` registers `JobStorage`,
  `IBackgroundJobClient`, and `IRecurringJobManager`; continuations
  (including `OnlyOnDeletedState`); explicit-queue enqueue; job-parameter
  round-trip via a filter; `TriggerJob`; `RemoveIfExists` on a missing id;
  `GlobalJobFilters.Filters.Remove<AutomaticRetryAttribute>()`; rejection of a
  4-field CRON.
- C# examples under [`../examples/`](../examples/) and the main snippets in
  `SKILL.md` were compiled against Hangfire.Core/AspNetCore/NetCore/SqlServer
  1.8.25 and Hangfire.InMemory 1.0.0 on .NET 10. Each file header records the
  exact validation status.
- **Not compiled:** snippets for Hangfire.Pro (batches, Redis, performance
  counters), Hangfire.Ace (throttling), Hangfire.AspNet (OWIN/`Global.asax`),
  and Hangfire.SqlServer.Msmq. These packages are commercial,
  .NET Framework-only, or not restorable on this machine. These snippets are
  reproduced as documented and marked "as documented, not compiled".

## Limitations

- The official docs cover Hangfire up to 1.8. Some 1.8 features are present
  in the public API but absent from the docs: `JobContinuationOptions`,
  `MisfireHandlingMode`, `MapHangfireDashboardWithAuthorizationPolicy`,
  `IDashboardAsyncAuthorizationFilter`, `LatencyTimeoutAttribute`,
  `JobDisplayNameAttribute`, the `AddHangfire((provider, config) => ...)`
  overload, Hangfire.InMemory, and `DisableConcurrentExecutionAttribute`
  outside the throttling page. The skill tags these as
  **API-verified (not in docs)**. Their names and signatures come from
  reflection, but their behavior is described only as far as the member names
  and signatures imply.
- The research cache (raw HTML, extracted text, RST clone, screenshots, API
  dump) lives in the repository's git-ignored `scraped/hangfire/` directory.
  It is not part of the skill.
