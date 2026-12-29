# Filters: FilterField, FilterBar, segments, timeframe

How to let users narrow down data, turn the input into safe DQL, and keep the state in the URL. All components come from `@dynatrace/strato-components/filters`. Full prop lists: `strato-api/FilterField.md`, `strato-api/FilterBar.md`, `strato-api/SegmentSelector.md`, `strato-api/TimeframeSelector.md`, `strato-api/SpaceSelector.md`.

## Contents

[Choose the filter](#choose-the-filter) | [Complete example](#complete-example-query-page-with-url-state) | [FilterField](#filterfield) | [Filter tree to DQL](#filter-tree-to-dql) | [FilterBar with a table](#filterbar-with-a-table) | [SegmentSelector](#segmentselector) | [TimeframeSelector](#timeframeselector) | [SpaceSelector](#spaceselector) | [URL state](#url-state) | [Gotchas](#gotchas) | [Sources](#sources)

## Choose the filter

| Need | Use |
|---|---|
| Many fields, OR, comparison operators, server-side filtering in DQL | `FilterField` |
| Up to five simple filters, usually on loaded data | `FilterBar` |
| Reusable, admin-defined scopes across apps | `SegmentSelector` |
| Time range | `TimeframeSelector` |
| Dynatrace space of a resource | `SpaceSelector` |
| Users write whole queries | `DQLEditor`, see `content-and-overlays.md` |

Do not use `FilterField` and `FilterBar` for the same data. `FilterComposition` is exported but not documented, and its hooks are internal: do not use it.

**Order in the UI**: `SegmentSelector`, then `FilterField` or `FilterBar`, then `TimeframeSelector`, then the run button, then other actions.

**When to apply**: a `FilterField` applies on Enter, Ctrl/Cmd+Enter, or the run button, never while typing. Segments and timeframe apply immediately after the first run. `FilterBar` applies on each change. Keep the run button enabled at all times; emphasize it (`variant="accent" color="primary"`) when there are changes that are not applied, and let it cancel while a query runs.

## Complete example: query page with URL state

The URL holds the applied state. The draft filter text is local.

```tsx
// ui/app/pages/LogSearch.tsx
// scopes: storage:logs:read, storage:buckets:read, storage:filter-segments:read
import React, { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { parseTimeAsTimeValue } from '@dynatrace-sdk/units';
import {
  FilterField,
  SegmentSelector,
  TimeframeSelector,
  convertFilterFieldTreeToDql,
  convertStringToFilterFieldTree,
  useSegments,
  type FilterFieldValidatorMap,
} from '@dynatrace/strato-components/filters';
import { Flex } from '@dynatrace/strato-components/layouts';
import { DataTable, convertToColumns } from '@dynatrace/strato-components/tables';

// Only these keys are valid. Everything else is a validation error.
const validatorMap: FilterFieldValidatorMap = {
  keyPredicates: [
    { key: 'loglevel', valueType: 'String', comparisonOperators: ['equals', 'not-equals', 'in', 'not in'] },
    { key: 'content', valueType: 'String', comparisonOperators: ['contains', 'matches-phrase'] },
    { key: 'k8s.namespace.name', valueType: 'String' },
  ],
};

/** Returns a DQL fragment, or an empty string if the filter is empty or invalid. */
const toDqlFilter = (filter: string): string => {
  if (!filter.trim()) return '';
  const { tree, isValid } = convertStringToFilterFieldTree(filter, { validatorMap });
  return isValid ? convertFilterFieldTreeToDql(tree) : '';
};

export const LogSearch = () => {
  const [params, setParams] = useSearchParams();
  const { segments } = useSegments();

  const filter = params.get('filter') ?? '';
  const from = params.get('from') ?? 'now()-2h';
  const to = params.get('to') ?? 'now()';

  const update = (next: Record<string, string>) =>
    setParams((current) => {
      const merged = new URLSearchParams(current);
      Object.entries(next).forEach(([key, value]) => merged.set(key, value));
      return merged;
    });

  // Resolved once per selection: "now" must not change on every render, or each render starts a new query.
  const timeframe = useMemo(
    () => ({
      defaultTimeframeStart: parseTimeAsTimeValue(from)?.absoluteDate,
      defaultTimeframeEnd: parseTimeAsTimeValue(to)?.absoluteDate,
    }),
    [from, to],
  );

  const { data, isLoading, error } = useDql({
    query: `fetch logs ${toDqlFilter(filter)}
| fields timestamp, loglevel, content
| sort timestamp desc
| limit 200`,
    ...timeframe,
    filterSegments: segments,
  });

  const rows = useMemo(() => (data?.records ?? []).filter((r) => r !== null), [data]);
  const columns = useMemo(() => convertToColumns(data?.types ?? []), [data]);

  return (
    <Flex flexDirection="column" gap={16}>
      <Flex gap={8} alignItems="flex-start">
        <SegmentSelector />
        <FilterField
          key={filter}
          aria-label="Filter logs"
          defaultValue={filter}
          validatorMap={validatorMap}
          autoSuggestions
          onFilter={async ({ value, validationResult, abortSignal }) => {
            const { validity } = await validationResult;
            if (validity === 'valid' && !abortSignal.aborted) update({ filter: value });
          }}
        />
        <TimeframeSelector
          value={{ from, to }}
          onChange={(timeframe) => {
            if (timeframe) update({ from: timeframe.from.value, to: timeframe.to.value });
          }}
        />
      </Flex>
      {error ? (
        <div role="alert">Couldn't load logs: {error.message}</div>
      ) : (
        <DataTable data={rows} columns={columns} loading={isLoading} fullWidth />
      )}
    </Flex>
  );
};
```

## FilterField

**Validation.** `validatorMap.keyPredicates` lists the allowed keys. An entry is a string or an object:

| Property | Meaning |
|---|---|
| `key`, `displayValue`, `details` | The field, and what the suggestion shows |
| `valueType` | `Any`, `Boolean`, `Duration`, `IPAddress`, `JSONPath`, `Number`, `SmartscapeId`, `String`, `Timestamp`, `UID`, `Record`, `Tag`, `Array` |
| `valuePredicate` | List of suggested or allowed values |
| `validateValue` | Custom value check |
| `comparisonOperators` | Allowed operators by name: `equals`, `not-equals`, `less-than`, `less-or-equal`, `greater-than`, `greater-or-equal`, `exists`, `in`, `not in`, `starts-with`, `ends-with`, `contains`, `matches-phrase`, `matches-wildcard`, `search`, and most `not-` forms. `matches-phrase` must be allowed explicitly. If you list operators, wildcards count too: `*x*` needs `contains`, `x*` needs `starts-with` |

Map options: `exhaustive` (default `true`: unknown keys are invalid), `comparisonOperators` for all keys, `validateStatement`, `resolveKey` (memoize it: a new function identity clears the cache and can cause a render loop).

**Events.** `onChange(value, tree, isValid)` fires on each edit: use it for the draft state. `onFilter` fires when the user applies. Its `isValid` is deprecated: await `validationResult` and check `validity`.

**Suggestions.** `autoSuggestions` derives them from `validatorMap`. For values from Grail, use `onSuggest`. Its `state` has `suggestionTypes`, `currentTokens`, `currentStatement`, and an abort `signal`. Return groups (`key`, `value`, `comparisonOperator`, `custom`) or a promise of them. Wrap the function in `useCallback`.

```tsx
// ui/app/components/HostFilter.tsx
// scopes: storage:entities:read
import React, { useCallback } from 'react';
import { queryExecutionClient } from '@dynatrace-sdk/client-query';
import {
  FilterField,
  escapeDqlStringLiteral,
  type FilterFieldProps,
} from '@dynatrace/strato-components/filters';
import { FormField, FormFieldMessages, Label } from '@dynatrace/strato-components/forms';

type OnSuggest = NonNullable<FilterFieldProps['onSuggest']>;

const validatorMap = { keyPredicates: [{ key: 'host', valueType: 'String' as const }] };

const loadHosts = async (search: string, signal?: AbortSignal) => {
  const response = await queryExecutionClient.queryExecute({
    body: {
      query: `fetch dt.entity.host
| filter contains(entity.name, ${escapeDqlStringLiteral(search)}, caseSensitive: false)
| fields entity.name
| limit 20`,
      requestTimeoutMilliseconds: 10_000,
    },
    abortSignal: signal,
  });
  return (response.result?.records ?? []).map((record) => ({
    value: String(record?.['entity.name']),
  }));
};

export const HostFilter = ({ onApply }: { onApply: (filter: string) => void }) => {
  const onSuggest = useCallback<OnSuggest>(async (state) => {
    if (!state?.suggestionTypes.includes('value')) return undefined;
    if (state.currentStatement?.key?.textValue !== 'host') return undefined;
    const search = state.currentTokens.find(({ type }) => type === 'value')?.token.textValue ?? '';
    return { value: { suggestions: await loadHosts(search, state.signal) } };
  }, []);

  return (
    <FormField>
      <Label>Filter hosts</Label>
      <FilterField
        validatorMap={validatorMap}
        onSuggest={onSuggest}
        onFilter={async ({ value, validationResult }) => {
          const { validity } = await validationResult;
          if (validity === 'valid') onApply(value);
        }}
      />
      <FormFieldMessages />
    </FormField>
  );
};
```

**Other options**

- `filterNamespace` stores recent and pinned filters (at most 10 pinned) per user in the app state service. It needs the scopes `state:user-app-states:read` and `state:user-app-states:write` (inferred from the state client it calls; the component page does not name them).
- `aiAssist` adds "Create filter with AI". It needs `@dynatrace-sdk/client-davis-copilot` and the scope `davis-copilot:conversations:execute`; without them the button does not appear.
- `parserConfig` switches on literals such as IP addresses, timestamps, UIDs, Smartscape IDs, JSON paths, and full-text search. All flags are off by default. Pass the same `parserConfig`, `validatorMap`, and `customTypes` to the component and to `convertStringToFilterFieldTree`.
- Edit the text from outside, for example "filter for this value" in a table cell, with `addFilter`, `getFilters`, and `removeFilter`.

## Filter tree to DQL

`convertFilterFieldTreeToDql(tree, { keyMap, overrides, validatorMap })` returns a fragment that starts with `| filter`, or an empty string. Results from running version 3.20.1:

| Filter text | DQL |
|---|---|
| `status = error` | `\| filter matchesValue(status, "error")` |
| `a = 1 b = 2 OR c = 3` | `\| filter a == 1 and b == 2 or c == 3` |
| `host = *foo*` | `\| filter matchesValue(host, "*foo*")` |
| `x in (a, b)` | `\| filter matchesValue(x, array("a", "b"))` |
| `x = *` and `x != *` | `isNotNull(x)` and `isNull(x)` |
| `content ~ timeout` | `matchesPhrase(content, "timeout")` |
| `d > 5ms` | `\| filter d > 5ms` |
| `"my key" = "a \"q\" b"` | Key in backticks, value escaped |

Rules for safe conversion:

1. **Never put filter text into a query.** Convert the tree. The converter quotes keys and escapes values.
2. **Check validity first.** An invalid text still gives a partial fragment. `NOT x = 1` is invalid and gives `| filter x == 1`, the opposite of the intent.
3. **Restrict keys** with `validatorMap`, so users cannot build queries on fields you did not plan for.
4. **Treat URL values as untrusted.** Parse and validate them like typed input, as `toDqlFilter` does above.
5. Map UI names to fields with `keyMap`. In an `overrides` function, build strings only with `escapeDqlIdentifier` and `escapeDqlStringLiteral`. The latter returns the literal **with** its double quotes, so do not add your own.
6. Variables (`v = $name`) go to DQL unchanged. Resolve or reject them outside dashboards.
7. Put the fragment directly after `fetch`, before `parse`, `summarize`, and `limit`.

## FilterBar with a table

`useFilteredData` connects `FilterBar` to loaded rows. By default, the `name` of an item must match the field name.

```tsx
// ui/app/components/JobList.tsx
import React from 'react';
import { FilterBar } from '@dynatrace/strato-components/filters';
import { SearchInput, Select } from '@dynatrace/strato-components/forms';
import { Flex } from '@dynatrace/strato-components/layouts';
import {
  DataTable,
  useFilteredData,
  type DataTableColumnDef,
} from '@dynatrace/strato-components/tables';

export type JobRow = { name: string; status: string };

const columns: DataTableColumnDef<JobRow>[] = [
  { id: 'name', header: 'Name', accessor: 'name', width: '1fr' },
  { id: 'status', header: 'Status', accessor: 'status' },
];

export const JobList = ({ jobs }: { jobs: JobRow[] }) => {
  const { onChange, filteredData } = useFilteredData(jobs);

  return (
    <Flex flexDirection="column" gap={16}>
      <FilterBar onFilterChange={onChange}>
        <FilterBar.Item name="name" label="Name">
          <SearchInput placeholder="Search jobs" />
        </FilterBar.Item>
        <FilterBar.Item name="status" label="Status">
          <Select multiple clearable>
            <Select.Content>
              <Select.Option value="running">Running</Select.Option>
              <Select.Option value="failed">Failed</Select.Option>
            </Select.Content>
          </Select>
        </FilterBar.Item>
      </FilterBar>
      <DataTable data={filteredData} columns={columns} sortable fullWidth />
    </Flex>
  );
};
```

- Pass your own `filterFn` as second argument for other matching. The third argument, `'includeNonMatchingSiblings'` or `'excludeNonMatchingSiblings'`, controls sub-rows.
- `defaultPinnedState` gives each item a state: `'pinned'` (always visible, default), `'pinned-optional'`, or `'optional'`. Pin a `TimeframeSelector`.
- `FilterBar.ResetButton` works only with controlled items: reset your state in `onClick`.
- A custom item component needs `value` with `onChange` (or `defaultValue`), must forward its ref, and accept `aria-label` and `name`.

## SegmentSelector

- `useSegments()` returns `segments`, `setSegments`, `addSegment`, `removeSegment`, and `removeAllSegments`. Pass `segments` to `useDql` as `filterSegments`. The value is `{ id, variables?: { name, values }[] }[]`.
- Required scope: `storage:filter-segments:read`.
- Without a provider, the selection is global in the app. `SegmentsProvider` isolates a part of the page and takes `defaultSegments`.
- `requires` on `SegmentsProvider`, or `SegmentApplicabilityProvider`, says which data you query, so that the selector can mark segments that do not apply: `{ dataObject: 'logs' }` or `{ dataObject: 'entities', entityTypes: ['K8S_CLUSTER'] }`.
- `variant="compact"` saves space. Users can pin at most 10 segments.

## TimeframeSelector

The value type is `Timeframe` from `@dynatrace/strato-components/core`:

```ts
type Timeframe = { from: TimeValue; to: TimeValue };
type TimeValue = {
  value: string; // what the user chose: "now()-2h" or an ISO string
  absoluteDate: string; // resolved ISO 8601 date
  type: 'expression' | 'iso8601';
};
```

- As input it also accepts `{ from: string, to: string }`. `onChange` gives a `Timeframe` or `null`.
- Pass `from.absoluteDate` and `to.absoluteDate` to `defaultTimeframeStart` and `defaultTimeframeEnd`, which the API documents as ISO 8601. The JSDoc of `useDql` also shows expressions such as `now()-2h`, but resolve them first with `parseTimeAsTimeValue`, as in the example above. Set both: with only one bound the timeframe is ignored.
- A `from:` or `timeframe:` in the query text wins over the default timeframe. Leave it out if the selector should have an effect.
- Store `value` in URLs and state, not `absoluteDate`. Otherwise "last 2 hours" becomes a fixed range. The consequence: a shared link with a relative timeframe shows the recipient newer data. If both must see the same data, offer an action that writes the two `absoluteDate` values to the URL.
- `min` and `max` limit the range, `precision` is `'minutes'`, `'seconds'`, or `'milliseconds'`. Add own presets with `TimeframeSelector.Presets` and `TimeframeSelector.PresetItem`.
- `clearable`, `TimeframeDetails`, and `TimeDetails` are deprecated.

## SpaceSelector

`SpaceSelector` is part of the stable package. Pass `options` (`{ id, name }[]`) and `value` or `defaultValue`, which are option objects, not IDs. The IDs `unassigned` and `environment` are special entries. Compare spaces by `id`, not by name. It does not load the spaces: provide the options. Put it into a `FormField` with a `Label`. It selects one space.

## URL state

- Put the applied filter, timeframe (`value`), sorting, active tab, and selected entity into the URL. Leave out drafts, open menus, loading states, and personal data.
- Read state from the URL and write to the URL; do not keep a second copy. Use `useSearchParams` from `react-router-dom`.
- A change that the user would undo with the Back button adds a history entry (default). Automatic corrections and small refinements replace it: `setParams(next, { replace: true })`.
- Validate values that come from the URL and fall back to defaults.

## Gotchas

- `toDqlFilter` in the example drops an invalid filter, for example from an edited URL, so the query runs unfiltered. The `FilterField` shows the validation error. If unfiltered results would mislead or cost too much, do not run the query (`useDql(query, { enabled: false })`).
- `key={filter}` on an uncontrolled `FilterField` resets the draft when the URL changes, for example with the Back button.
- Object predicates `valuePredicate: { type }` are deprecated; some documentation examples still use them. Use `valueType`.
- The positional overload of `convertStringToFilterFieldTree` is deprecated. Pass an options object.
- A filter on a field that does not exist gives no error in DQL, only an empty result.

## Sources

- https://developer.dynatrace.com/design/components/filters/ (FilterField, FilterBar, SegmentSelector, SpaceSelector, TimeframeSelector)
- https://developer.dynatrace.com/design/patterns/filtering/
- https://developer.dynatrace.com/develop/guides/navigation/url-sharing/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1 and `@dynatrace-sdk/react-hooks` 1.15.4. The conversion table comes from running the package.
