# Tables: DataTable and SimpleTable

How to show tabular data in a Dynatrace app: column definitions, column types, sorting, pagination, selection, row details, actions, and performance. Full prop lists: `strato-api/DataTable.md`, `strato-api/SimpleTable.md`.

## Contents

[Choose the component](#choose-the-component) | [DQL result to table](#dql-result-to-table) | [Column definitions](#column-definitions) | [Column types](#column-types) | [Custom cells](#custom-cells) | [Thresholds](#thresholds) | [State: uncontrolled first](#state-uncontrolled-first) | [Sorting and pagination](#sorting-and-pagination) | [Selection, active row, expandable rows, sub-rows](#selection-active-row-expandable-rows-sub-rows) | [Actions](#actions) | [Toolbar, column settings, download](#toolbar-column-settings-download) | [Filtering](#filtering) | [Loading, empty and error states](#loading-empty-and-error-states) | [Layout and performance](#layout-and-performance) | [SimpleTable](#simpletable) | [Gotchas](#gotchas) | [Sources](#sources)

## Choose the component

| Need | Use |
|---|---|
| Query results, sorting, selection, actions, more than a few rows | `DataTable` |
| Small static table without interaction | `SimpleTable` (no sorting, resizing, filtering, or virtualization) |
| Ranked top-N values | `TopList` chart, see `charts.md` |

Both come from `@dynatrace/strato-components/tables`. `DataTable` renders a semantic grid with keyboard navigation; do not rebuild it with HTML tables.

## DQL result to table

`convertToColumns(types)` turns the `types` of a query result into column definitions. The column `id` and header are the field name. Map over the result to refine single columns.

```tsx
// ui/app/pages/LogsTable.tsx
// scopes: storage:logs:read, storage:buckets:read
import React, { useMemo } from 'react';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { EmptyState } from '@dynatrace/strato-components/content';
import {
  DataTable,
  convertToColumns,
  type DataTableColumnDef,
} from '@dynatrace/strato-components/tables';

const QUERY = `fetch logs, from: now() - 30m
| fields timestamp, loglevel, dt.entity.host, content
| sort timestamp desc
| limit 500`;

export const LogsTable = () => {
  const { data, isLoading, error } = useDql({ query: QUERY });

  const rows = useMemo(() => (data?.records ?? []).filter((r) => r !== null), [data]);
  const columns = useMemo<DataTableColumnDef<(typeof rows)[number]>[]>(
    () =>
      convertToColumns(data?.types ?? []).map((column) =>
        column.id === 'content'
          ? { ...column, columnType: 'log-content', width: '3fr' }
          : column,
      ),
    [data],
  );

  if (error) {
    return <EmptyState preset={{ reason: 'something-wrong', context: 'table' }} />;
  }

  return (
    <DataTable data={rows} columns={columns} loading={isLoading} sortable resizable fullWidth>
      <DataTable.EmptyState>
        <EmptyState preset={{ reason: 'no-result', context: 'table' }} />
      </DataTable.EmptyState>
      <DataTable.Pagination defaultPageSize={50} />
    </DataTable>
  );
};
```

Records can contain `null` entries, so filter them out. What `convertToColumns` does per Grail type: `timestamp` becomes `datetime`; `long` becomes `long`; `double` becomes `number`; `duration` becomes `number` with a nanosecond formatter; `timeframe` becomes a column group with `.start` and `.end`; `geopoint` becomes longitude and latitude; everything else becomes `text`.

## Column definitions

`id` is required. `accessor` is required for display columns.

| Property | Values and rules |
|---|---|
| `header` | String, or a function that returns an element. With a function, also set `label` so that menus and settings have a text. One or two words, sentence case |
| `accessor` | String path or `(row) => value`. A dot means nested path |
| `columnType` | See [Column types](#column-types). Default `text` |
| `formatter` or `config` | Set one of them, not both (only `text` accepts both) |
| `cell` | Custom renderer, see [Custom cells](#custom-cells) |
| `width` | number (px), `'2fr'`, `'auto'`, `'content'`, or `{ type, maxWidth }` |
| `minWidth`, `maxWidth` | Pixels. `maxWidth` has no effect on `fr` widths |
| `alignment` | Numbers are right-aligned by their type |
| `sortType` | `'text'`, `'textCaseSensitive'`, `'number'`, `'datetime'`, or `(a, b) => number`. Default: derived from `columnType`, so set the right column type first |
| `sortAccessor`, `sortDescFirst`, `sortInverted`, `disableSorting` | Sorting details |
| `disableColumnHiding` | Keeps the column out of the visibility settings |
| `thresholds` | Conditional cell colors |
| `columns` | Makes this a header group. One level only; the group `width` is a number or `fr` |

**Field names with dots.** Grail fields such as `dt.entity.host` or `k8s.pod.name` are flat keys. The accessor `'dt.entity.host'` looks for a nested object and shows nothing. Escape the key (fragment):

```ts
const columns: DataTableColumnDef<HostRow>[] = [
  { id: 'host', header: 'Host', accessor: "['host.name']", width: '2fr' },
  // A function accessor works too and is type-safe.
  { id: 'hostId', header: 'ID', accessor: (row) => row['dt.entity.host'] },
];
```

Define columns outside the component or in `useMemo`. New array identities on each render reset internal state and cost time.

## Column types

| `columnType` | Cell value | Configuration |
|---|---|---|
| `text` | string | `config.detectLinks`: set `false` for untrusted text |
| `datetime` | ISO string, epoch ms, numeric string, `Date` | `formatter`: `'date'`, `'time'`, `'datetime'`, or `FormatDateOptions` |
| `date` | | **Deprecated**: use `datetime` with `formatter: 'date'` |
| `number`, `long` | number (long: also string) | `formatter` with `input` and `output` units from `@dynatrace-sdk/units`, `maximumFractionDigits`, or a function |
| `bit` | number | Formats bits or bytes |
| `currency` | number | `formatter: { currency, locale, abbreviate }`. No symbol unless you set `currency` |
| `markdown` | string | `config.customComponentMappings` |
| `log-content` | string | `config.truncationLimit`: default 1000, `false` disables |
| `sparkline` | `Timeseries[]` | `config`: `color`, `variant`, `gapPolicy`, `curve`, `showContextValues`, `xAxis`, `yAxis` |
| `meterbar` | number, or `{ name, value, color? }[]` | `config`: `min` (0), `max` (100 or `'data-max'`), `color`, `colorPalette`, `showValue`, `showTooltip` (false), `thresholds`. Sorting is off by default and not supported for the array form |
| `gantt` | `{ start, end? }` or an array of them | `config`: `min`, `max`, `xAxisType` `'time'` or `'numerical'`, `nameAccessor`, `colorAccessor`, `tooltip`, `annotationsHeader` |

```tsx
// ui/app/tables/ServiceTable.tsx
import React from 'react';
import { units } from '@dynatrace-sdk/units';
import { DataTable, type DataTableColumnDef } from '@dynatrace/strato-components/tables';
import type { Timeseries } from '@dynatrace/strato-components/charts';

export type ServiceRow = {
  id: string;
  name: string;
  lastSeen: string;
  responseTime: number; // microseconds
  trend: Timeseries[];
};

const columns: DataTableColumnDef<ServiceRow>[] = [
  { id: 'name', header: 'Service', accessor: 'name', width: '2fr' },
  { id: 'lastSeen', header: 'Last seen', accessor: 'lastSeen', columnType: 'datetime' },
  {
    id: 'responseTime',
    header: 'Response time',
    accessor: 'responseTime',
    columnType: 'number',
    formatter: { input: units.time.microsecond, output: units.time.millisecond, maximumFractionDigits: 1 },
  },
  { id: 'trend', header: 'Trend', accessor: 'trend', columnType: 'sparkline', width: 160 },
];

export const ServiceTable = ({ services }: { services: ServiceRow[] }) => (
  <DataTable data={services} columns={columns} rowId={(row) => row.id} sortable fullWidth />
);
```

## Custom cells

`cell` receives `value`, `rowData`, `rowId`, `rowIndex`, `format`, `isLineWrapped`, and more. Wrap the content in `DataTable.DefaultCell` to keep padding, alignment, and density. Use a router `Link` in a cell to go to another page.

```tsx
// ui/app/tables/problemColumns.tsx
import React from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { HealthIndicator } from '@dynatrace/strato-components/content';
import { DataTable, type DataTableColumnDef } from '@dynatrace/strato-components/tables';
import { Link } from '@dynatrace/strato-components/typography';

export type ProblemRow = { id: string; title: string; status: 'open' | 'closed' };

export const problemColumns: DataTableColumnDef<ProblemRow>[] = [
  {
    id: 'title',
    header: 'Problem',
    accessor: 'title',
    cell: ({ value, rowData }) => (
      <DataTable.DefaultCell>
        <Link as={RouterLink} to={`/problems/${encodeURIComponent(rowData.id)}`}>
          {value}
        </Link>
      </DataTable.DefaultCell>
    ),
  },
  {
    id: 'status',
    header: 'Status',
    accessor: 'status',
    cell: ({ value }) => (
      <DataTable.DefaultCell>
        <HealthIndicator status={value === 'open' ? 'critical' : 'ideal'}>
          <HealthIndicator.Label>{value === 'open' ? 'Open' : 'Closed'}</HealthIndicator.Label>
        </HealthIndicator>
      </DataTable.DefaultCell>
    ),
  },
];
```

Prefer a `columnType` or `formatter` over `cell`: sorting, download, and copy use the accessor value, not your JSX. Memoize expensive cell content with `React.memo` and pass primitive props.

## Thresholds

- Column `thresholds` set `color` or `backgroundColor` of cells. Table prop `rowThresholds` sets rows: `type: 'pill'` (`color`) or `type: 'highlight'` (`color`, `backgroundColor`).
- Comparators: `greater-than`, `less-than`, `greater-than-or-equal-to`, `less-than-or-equal-to`, `equal-to`, `not-equal-to`, or a function `(rowData) => boolean`. Combine conditions with `rules`.
- The last matching entry wins. Column thresholds beat row thresholds.
- These comparator names differ from chart `ColorRule` names (`greater-or-equal`, `equals`).
- Function comparators are not serialized when the table configuration goes into an intent.

## State: uncontrolled first

Each feature works in three ways: enable it and let the table keep the state; pass `default…` for the start value; or pass the value and its callback to control it. Do not mix controlled and default props for one feature. Control only the state that you persist or share.

| Feature | Enable | Controlled value / callback |
|---|---|---|
| Sorting | `sortable` | `sortBy` / `onSortByChange` (`{ id, desc }[]`) |
| Column order | `columnOrdering` | `columnOrder` / `onColumnOrderChange` |
| Column visibility | `VisibilitySettings` or `TableActionsMenu.HideColumn` | `columnVisibility` / `onColumnVisibilityChange` |
| Column pinning | `columnPinning` | `pinnedColumns` (`{ left, right }`) / `onPinnedColumnsChange` |
| Column sizing | `resizable` | `columnSizing` / `onColumnSizingChange` |
| Selection | `selectableRows` | `selectedRows` / `onRowSelectionChange` (`Record<string, boolean>`) |
| Active row | `interactiveRows` | `activeRow` / `onActiveRowChange` (id or `null`) |
| Row order | `rowOrdering` | `rowOrder` / `onRowOrderChange` |
| Sub-rows | `subRows` | `openSubRows` / `onOpenSubRowsChange` |
| Expanded rows | `DataTable.ExpandableRow` | `expandedRows` / `onExpandedRowsChange` on the slot |
| Page | `DataTable.Pagination` | `pageIndex`, `pageSize` / `onPageIndexChange`, `onPageSizeChange` on the slot |
| Line wrap, font | toolbar or menus | `lineWrap` / `onLineWrapChange`, `fontStyle` / `onFontStyleChange` |

Always set `rowId` (a function `(row) => string`) when you use selection, active row, expansion, or changing data. The default is the row index, so state would move to other rows after a refresh. The ID is rendered to the DOM as `data-rowid`: do not use personal data. Sub-row IDs are joined with `↳` when you set `rowId`.

## Sorting and pagination

**Client side** (all rows loaded): `sortable` plus `<DataTable.Pagination />`. Page size defaults to 100, with options 10, 20, 50, 100, 250, 500, 1000. Null and undefined sort last. Shift-click sorts by several columns.

**Server side**: pass one page of data, set `sortable={{ manualSort: true }}`, and tell the pagination slot which directions exist. `totalRowsCount` enables "Page X of Y".

```tsx
// ui/app/tables/ServerSideTable.tsx
import React, { useState } from 'react';
import { DataTable, type DataTableColumnDef } from '@dynatrace/strato-components/tables';

type Row = { id: string; name: string; size: number };
type Sort = { id: string; desc: boolean };
export type PageRequest = { pageIndex: number; pageSize: number; sort?: Sort };

const columns: DataTableColumnDef<Row>[] = [
  { id: 'name', header: 'Name', accessor: 'name', width: '1fr' },
  { id: 'size', header: 'Size', accessor: 'size', columnType: 'number' },
];

export const ServerSideTable = ({
  rows,
  total,
  loading,
  onRequest,
}: {
  rows: Row[];
  total: number;
  loading: boolean;
  onRequest: (request: PageRequest) => void;
}) => {
  const [pageIndex, setPageIndex] = useState(0);
  const [pageSize, setPageSize] = useState(50);
  const [sortBy, setSortBy] = useState<Sort[]>([]);

  const load = (next: Partial<PageRequest>) =>
    onRequest({ pageIndex, pageSize, sort: sortBy[0], ...next });

  return (
    <DataTable
      data={rows}
      columns={columns}
      rowId={(row) => row.id}
      loading={loading}
      sortable={{ manualSort: true }}
      sortBy={sortBy}
      onSortByChange={(sort) => {
        setSortBy(sort);
        setPageIndex(0);
        load({ sort: sort[0], pageIndex: 0 });
      }}
    >
      <DataTable.Pagination
        pageIndex={pageIndex}
        onPageIndexChange={(index) => {
          setPageIndex(index);
          load({ pageIndex: index });
        }}
        pageSize={pageSize}
        onPageSizeChange={(size) => {
          setPageSize(size);
          setPageIndex(0);
          load({ pageSize: size, pageIndex: 0 });
        }}
        enablePreviousPage={pageIndex > 0}
        enableNextPage={(pageIndex + 1) * pageSize < total}
        totalRowsCount={total}
      />
    </DataTable>
  );
};
```

DQL has no offset. For Grail data, load a bounded result once (`sort` and `limit`) and page on the client. Server-side paging fits REST APIs and app functions.

## Selection, active row, expandable rows, sub-rows

- **Selection** is for bulk actions: `selectableRows`, or an object `{ disableRowSelection, selectAllBehavior: 'page' | 'all', limit }` that you memoize. Default for select all is the current page. Show the actions in `DataTable.SelectedRowsActions`.
- **Active row** is for details next to the table: `interactiveRows` with `onActiveRowChange`. Do not use it to navigate to another page; use a link in a cell.
- **Expandable row** shows extra content below a row: `DataTable.ExpandableRow` with a render function.
- **Sub-rows** show a hierarchy with the same columns: `subRows` reads the `subRows` key; use `{ accessor, subRowColumnId, disableSubRow }` for other shapes.

```tsx
// ui/app/tables/JobsTable.tsx
import React, { useState } from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { CodeSnippet } from '@dynatrace/strato-components/content';
import { Menu } from '@dynatrace/strato-components/navigation';
import {
  DataTable,
  TableActionsMenu,
  type DataTableColumnDef,
} from '@dynatrace/strato-components/tables';

export type Job = { id: string; name: string; payload: string };

const columns: DataTableColumnDef<Job>[] = [
  { id: 'id', header: 'ID', accessor: 'id' },
  { id: 'name', header: 'Name', accessor: 'name', width: '1fr' },
];

export const JobsTable = ({
  jobs,
  onRetry,
}: {
  jobs: Job[];
  onRetry: (ids: string[]) => void;
}) => {
  const [selected, setSelected] = useState<Record<string, boolean>>({});

  return (
    <DataTable
      data={jobs}
      columns={columns}
      rowId={(row) => row.id}
      selectableRows
      selectedRows={selected}
      onRowSelectionChange={setSelected}
      fullWidth
    >
      <DataTable.SelectedRowsActions>
        {(rows) => (
          <Button
            onClick={() => {
              onRetry(rows.map((row) => row.rowId));
              setSelected({});
            }}
          >
            Retry
          </Button>
        )}
      </DataTable.SelectedRowsActions>
      <DataTable.ExpandableRow>
        {({ row }) => <CodeSnippet language="json">{(row as Job).payload}</CodeSnippet>}
      </DataTable.ExpandableRow>
      <DataTable.CellActions>
        {({ cellValue }) => (
          <TableActionsMenu>
            <TableActionsMenu.CopyItem value={String(cellValue)} />
          </TableActionsMenu>
        )}
      </DataTable.CellActions>
      <DataTable.RowActions>
        {(row) => (
          <Menu>
            <Menu.Content>
              <Menu.Item onSelect={() => onRetry([(row as Job).id])}>Retry</Menu.Item>
            </Menu.Content>
          </Menu>
        )}
      </DataTable.RowActions>
    </DataTable>
  );
};
```

## Actions

The slot render functions type the row as `unknown`. Cast it to your row type.

| Slot | Scope | Content |
|---|---|---|
| `TableActions` | Whole table | Buttons above the table |
| `SelectedRowsActions` | Selected rows | `(rows) => …` with `rowId` and `originalRow` |
| `ColumnActions` | Header menu; optional `column` | `TableActionsMenu` |
| `CellActions` | Cell menu; optional `column` (string or function) | Function with `columnDef`, `cellValue`, `row`, `rowId` |
| `RowActions` | End of row | Function `(row, { rowId, rowIndex, rowDensity })` that returns buttons or a `Menu` with `Menu.Content`. **Not** `TableActionsMenu`: it crashes with "`MenuItem` must be used within `Menu`". `Menu` without a `Menu.Trigger` gets a "Show more actions" button |

`TableActionsMenu` items: `Item` (`onSelect`), `Link`, `CopyItem`, `ColumnOrder`, `ColumnPinning`, `LineWrap`, `HideColumn`, `Intent`, plus `Group`, `Label`, `SubMenu`, `Prefix`, `Suffix`. Order: copy first in cell menus; in column menus custom items first, then order, wrap, hide. To send a row to another app use `TableActionsMenu.Intent` in a cell menu, or `Menu.Intent` in row actions, with `payload` and `options`; see `intents.md`.

## Toolbar, column settings, download

Put `DataTable.Toolbar` in the table and choose its content (fragment):

```tsx
<DataTable data={rows} columns={columns} columnOrdering columnPinning resizable>
  <DataTable.Toolbar>
    <DataTable.VisibilitySettings />
    <DataTable.ColumnOrderSettings />
    <DataTable.ColumnPinningSettings />
    <DataTable.LineWrap />
    <DataTable.DownloadData fileName="hosts.csv" />
  </DataTable.Toolbar>
</DataTable>
```

- `DownloadData` creates a CSV in the browser from the visible columns (default name `table-data.csv`). Sparkline columns are left out. Values are escaped against CSV injection. Use `excludeColumns` and `formatDownloadHeader` to adjust. With server-side paging it only contains loaded rows.
- The table ref (`DataTableRef`) offers `downloadData()`, `scrollToRow(rowId, align)`, `openColumnSettings()`, `getDisplayedRowIds()`, and `getConfig()`. Pass a `getConfig()` result to `DataTableConfigProvider` to restore the same view.
- The table-level `onDownloadData` prop is **deprecated**: set it on `DataTable.DownloadData`.

## Filtering

The table has no filter prop. Filter in DQL (`FilterField`, segments, timeframe) for Grail data, or filter loaded rows with `FilterBar` and `useFilteredData`. Both are in `filters.md`. For hierarchical data `useFilteredData` also returns `expandedRowIds`, so matches in sub-rows become visible.

## Loading, empty and error states

- `loading` shows the indicator and keeps the headers. Keep the old rows during a refetch.
- `DataTable.EmptyState` replaces the body when `data` is empty and `loading` is false. Say why: no data yet, or no match for the filter. Use `EmptyState` presets, see `content-and-overlays.md`.
- The table has no error state. Render an error in its place, and keep "no data" and "failed" distinct.

## Layout and performance

- Rows are virtualized only if the table height is bounded: set a fixed `height`, or use `fullHeight` in a flex item with `min-height: 0` whose ancestors have a definite height. The development build warns when it cannot virtualize. An unbounded table renders all rows of the page.
- Set `fullWidth` in flex containers, otherwise the table is as wide as its content.
- Memoize `data`, `columns`, and object props such as `selectableRows`.
- At most 10,000 columns can be visible. For wide records, hide columns through `defaultColumnVisibility`.
- `variant`: `rowDensity` `'condensed' | 'default' | 'comfortable'`, `rowSeparation` `'horizontalDividers' | 'zebraStripes' | 'none'`, `verticalDividers`, `verticalAlignment`, `fontStyle`, `headers: 'hidden'`, `contained`. Set `contained: false` when the table is the only element in a `Surface`.
- For live data that grows at the end, `anchorScrollTo="end"` keeps the newest row in view (needs `rowId`).

## SimpleTable

`data` and `columns` (`SimpleTableColumnDef<Row>[]` with `id`, `header`, `accessor`, `cell`, `alignment`) work as in `DataTable`. Widths are numbers only. Header groups are supported. Column types and formatters do not exist: format in `cell`.

## Gotchas

- Documentation prose names `enablePrevPage` and `onPageChange`. The types have `enablePreviousPage` and `onPageIndexChange`. FilterBar examples name `onSortChange` and `enableDefaultSort`; the types have `onSortByChange` and `defaultSortBy`.
- `interactiveRows.link` and `columnType: 'date'` are deprecated.
- Grail `long` values can arrive as strings, to keep 64-bit precision. Use column type `long`, and convert with `Number()` before you calculate.
- Row reordering on changing data: set `autoResetPageIndex={false}` on the pagination, or the user jumps to page one.
- Pinned columns cannot be reordered.

## Sources

- https://developer.dynatrace.com/design/components/tables/DataTable/ (and its sub-pages)
- https://developer.dynatrace.com/design/components/tables/SimpleTable/
- https://developer.dynatrace.com/design/components/tables/convertToColumns/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1 and `@dynatrace-sdk/react-hooks` 1.15.4.
