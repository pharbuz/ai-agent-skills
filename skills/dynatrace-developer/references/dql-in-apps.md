# Querying Grail with DQL in apps

How to run DQL from a Dynatrace app: the `useDql` hook, the lower-level query client, result shapes, timeframes and segments, common queries, chart preparation, error handling, cost control, and forecasting.

## Contents

- Basics: [Choose the API](#choose-the-api), [Scopes](#scopes), [useDql](#usedql), [Caching, refetching, and cancelling](#caching-refetching-and-cancelling)
- Requests: [Parameters and limits](#request-parameters-and-limits), [Truncated and partial results](#detect-truncated-and-partial-results), [Timeframes and segments](#timeframes-and-segments), [Build queries safely](#build-queries-safely)
- Results: [Result shapes](#result-shapes), [Charts and tables](#results-to-charts-and-tables)
- [DQL for common app queries](#dql-for-common-app-queries)
- Operation: [Query client lifecycle](#query-client-lifecycle), [Errors](#errors), [Performance and cost](#performance-and-cost)
- [Forecasting and analyzers](#forecasting-and-analyzers)

## Choose the API

| Need | Use |
| --- | --- |
| Query from a React component | `useDql` from `@dynatrace-sdk/react-hooks` |
| Shared defaults for a subtree | `DqlQueryParamsProvider` from `@dynatrace-sdk/react-hooks` |
| Field-name suggestions for a filter or field picker | `useGrailFields` from `@dynatrace-sdk/react-hooks` |
| Query from an app function, workflow action, or non-React code | `queryExecutionClient` from `@dynatrace-sdk/client-query` |
| Validate, parse, or autocomplete DQL | `queryAssistanceClient` from `@dynatrace-sdk/client-query` |
| Forecast or run another analyzer | `useAnalyzer`, or `analyzersClient` from `@dynatrace-sdk/client-davis-analyzers` |

`useGrailFields({ autocompleteQueryOptions: { query: 'fetch logs | fields ' }, dssQueryOptions: { query: 'fieldsSnapshot logs' } })` merges autocomplete and field-snapshot results; the trailing space in the first query is required. `useDqlQuery` is Deprecated; use `useDql`. Full signatures: [sdk-api/react-hooks.md](sdk-api/react-hooks.md), [sdk-api/client-query.md](sdk-api/client-query.md).

## Scopes

Every query needs `storage:buckets:read` **plus** the scope of each table it reads. Declare them in `app.config.json`; the user's own IAM policies must also grant them. The app never sees more than the user may read.

| Data | Scope |
| --- | --- |
| `fetch logs` | `storage:logs:read` |
| `timeseries` | `storage:metrics:read` |
| `fetch spans` | `storage:spans:read` |
| `fetch events`, `dt.davis.problems`, `dt.davis.events` | `storage:events:read` |
| `fetch bizevents` | `storage:bizevents:read` |
| `fetch security.events`, `dt.system.events` | `storage:security.events:read`, `storage:system:read` |
| `smartscapeNodes`, `traverse` | `storage:smartscape:read` |
| `fetch dt.entity.*`, `entityName()` | `storage:entities:read` |
| `load "/lookups/..."`; fields masked by a fieldset | `storage:files:read`; `storage:fieldsets:read` |
| Filter segments (selector, list) | `storage:filter-segments:read` |

Without permission on some buckets a query can succeed with fewer records, so an empty result is not proof that no data exists.

## useDql

`useDql<T>(query: string | DqlQueryParams, options?: UseDqlOptions<T>): UseDqlResult<T>`

`DqlQueryParams` is the flat request (`query`, `maxResultRecords`, ...) plus `enrich` and `dtClientContext`. There is no `body` wrapper, unlike the client.

```tsx
// ui/app/pages/ErrorLogs.tsx
// scopes: storage:logs:read, storage:buckets:read
import { useDql } from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { convertToColumns, DataTable } from '@dynatrace/strato-components/tables';
import { Paragraph } from '@dynatrace/strato-components/typography';
import React, { useMemo } from 'react';

const QUERY = `fetch logs, from: now() - 2h
| filter loglevel == "ERROR"
| fields timestamp, loglevel, content
| sort timestamp desc
| limit 200`;

export const ErrorLogs = () => {
  const { data, error, isFetching, forceRefetch, cancel } = useDql({ query: QUERY, maxResultRecords: 200 });
  const columns = useMemo(() => convertToColumns(data?.types ?? []), [data?.types]);

  return (
    <>
      {error && <Paragraph>Could not load logs: {error.message}</Paragraph>}
      <Button onClick={() => (isFetching ? cancel() : void forceRefetch())}>
        {isFetching ? 'Cancel' : 'Refresh'}
      </Button>
      <DataTable data={data?.records ?? []} columns={columns} loading={isFetching} />
    </>
  );
};
```

### Options

| Option | Default | Meaning |
| --- | --- | --- |
| `enabled` | `true` | `false` prevents automatic execution; run it with `refetch()` |
| `staleTime` | `60000` ms | How long a cached result counts as fresh |
| `refetchInterval` | off | Re-run on an interval, in ms |
| `pollRate` | `1000` ms | Poll interval for a running query |
| `runInBackground` | `false` | When `false`, an in-flight query is cancelled when the browser tab is hidden. The hook can then have no `data`, no `error`, and `isLoading: false`: don't show that as an empty result |
| `placeholderData` | none | Result to show until the first real one arrives |

`autoFetch` and `autoFetchOnUpdate` are options of the **other** hooks, not of `useDql`.

### Result

| Field | Meaning |
| --- | --- |
| `data` | `{ records, types, metadata }`; `undefined` until the first result |
| `isPending` | No data yet, including when `enabled: false` |
| `isLoading` | First load is running; use this instead of `isPending` for disabled queries |
| `isFetching` | Any execution is running, including a background refresh |
| `isError`, `error`, `isLoadingError`, `isRefetchError` | A failed refresh keeps the old `data`, so check `isRefetchError` separately |
| `state` | `NOT_STARTED`, `RUNNING`, `SUCCEEDED`, `RESULT_GONE`, `CANCELLED`, `FAILED` |
| `progress` | 0-100, for a progress bar |
| `refetch`, `forceRefetch`, `cancel` | See the next section |

Type the records with the generic, and allow `null`: `useDql<{ status: string | null; count: string }>(...)`. The generic is an assertion, not validation; see [Result shapes](#result-shapes) for what actually arrives.

## Caching, refetching, and cancelling

`useDql` uses TanStack Query internally. It brings its own client, so no `QueryClientProvider` is needed. The cache key is the full set of parameters, so identical calls in different components share one execution.

- A changed parameter runs a new query, and `data` is `undefined` until it arrives. Pass the previous result as `placeholderData` to avoid flicker.
- `refetch()` returns the cached result while it is still fresh. `forceRefetch()` ignores `staleTime`; use it for a Refresh button.
- **Remounting with a stale cache entry does not refetch.** Defaults are `refetchOnMount: false`, no refetch on focus, and no refetch on reconnect. The stale-while-revalidate guide describes background revalidation on navigation, but version 1.15.4 does not do this. To revalidate, set `refetchInterval`, or refetch once on mount through a ref: `const refresh = useRef(refetch); useEffect(() => void refresh.current(), []);`.
- **Never use `refetch` or `forceRefetch` as an effect dependency.** Their identity changes with the query state, so the effect runs a new Grail query each time the data becomes stale.
- Unmounting, changing parameters, `cancel()`, and closing the page all cancel the query on the server. HTTP 429 is retried automatically, honouring `retryAfterSeconds`, until it succeeds or is aborted. Other errors are not retried.

## Request parameters and limits

These apply to `useDql`, `DqlQueryParamsProvider`, and `queryExecute`.

| Parameter | Default | Notes |
| --- | --- | --- |
| `maxResultRecords` | 1000 | Applies even if the DQL has a larger `limit`; raise both together |
| `maxResultBytes` | none | Soft limit on the result size |
| `defaultScanLimitGbytes` | 500 for `fetch` | `-1` is unlimited; `scanLimitGBytes:` in the query overrides it |
| `defaultSamplingRatio` | none | Normalised to a power of 10, at most 100000 |
| `fetchTimeoutSeconds` | none | Soft limit; the result may be partial |
| `requestTimeoutMilliseconds` | 1000 in `useDql` | Long-poll time of one HTTP call, not a query timeout |
| `defaultTimeframeStart`, `defaultTimeframeEnd` | last 2 hours | Set **both**, otherwise they are ignored |
| `timezone`, `locale` | UTC | Affect alignment and formatting functions |
| `filterSegments` | none | `{ id, variables?: { name, values }[] }[]`, combined with AND |
| `enablePreview` | `false` | `useDql` exposes partial `data` while `state` is `RUNNING` |
| `includeTypes` | `true` | Keep it on; the converters need `types` |
| `enrich: 'metric-metadata'` | off | Adds `metadata.metrics` with units and display names |

## Detect truncated and partial results

A truncated query still succeeds, and totals or charts built from it are wrong. Show every entry of `data.metadata.grail.notifications` (`{ severity, notificationType, message }`) whose `severity` is `WARN` or `ERROR`. `LIMIT_ADDED` means that Grail added a limit of its own: treat it as truncation when the result has as many records as that limit, not for a single-record `summarize`. When `metadata.grail.sampled` is `true`, label the values as estimates.

Other useful `metadata.grail` fields: `scannedBytes`, `scannedRecords`, `executionTimeMilliseconds`, `analysisTimeframe`, `canonicalQuery`, `queryId`. An explicit `| limit N` that is reached is not a warning, so compare `records.length` with `N`, or request `N + 1`.

## Timeframes and segments

- A timeframe inside the query (`from:`, `to:`) wins over `defaultTimeframeStart` and `defaultTimeframeEnd`. Leave it out when a `TimeframeSelector` controls the view.
- `absoluteDate` is fixed when the user picks the timeframe. With `refetchInterval`, "last 2 hours" therefore does not slide. Use an in-query `from: now() - 2h` for live views, or recompute with `parseTimeAsTimeValue` from `@dynatrace-sdk/units`.

```tsx
// ui/app/pages/Overview.tsx
// scopes: storage:logs:read, storage:buckets:read, storage:filter-segments:read
import { DqlQueryParamsProvider, useDql } from '@dynatrace-sdk/react-hooks';
import { convertQueryResultToTimeseries, TimeseriesChart } from '@dynatrace/strato-components/charts';
import type { Timeframe } from '@dynatrace/strato-components/core';
import { SegmentSelector, TimeframeSelector, useSegments } from '@dynatrace/strato-components/filters';
import React, { useState } from 'react';

const LogVolume = () => {
  // Inherits the timeframe and segments from the provider.
  const { data, isLoading } = useDql('fetch logs | makeTimeseries count = count(default: 0), by: { loglevel }');
  return <TimeseriesChart data={data ? convertQueryResultToTimeseries(data) : []} loading={isLoading} />;
};

export const Overview = () => {
  const { segments } = useSegments();
  const [timeframe, setTimeframe] = useState<Timeframe | null>(null);

  return (
    <>
      <SegmentSelector />
      <TimeframeSelector value={timeframe} onChange={setTimeframe} />
      <DqlQueryParamsProvider
        filterSegments={segments}
        defaultTimeframeStart={timeframe?.from.absoluteDate}
        defaultTimeframeEnd={timeframe?.to.absoluteDate}
      >
        <LogVolume />
      </DqlQueryParamsProvider>
    </>
  );
};
```

## Build queries safely

DQL has no bind parameters in the query API. User input interpolated into a query can change its meaning, so escape it.

- String values: `escapeDqlStringLiteral(value)` returns a quoted, escaped literal. Use it in the UI. In app functions, use the small helper in [permissions-and-security.md](permissions-and-security.md#dql-injection), so that the function does not bundle the component library.
- Field names: `escapeDqlIdentifier(name)` adds backticks when needed.
- Filter bars: `convertFilterFieldTreeToDql(tree, { keyMap })` returns a `| filter ...` fragment or an empty string. See [filters.md](filters.md).
- Numbers, limits, sort directions, and table names: validate against an allowlist or with `Number.isInteger`. Never pass raw text through.

```ts
// ui/app/queries/logs.ts
import { escapeDqlStringLiteral } from '@dynatrace/strato-components/filters';

export function logsQuery(input: { hostName: string; levels: string[]; limit: number }): string {
  if (!Number.isInteger(input.limit) || input.limit < 1) throw new RangeError('Invalid limit');
  const levels = input.levels.map(escapeDqlStringLiteral).join(', ');

  return [
    'fetch logs',
    `| filter host.name == ${escapeDqlStringLiteral(input.hostName)}`,
    ...(input.levels.length > 0 ? [`| filter in(loglevel, ${levels})`] : []),
    '| sort timestamp desc',
    `| limit ${input.limit}`,
  ].join('\n');
}
```

Do not use `~` or `matchesValue` for exact matches on user input, because `*` is a wildcard there.

## Result shapes

| DQL type | Value in `records` | Handling |
| --- | --- | --- |
| `long` | **string**, e.g. `"42"` | `Number(v)`; `BigInt(v)` above 2^53 |
| `double`, `boolean` | `number`, `boolean` | |
| `string`, `uid`, `ip_address`, `smartscape_id`, `binary` | string | |
| `timestamp` | ISO string, up to 9 fractional digits | `new Date(v)` drops precision below ms |
| `duration`, and `interval` of a timeseries | string of **nanoseconds**, `"60000000000"` = 1 min | `Number(v) / 1e6` gives ms |
| `timeframe` | `{ start, end }` with ISO strings | Column of `timeseries` and `makeTimeseries` |
| `geo_point` | `{ latitude, longitude }` | |
| `array`, `record` | array, nested object | Empty array slots are `null` |
| missing field | `null` or absent | Always guard |

- `count()` returns a `long`, therefore a string. `"9" > "10"` is `true`, so convert before you compare, sort, or sum.
- `types` is an array of `{ indexRange, mappings }`. A field with different types across records creates several entries. **`Date` conversion differs by API.** `useDql` leaves every value as a string. `queryExecutionClient` converts `start` and `end` in timeframes to `Date`, but leaves `timestamp` as a string. Build a client with `new QueryExecutionClient(httpClient, { transformDates: false })` when you need the same shapes.

## Results to charts and tables

| Helper | Import from | Use for |
| --- | --- | --- |
| `convertQueryResultToTimeseries(data)` | `@dynatrace/strato-components/charts` | Whole result to `Timeseries[]`; uses metric metadata when present |
| `convertToTimeseries(records, types, hiddenFieldIds?, metadata?)` | same | When you filter records first |
| `convertToTimeseriesBand(record, types[0])` | same | Forecast or min/max bands |
| `convertToColumns(types)` | `@dynatrace/strato-components/tables` | `DataTable` columns; wrap in `useMemo` |

Time series converters need `timeseries` or `makeTimeseries` output (an array, `timeframe`, and `interval`). For metrics pass `enrich: 'metric-metadata'`, so the chart shows units and display names. Chart props: [charts.md](charts.md); columns: [tables.md](tables.md).

`HistogramChart` needs bins, so bucket the values with `range()` in DQL and map them:

```ts
// ui/app/queries/amount-histogram.ts
// scopes: storage:bizevents:read, storage:buckets:read
import type { HistogramSeries } from '@dynatrace/strato-components/charts';

export const AMOUNT_QUERY = `fetch bizevents
| filter isNotNull(amount)
| summarize count = count(), by: { product, range = range(amount, 100) }`;

type Edge = number | string;
export type AmountRow = { product: string | null; range: { start: Edge; end: Edge }; count: string };

/** Call with the records of useDql<AmountRow>(AMOUNT_QUERY), inside useMemo. */
export function toHistogram(rows: AmountRow[]): HistogramSeries[] {
  const byName = new Map<string, HistogramSeries['bins']>();
  for (const { product, range, count } of rows) {
    const name = product ?? 'unknown';
    const bin = { from: Number(range.start), to: Number(range.end), value: Number(count) };
    byName.set(name, [...(byName.get(name) ?? []), bin]);
  }
  return [...byName].map(([name, bins]) => ({ name, bins: bins.sort((a, b) => a.from - b.from) }));
}
```

The result has `start` and `end`; the chart bin has `from` and `to`. The histogram guide mixes the two names in its prose.

To mark events on a time series, query them with their start and end time and render them as `TimeseriesChart.Annotations` tracks and markers; see [charts.md](charts.md).

## DQL for common app queries

Rules that prevent most mistakes: strings use double quotes, equality is `==`, grouping is `by: { a, b }`, comments are `//`, unusual field names need backticks, and comparisons with `null` never match (use `isNull` and `isNotNull`). For anything beyond this section use the `dynatrace-dql` skill if it is available, and check the syntax with `queryVerify`.

Logs, as records and as chart series (two queries):

```dql
fetch logs, from: now() - 2h
| filter loglevel == "ERROR" and contains(content, "timeout")
| fields timestamp, host.name, content
| sort timestamp desc
| limit 100

// second query
fetch logs
| makeTimeseries count = count(default: 0), by: { loglevel }, interval: 5m
```

No single field names the service of a log record in every environment. Candidates are `service.name`, `dt.smartscape.service`, and `dt.entity.service`; which one is filled depends on how the logs are ingested. Check a few records first, and keep the field name in one constant.

To group similar messages, replace the variable parts with `replacePattern(value, dplPattern, replacement)`. The pattern is Dynatrace Pattern Language, not a regular expression, so test it on real data (these patterns were not run):

```dql
fetch logs
| filter loglevel == "ERROR"
| fieldsAdd message = replacePattern(content, "[0-9a-fA-F]{8} '-' [0-9a-fA-F]{4} '-' [0-9a-fA-F]{4} '-' [0-9a-fA-F]{4} '-' [0-9a-fA-F]{12}", "<uuid>")
| fieldsAdd message = replacePattern(message, "[0-9]+", "<num>")
| summarize count = count(), first_seen = min(timestamp), last_seen = max(timestamp), example = takeAny(content), by: { message }
| sort count desc
| limit 20
```

Metrics, as series, as a top list, and for one host (three queries). `percentile(dt.service.request.response_time, 99)` works directly; percentiles of most other metrics need `rollup:`.

```dql
timeseries usage = avg(dt.host.cpu.usage), by: { dt.smartscape.host }, from: now() - 24h, interval: 1h
| fieldsAdd host_name = getNodeName(dt.smartscape.host)

// second query: scalar returns one value per host instead of an array
timeseries usage = avg(dt.host.cpu.usage, scalar: true), by: { dt.smartscape.host }
| fieldsAdd host_name = getNodeName(dt.smartscape.host)
| sort usage desc
| limit 10

// third query: one host; the filter belongs to the timeseries command
timeseries usage = avg(dt.host.cpu.usage), filter: { dt.smartscape.host == toSmartscapeId("HOST-0000000000000001") }
```

Several metrics per host in one query. `union: true` keeps hosts that lack one of the metrics:

```dql
timeseries { cpu = avg(dt.host.cpu.usage, scalar: true), memory = avg(dt.host.memory.usage, scalar: true) },
  by: { dt.smartscape.host }, union: true
| fieldsAdd host_name = getNodeName(dt.smartscape.host)
```

`getNodeName` also needs `storage:smartscape:read`. Convert IDs with `toString()` before you chart the result, because `convertToTimeseries` drops `smartscape_id` fields.

Spans, per endpoint. `duration` is in nanoseconds, so this returns milliseconds:

```dql
fetch spans, from: now() - 1h
| filter request.is_root_span == true
| summarize requests = count(),
    failures = countIf(request.is_failed == true),
    p95_ms = percentile(duration, 95) / 1000000,
    by: { dt.entity.service, http.route }
| fieldsAdd service_name = entityName(dt.entity.service)
| sort requests desc
| limit 50
```

Problems are stored as update records, so keep only the newest one before you filter by status. Valid status values are `ACTIVE` and `CLOSED`, not `OPEN`.

```dql
fetch dt.davis.problems, from: now() - 24h
| dedup event.id, sort: { timestamp desc }
| filter event.status == "ACTIVE" and dt.davis.is_duplicate == false
| fields display_id, event.name, event.category, event.start, affected_entity_ids
| sort event.start desc
```

Other data objects follow the same pattern:

- Davis events: `fetch dt.davis.events, from: now() - 7d | filter event.kind == "DAVIS_EVENT" | makeTimeseries count = count(default: 0), by: { event.type }`
- Business events: `fetch bizevents | filter event.type == "com.example.checkout" | summarize orders = count(), revenue = sum(amount), by: { product }`
- Entities: `smartscapeNodes HOST | fields id, name | sort name asc | limit 200`. Use Smartscape for new queries. The classic view `fetch dt.entity.host | fields id, entity.name` still works.

Compare a Smartscape ID with `id == toSmartscapeId("HOST-0123456789ABCDEF")`, not with a plain string. To enrich records from a [lookup table](storage-and-state.md#lookup-tables-in-grail), use `fetch logs | lookup [load "/lookups/my-app/error-codes"], sourceField: error.code, lookupField: code`.

## Query client lifecycle

Queries are asynchronous: `queryExecute` starts one and may return the result at once; otherwise poll with the `requestToken`.

- The final result is kept for about one minute, so poll more often than that. Only the user who started a query can poll or cancel it.
- `queryCancel` returns the result if the query had already finished; otherwise it returns nothing.
- Pass `enrich` to `queryPoll` as well as to `queryExecute`. In app functions, keep the total time below the function timeout; see [app-functions.md](app-functions.md).

```ts
// api/count-errors.function.ts
// scopes: storage:logs:read, storage:buckets:read
import { queryExecutionClient, type QueryResult } from '@dynatrace-sdk/client-query';

async function runDql(query: string, timeoutMs = 60_000): Promise<QueryResult> {
  const deadline = Date.now() + timeoutMs;
  const started = await queryExecutionClient.queryExecute({
    body: { query, requestTimeoutMilliseconds: 5_000, maxResultRecords: 1_000 },
  });
  const { requestToken } = started;
  let { state, result } = started;

  while (requestToken && (state === 'RUNNING' || state === 'NOT_STARTED')) {
    if (Date.now() > deadline) {
      await queryExecutionClient.queryCancel({ requestToken });
      throw new Error(`DQL query exceeded ${timeoutMs} ms`);
    }
    // Long polling: the call waits up to 5 s for the result, so no extra delay is needed.
    ({ state, result } = await queryExecutionClient.queryPoll({ requestToken, requestTimeoutMilliseconds: 5_000 }));
  }
  if (state !== 'SUCCEEDED' || !result) throw new Error(`DQL query ended as ${state}`);
  return result;
}

export default async function (): Promise<{ errors: number }> {
  const result = await runDql('fetch logs, from: now() - 1h | filter loglevel == "ERROR" | summarize errors = count()');
  return { errors: Number(result.records[0]?.errors ?? 0) };
}
```

To validate a query that a user typed, call `queryAssistanceClient.queryVerify({ body: { query } })`. It returns `{ valid, notifications }` and does not execute anything.

## Errors

`error.message` is generic; the useful part is `error.body.error` (`message`, `details`, `retryAfterSeconds`). Narrow it with the guards that `@dynatrace-sdk/client-query` exports, as in [platform-services.md](platform-services.md#error-handling).

| Condition | Cause and fix |
| --- | --- |
| 400 with `details.syntaxErrorPosition` | Syntax or type error; highlight the position |
| 403 with `missingScopes` | Add the scope to `app.config.json` and redeploy |
| 403 with `missingPermissions` | The user's IAM policy lacks it; show the missing-permissions state from [ux-standards.md](ux-standards.md) |
| `RESULT_GONE`, `isQueryGone`, `isQueryNotFound` | The result expired; run the query again |
| 429 `isTooManyRequests` | `useDql` retries itself; with the client wait `retryAfterSeconds` |

## Performance and cost

Cost and speed depend mainly on the scanned data volume, so filter the data source rather than limiting the output. `| limit 100` does not reduce the scan of a sorted or aggregated query.

1. Use the shortest useful timeframe, never query on every keystroke, and prefer `timeseries` over aggregating logs or spans when a metric exists.
2. Put `filter` directly after `fetch`, restrict `bucket: { "default_logs" }` when known, and put `sort` last.
3. Aggregate in DQL, not in the browser. Fetch only the fields you render.
4. Set `defaultScanLimitGbytes` or `scanLimitGBytes:` on open-ended views, and show the resulting warning.
5. Use `samplingRatio:` for estimates over logs and spans, and multiply counts by `takeAny(dt.system.sampling_ratio)`. Never use it to prove absence.
6. Raise `staleTime` for slow-changing data, avoid `refetchInterval` below the data interval, and leave `runInBackground` off.
7. Share results across users by [caching them in app state](storage-and-state.md#cache-expensive-results), and log `metadata.grail.scannedBytes` during development to find expensive queries.

Limits: `timeseries` returns at most 1500 slots per series, `makeTimeseries` uses 120 bins by default, and `join` and `lookup` subqueries are limited to 128 MB. App-level performance: [performance.md](performance.md).

## Forecasting and analyzers

`useAnalyzer` runs Dynatrace Intelligence analyzers. "Davis" survives in package and scope names. Scopes: `davis:analyzers:execute`, plus the storage scopes of the query; add `davis:analyzers:read` to list analyzers.

```tsx
// ui/app/components/CpuForecast.tsx
// scopes: davis:analyzers:execute, storage:metrics:read, storage:buckets:read
import type { QueryResult } from '@dynatrace-sdk/client-query';
import { useAnalyzer } from '@dynatrace-sdk/react-hooks';
import { convertToTimeseriesBand, TimeseriesChart } from '@dynatrace/strato-components/charts';
import { Paragraph } from '@dynatrace/strato-components/typography';
import React, { useMemo } from 'react';

const QUERY = 'timeseries usage = avg(dt.host.cpu.usage), from: now() - 7d, interval: 1h';

export const CpuForecast = () => {
  const { data, error, isLoading } = useAnalyzer({
    analyzerName: 'dt.statistics.GenericForecastAnalyzer',
    body: { timeSeriesData: { expression: QUERY }, forecastHorizon: 48, coverageProbability: 0.9 },
  });

  const band = useMemo(() => {
    const prediction = data?.output?.[0]?.timeSeriesDataWithPredictions as QueryResult | undefined;
    const record = prediction?.records[0];
    return record && prediction ? convertToTimeseriesBand(record, prediction.types[0]) : undefined;
  }, [data]);

  if (error) return <Paragraph>Forecast failed: {error.message}</Paragraph>;
  if (!isLoading && !band) return <Paragraph>No forecast: {data?.logs?.[0]?.message ?? 'not enough data'}</Paragraph>;
  return (
    <TimeseriesChart data={band?.timeseries ?? []} loading={isLoading}>
      {band && <TimeseriesChart.Band data={band.timeseriesBand} />}
    </TimeseriesChart>
  );
};
```

- The input needs at least 14 non-empty data points. `executionStatus: 'COMPLETED'` does not mean success. Check `resultStatus` (`SUCCESSFUL`, `SUCCESSFUL_WITH_WARNINGS`, `FAILED`), `output`, and `logs`.
- The hook runs on mount by default. Pass `{ autoFetch: false, autoFetchOnUpdate: false }` and call `refetch()` for a button. It polls every second with no overall timeout, so offer `cancel()`.
- Discover analyzers with `analyzersClient.queryAnalyzers()`, and their input with `getJsonSchemaForInput`. In app functions use `executeAnalyzer` and `pollAnalyzerExecution`. See [sdk-api/client-davis-analyzers.md](sdk-api/client-davis-analyzers.md).

## Sources

- https://developer.dynatrace.com/develop/guides/visualize-data-in-apps/ (`query-and-visualize-grail-data`, `create-logs-viewer`, `prepare-histogram-data`, `visualize-events`)
- https://developer.dynatrace.com/develop/guides/dynatrace-intelligence/forecast-with-dynatrace-intelligence/
- https://developer.dynatrace.com/develop/platform-services/services/ (`grail-service`, `dynatrace-intelligence-service`)
- https://developer.dynatrace.com/develop/sdks/ (`react-hooks`, `client-query`, `client-davis-analyzers`); DQL syntax from the `dynatrace-dql` skill in this repository

Verified 2026-12-28 against `@dynatrace-sdk/react-hooks` 1.15.4, `@dynatrace-sdk/client-query` 1.29.0, `@dynatrace-sdk/client-davis-analyzers` 1.13.1, and `@dynatrace/strato-components` 3.20. Queries were not run against a live environment.
