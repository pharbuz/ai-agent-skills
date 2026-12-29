# Performance of Dynatrace apps

How to keep a Dynatrace app fast: bundle size, lazy loading, layout stability, query caching, tables and charts, and how to measure each.

## Contents

- [Targets](#targets)
- [Build flags](#build-flags)
- [Split routes and heavy views](#split-routes-and-heavy-views)
- [Query while the chunk loads](#query-while-the-chunk-loads)
- [Stale-while-revalidate with useDql](#stale-while-revalidate-with-usedql)
- [Prevent layout shift](#prevent-layout-shift)
- [Tables and charts](#tables-and-charts)
- [Query cost and speed](#query-cost-and-speed)
- [Bundler-friendly code](#bundler-friendly-code)
- [React Compiler](#react-compiler)
- [Measure](#measure)
- [Checklist](#checklist)
- [Sources](#sources)

## Targets

| Metric | Target | Main lever |
| --- | --- | --- |
| `main.js` | < 1 MB | Code splitting, bundler-friendly imports |
| LCP | < 2.5 s | Smaller initial bundle; keep the LCP element out of lazy chunks |
| INP | < 200 ms | Cached query results, fewer re-renders |
| CLS | < 0.1 | Reserved space for async content |

## Build flags

```bash
npx dt-app build --optimize --enable-code-splitting
npx dt-app deploy --optimize --enable-code-splitting
```

| Flag | Effect | Notes |
| --- | --- | --- |
| `--optimize` | Production UI build with the Vite toolchain | Experimental per the CLI help, but used by the default template |
| `--enable-code-splitting` | Emits a chunk per dynamic `import()` | No effect without `--optimize` |
| `--named-chunks` or `build.namedChunks` | Readable chunk names | For bundle diffs; needs `--optimize` |
| `--enable-react-compiler` | See [React Compiler](#react-compiler) | `build` and `dev` only |

- Without both flags, `React.lazy()` does not produce separate chunks. Check that `package.json` scripts pass them; the current template does.
- `--optimize` uses Vite plugins from `build.ui.plugins`; the default build uses esbuild plugins.
- `@dynatrace/strato-node-graph` is excluded from code splitting for licensing reasons.
- Preview the real bundle locally with `npx dt-app dev --optimize --prod-preview`.

## Split routes and heavy views

Split by route first: it has the highest impact and the lowest risk.

```tsx
// ui/app/App.tsx
import React, { lazy, Suspense } from 'react';
import { Outlet, Route, Routes } from 'react-router-dom';
import { ProgressCircle } from '@dynatrace/strato-components/content';
import { PageLayout } from '@dynatrace/strato-components/layouts';

const Home = lazy(() => import('./pages/Home'));
const Hosts = lazy(() => import('./pages/Hosts'));

const AppLayout = () => (
  <PageLayout>
    <PageLayout.Content>
      <Suspense fallback={<ProgressCircle aria-label="Loading page" />}>
        <Outlet />
      </Suspense>
    </PageLayout.Content>
  </PageLayout>
);

export const App = () => (
  <Routes>
    <Route element={<AppLayout />}>
      <Route path="/" element={<Home />} />
      <Route path="/hosts" element={<Hosts />} />
    </Route>
  </Routes>
);
```

- `lazy()` needs a **default export**. For a named export: `lazy(() => import('./Home').then((m) => ({ default: m.Home })))`.
- Every `<Suspense>` needs a `fallback`, and an error boundary around it for failed chunk downloads.
- Keep the header outside the `Suspense` boundary so it stays visible.

| Split | Do not split |
| --- | --- |
| Routes | Content visible on first paint (delays LCP) |
| Secondary tabs; load the default tab eagerly | Small shared components |
| Modals and sheets, mounted only while open | Components used on every page |
| Settings pages, editors, maps, topology views | Modules under about 20-30 KB uncompressed |

Avoid nested lazy boundaries: each level adds a sequential download. For non-UI code, call `import()` in the event handler (fragment):

```ts
// ui/app/pages/Data.tsx
const onAnalyze = async () => {
  const { analyzeData } = await import('../utils/analyze');
  setResult(analyzeData(rows));
};
```

Large Strato components (`DataTable`, `CodeEditor`, complex charts) already lazy-load their internals. Do not wrap them just for that; size their container and keep Strato up to date.

## Query while the chunk loads

Call `useDql` in the parent that is already loaded and pass data to the lazy child. The query and the chunk then download in parallel.

```tsx
// ui/app/pages/Hosts.tsx
// scopes: storage:smartscape:read
import React, { lazy, Suspense, useMemo, useRef, useState } from 'react';
import { useDql, type TypedQueryResult } from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { Skeleton } from '@dynatrace/strato-components/content';
import { Select } from '@dynatrace/strato-components/forms';
import { Flex } from '@dynatrace/strato-components/layouts';
import { Paragraph } from '@dynatrace/strato-components/typography';
import type { HostRecord } from '../HostTable';

const HostTable = lazy(() => import('../HostTable'));
const QUERIES = {
  all: 'smartscapeNodes HOST | fields id, name, os.type | limit 200',
  linux: 'smartscapeNodes HOST | filter os.type == "OS_TYPE_LINUX" | fields id, name, os.type | limit 200',
};

const Hosts = () => {
  const [filter, setFilter] = useState<keyof typeof QUERIES>('all');
  const previous = useRef<TypedQueryResult<HostRecord> | undefined>(undefined);

  // Runs while the HostTable chunk is still downloading.
  const { data, error, isLoading, isFetching, forceRefetch } = useDql<HostRecord>(
    { query: QUERIES[filter] },
    { staleTime: 5 * 60_000, placeholderData: previous.current },
  );
  if (data) previous.current = data;

  const rows = useMemo(() => (data?.records ?? []).filter((r) => r !== null), [data]);
  const placeholder = <Skeleton height={600} />;

  if (error) return <Paragraph>{error.message}</Paragraph>;
  return (
    <Flex flexDirection="column" gap={16}>
      <Flex>
        <Select value={filter} onChange={(value) => setFilter(value ?? 'all')}>
          <Select.Content>
            <Select.Option value="all">All</Select.Option>
            <Select.Option value="linux">Linux</Select.Option>
          </Select.Content>
        </Select>
        <Button onClick={() => void forceRefetch()}>Refresh</Button>
      </Flex>
      <div style={{ minHeight: 600, opacity: isFetching ? 0.7 : 1 }}>
        {isLoading ? placeholder : <Suspense fallback={placeholder}><HostTable rows={rows} /></Suspense>}
      </div>
    </Flex>
  );
};

export default Hosts;
```

The previous-result ref follows the official pattern. The React Compiler and the strict `react-hooks` rules object to reading refs during render; with those enabled, keep the previous result in state instead.

## Stale-while-revalidate with useDql

`useDql` is built on TanStack Query and already caches. Do not add a second cache for Grail queries.

| Option | Use |
| --- | --- |
| `staleTime` (ms, default 60000) | Cached data counts as fresh for this long; `refetch()` returns the cache until then. Stale data is **not** refetched on remount in 1.15.4; see [dql-in-apps](dql-in-apps.md#caching-refetching-and-cancelling) to revalidate |
| `placeholderData` | Keep the previous result visible while a changed query runs |
| `refetchInterval` (ms) | Poll for live views |
| `enabled: false` with `refetch()` | Queries started by an explicit user action |
| `runInBackground: true` | Do not cancel when focus changes (default `false`) |

| State | Show |
| --- | --- |
| `isLoading` (first fetch, no data) | Skeleton |
| `isFetching` (any fetch) | Subtle hint such as reduced opacity; never unmount the content |
| `isPlaceholderData` | Dimmed old data |

| Data | Suggested `staleTime` |
| --- | --- |
| Entities, configuration | 5-10 min |
| Metrics | 30-60 s |
| Logs | 15-30 s |
| Live events | 0, or `refetchInterval` |

- A Refresh button should call `forceRefetch()`, which ignores `staleTime`. Do not list `refetch` or `forceRefetch` as an effect dependency; their identity changes with the query state and the effect would loop. Refetch after writes as well.
- Use `staleTime: 0` for data whose visibility is time-limited, such as audit logs.
- Do not cache preview results (`enablePreview`) as if they were final.
- Every `refetchInterval` tick can run a billable Grail query. Choose the longest acceptable interval.

## Prevent layout shift

Rule: every piece of async content needs a container of the right size **before** the content arrives. Shifts within 500 ms of a user interaction are excluded from CLS.

| Source of shift | Fix |
| --- | --- |
| Skeleton to table | Same `minHeight` for both states; `<Skeleton height={...} />` |
| `Suspense` fallback to component | Sized fallback, not a thin progress bar |
| Chart internals loading | Explicit container height, for example `<div style={{ height: 350 }}>` |
| Growing tables | Pagination, or a fixed-height scroll container |
| Empty result | Empty state inside the same `minHeight` container |
| Validation messages | Reserve space below the field |
| Notifications | Strato toasts (rendered in an overlay), or a reserved slot |
| Revisits | `staleTime`, so no loading state appears |

## Tables and charts

**DataTable**

- Keep `data` and `columns` referentially stable: define static columns at module scope, otherwise `useMemo`.
- Row virtualization works only if the table's height is limited. In development, Strato warns when a table with more than 100 rows renders all of them.
- Use `fullHeight` only inside a container with a defined height. Inside a container that itself grows with the page it causes serious performance problems.
- Set `rowId` to a stable identifier.
- Keep `cell` functions light. Wrap expensive content in `React.memo` and pass primitives; for cheap cells, memoization costs more than it saves.
- Prefer pagination to infinite scroll.
- `SimpleTable` has no virtualization; use it for small data only.

```tsx
// ui/app/HostTable.tsx
import React from 'react';
import { DataTable, type DataTableColumnDef } from '@dynatrace/strato-components/tables';

export type HostRecord = { id: string; name: string; 'os.type': string };

// Module scope: one stable reference for the lifetime of the app.
const columns: DataTableColumnDef<HostRecord>[] = [
  { id: 'name', header: 'Name', accessor: 'name' },
  { id: 'os', header: 'OS', accessor: (row) => row['os.type'] },
];

const HostTable = ({ rows }: { rows: HostRecord[] }) => (
  <div style={{ height: 600 }}>
    <DataTable data={rows} columns={columns} rowId={(row) => row.id} fullWidth fullHeight />
  </div>
);

export default HostTable;
```

**Charts** (general engineering guidance; the docs state no limits)

- Reduce data in DQL, not in the browser: aggregate, choose a coarser `interval`, and `limit` the number of series.
- Memoize conversions such as `convertToTimeseries(data.records, data.types)` with `useMemo`.
- Give each chart a fixed-height container.

## Query cost and speed

- Filter early, use the shortest useful timeframe, and select only needed `fields`.
- Aggregate with `summarize` or `makeTimeseries` instead of fetching raw records.
- `maxResultRecords` defaults to 1000. Raising it increases transfer and render time.
- Bound expensive queries with `defaultScanLimitGbytes`, `fetchTimeoutSeconds` or `defaultSamplingRatio`, and tell the user when results are sampled.
- Check `data.metadata.grail.scannedBytes` and `executionTimeMilliseconds` during development.
- Share one query between components rather than running near-duplicates.

See `dql-in-apps.md`.

## Bundler-friendly code

This matters most in app functions: each invocation parses the whole bundle from scratch, with little CPU and 256 MB of memory.

| Avoid | Prefer |
| --- | --- |
| Importing from a Strato package root | `@dynatrace/strato-components/<category>` |
| `lodash`, `moment` | `lodash-es`; `date-fns` or `dayjs` |
| `require()`, AMD | ES module imports |
| `enum`, `const enum`, `namespace`, parameter properties | String unions, modules, explicit fields |
| Classes with only static methods | Exported functions |
| Barrel files in your own code | Direct imports |
| Side effects at module scope, such as building a `zod` schema next to a constant | One concern per file |
| DQL builder classes in functions (12-15 KB in one documented case) | Template literals, with user input escaped |
| Value imports used only as types | `import type` |

Enforce it:

```js
// eslint.config.mjs: add this object to the exported array (fragment)
const restrictions = {
  rules: {
    '@typescript-eslint/consistent-type-imports': 'error',
    'no-restricted-syntax': [
      'error',
      { selector: 'TSEnumDeclaration', message: 'Use a string union type.' },
      { selector: "CallExpression[callee.name='require']", message: 'Use ESM imports.' },
    ],
  },
};
```

- Add `lodash` and `moment` to the `paths` of the template's existing `no-restricted-imports` rule. ESLint does not merge two entries of the same rule; the last one wins and would drop the Strato check.
- `"erasableSyntaxOnly": true` (TypeScript 5.8+) rejects enums, namespaces and parameter properties at compile time.

## React Compiler

`--enable-react-compiler` on `dt-app build` and `dt-app dev` memoizes components automatically. It is off by default.

- Requires React 19 and `--optimize`; without `--optimize` it has no effect.
- `dt-app deploy` 1.24.0 has no such flag. Build first, then deploy the result:

```bash
npx dt-app build --optimize --enable-code-splitting --enable-react-compiler
npx dt-app deploy --skip-build
```

- Fix `react-hooks` lint errors first; the compiler relies on the Rules of React.

## Measure

| Question | Tool |
| --- | --- |
| What is in the bundle? | `npx dt-app analyze --optimize --enable-code-splitting --named-chunks`, then open `dist/ui-stats.html` |
| Did splitting work? | `npx dt-app build --optimize --enable-code-splitting`; `dist/` contains several `.js` files |
| Are chunks chained? | Network tab, JS filter: chunks should load in parallel |
| What is the LCP element? | Devtools Performance panel or Lighthouse |
| What shifts? | Devtools Rendering drawer, **Layout Shift Regions** |
| What re-renders? | React Profiler, with the app detached from the AppShell |
| How do real users fare? | Experience Web Vitals app; needs RUM (`troubleshooting.md`) |

Run `analyze` with the same flags as your deployment; otherwise you measure a different bundle.

## Checklist

- [ ] Build and deploy scripts pass `--optimize --enable-code-splitting`.
- [ ] Every route except the landing content is lazy, with a sized fallback and an error boundary.
- [ ] Every `useDql` call sets `staleTime` on purpose.
- [ ] `isFetching` never unmounts content.
- [ ] Tables have stable `columns`, a `rowId` and a bounded height.
- [ ] Charts and async areas have a reserved height.
- [ ] Queries aggregate in DQL and limit records.

## Sources

- https://developer.dynatrace.com/develop/guides/code-optimization/ and its five child pages
- https://developer.dynatrace.com/design/components/tables/DataTable/
- https://developer.dynatrace.com/changelogs/app-toolkit/
- `dt-app` CLI help and source

Verified 2026-12-28 against dt-app 1.24.0, @dynatrace/strato-components 3.20.1, @dynatrace-sdk/react-hooks 1.15.4. The TSX examples were type-checked and rendered in a Vitest test; `dt-app analyze` was run on the default template. The targets and `staleTime` values are Dynatrace's recommendations, not measurements.
