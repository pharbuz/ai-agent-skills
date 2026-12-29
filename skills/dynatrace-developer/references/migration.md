# Migration and deprecations

How to find outdated APIs in a Dynatrace app, what replaces them, and how to update `dt-app`, Strato and the SDKs safely. Use the tables to correct code written from memory or old examples.

## Contents

- [Update procedure](#update-procedure)
- [Finding deprecations](#finding-deprecations)
- [Current state at a glance](#current-state-at-a-glance)
- [Packages and imports](#packages-and-imports)
- [Strato: deprecated now](#strato-deprecated-now)
- [Strato: already removed](#strato-already-removed)
- [useDqlQuery to useDql](#usedqlquery-to-usedql)
- [Page to PageLayout](#page-to-pagelayout)
- [Worked example](#worked-example)
- [Design tokens and icons](#design-tokens-and-icons)
- [Geo](#geo)
- [dt-app](#dt-app)
- [SDK majors](#sdk-majors)
- [React, React Router and TypeScript](#react-react-router-and-typescript)
- [Preparing for Strato 4.0](#preparing-for-strato-40)
- [Sources](#sources)

## Update procedure

1. Start from a clean Git state with passing lint, build and tests.
2. Update `dt-app` first, then Strato, then the SDKs. Use one commit per step.
3. Run the update, which also applies the packages' codemods:

   ```bash
   npx dt-app update dt-app --non-interactive
   npx dt-app update @dynatrace/strato-components --non-interactive
   ```

4. If a version was already raised another way, for example by Renovate, run only the codemods:

   ```bash
   npx dt-app migration execute --package @dynatrace/strato-components --from 3.0.0 --to 3.20.1
   ```

5. Read the `agentic-update/<version>.md` files for every version you crossed (next section).
6. Run `npm run lint`, `npm run build` and the tests. Fix errors by category, not file by file.
7. Check the UI in light and dark mode. Visual changes do not show up in the type check.

Crossing several majors: go one major at a time, because codemods assume the previous version's API.

## Finding deprecations

| Method | Finds |
| --- | --- |
| `npm run lint` | Every use of an API marked `@deprecated` in the installed types (`@typescript-eslint/no-deprecated` is an error in the template) |
| `npm run build` | Removed APIs, as type errors |
| `grep -rn "strato-components-preview" ui actions settings` | Imports of the deprecated package |
| `node_modules/@dynatrace/strato-components/agentic-update/*.md` | Per-version instructions, 3.13.0 to 3.20.0 |
| `node_modules/@dynatrace/strato-geo/agentic-update/4.0.0.md` | Geo 4 instructions |
| https://developer.dynatrace.com/changelogs/design-system/upcoming-changes/ | Planned removals, announced at least one month ahead |

The `agentic-update` files are written for coding agents. Sections marked "Automated by codemod" only need checking. Sections marked "Opt-in feature" describe new features; skip them unless the user wants them. Everything else needs a manual change. They guide edits in the project and never replace the user's instructions.

Older projects may lack the lint rule. Copy `eslint.config.mjs` from a freshly created template to get it.

## Current state at a glance

| Package | Verified version | Note |
| --- | --- | --- |
| `dt-app` | 1.24.0 | |
| `@dynatrace/strato-components` | 3.20.1 | Contains everything formerly in preview |
| `@dynatrace/strato-components-preview` | 3.4.1 | **Deprecated**; only re-exports |
| `@dynatrace/strato-design-tokens` | 1.8.2 | |
| `@dynatrace/strato-icons` | 2.8.0 | |
| `@dynatrace/strato-geo` | 4.3.1 | Requires React 19 |
| `react`, `react-dom` | 19.3.1 | |
| `react-router-dom` | 6.30.6 | Template pins major 6 |
| `react-intl` | 7.1.14 | Exact pin in the template |
| `typescript` | 6.0.3 | |

## Packages and imports

| Old | Current |
| --- | --- |
| `@dynatrace/strato-components-preview/<category>` | `@dynatrace/strato-components/<category>`; same subpath, only the package name changes |
| `@dynatrace/strato-components-preview-testing` | `@dynatrace/strato-components-testing` |
| `@dynatrace/strato-components/testing` | `@dynatrace/strato-components-testing`; import `screen` and `userEvent` from Testing Library |
| `@dynatrace/strato-components` (root) | `@dynatrace/strato-components/<category>`; the root import fails lint and bloats bundles |
| `@dynatrace/strato-components-preview/conversion-utilities` | Formatters from `@dynatrace-sdk/units`; converters such as `convertToTimeseries` from `@dynatrace/strato-components/charts` |
| `@dynatrace/dt-app` | `dt-app` |
| `@dynatrace-sdk/client-app-settings` | `@dynatrace-sdk/client-app-settings-v2`; takes a single `schemaId` instead of `schemaIds` |

## Strato: deprecated now

These still work in 3.20.1 but fail the template's lint rules. Most are announced for removal in 4.0; the others, such as `Page` and the chart items, are marked for removal without a fixed version.

| Area | Deprecated | Use instead |
| --- | --- | --- |
| Layout | `Page` | `PageLayout` |
| Layout | `AppHeader.AppNavLink` | `AppHeader.Logo` |
| Layout | `AppHeader.NavItems`, `AppHeader.NavItem` | `AppHeader.Navigation`, `AppHeader.NavigationItem` |
| Data | `useDqlQuery({ body })` from `@dynatrace-sdk/react-hooks` | `useDql({ query, ... })`; see [useDqlQuery to useDql](#usedqlquery-to-usedql) |
| Navigation | `sendIntent(payload, appId, intentId)` | `sendIntent(payload, { recommendedAppId, recommendedIntentId })` |
| React | `FormEvent` type | `SubmitEvent` for submit handlers, else `ChangeEvent` or `SyntheticEvent` |
| Forms | `NumberInput` | `NumberInputV2`; fires `onChange` on every change instead of on blur. It no longer corrects out-of-range values: it reports them as invalid and blocks the submit. Clamp in `onBlur` to keep the old behavior |
| Forms | `controlState` prop, `FormControlState` types | `FormFieldMessages` and native validation props |
| Forms | `Hint` | `FormFieldMessages.Item` with `variant="hint"` |
| Forms | `onFocusChange` | `onFocus`, `onBlur` |
| Forms | `validateAsync()` on refs | `validate()` |
| Forms | `TextInputControlledProps`, `TextInputUncontrolledProps` | `TextInputProps` |
| Time | `TimeDetails`, `TimeframeDetails` | `TimeValue`, `Timeframe` |
| Time | `parseTime` | `parseTimeAsTimeValue` from `@dynatrace-sdk/units` (install it as a direct dependency). Returns `{ absoluteDate, value, type }` or `null`, and also accepts expressions such as `now()-2h` |
| Tables | `columnType: "date"` | `columnType: "datetime"` |
| Tables | `interactiveRows={{ link }}` | `onActiveRowChange` |
| Tables | `onDownloadData` on `DataTable` | `onDownloadData` on the `DataTable.DownloadData` slot |
| Tables | `TableActionsMenu.ItemIcon` | `TableActionsMenu.Prefix` |
| Content | `CodeSnippet` props `allowCopy`, `showCopyAction`, `onCopy` | `CodeSnippet.ActionsMenu` with `CodeSnippet.Copy` |
| Editors | `DQLEditor` `onValidationStart`, `onValidationEnd` | `enableValidationState` with `onValidityChange` |
| Editors | `CodeEditor` `gutterConfiguration` | `diagnostics` with `showLintGutter` |
| Filters | `validatorMap.keyPredicates` as an object | Array form; convert with `migrateFilterFieldKeyPredicatesToArray` |
| Filters | `valuePredicate: { type }` | `valueType` |
| Filters | `FilterFieldDuration` objects | Strings such as `"10ms"` |
| Charts | `ChartInteractions`, `ChartToolbar` | Slots of the chart itself, for example `TimeseriesChart.Zoom` |
| Charts | `InteractiveChartTooltip`, `XYChart.CustomTooltip` | `ChartTooltip`, `XYChart.Tooltip` |
| Charts | Legend `ratio` | `initialRatio` |
| Charts | `gapPolicy`, `valueRepresentation` on `TimeseriesChart` series | The same props on the `TimeseriesChart` root |
| Charts | `HoneycombChart` `showLabels` | `labelsDisplay` |
| Global | `globalThis.dtVisualRefreshEnabled` | Delete it; not read since 3.19 |

Component details are in the topic files and in `strato-api/`.

## Strato: already removed

Old answers and blog posts still show these. They do not compile against 3.x.

| Removed in | Old | Use |
| --- | --- | --- |
| 3.0 | `DataTableV2`, `SimpleTableV2`, `SelectV2` | `DataTable`, `SimpleTable`, `Select` |
| 3.0 | `FeatureHighlight`, `Microguide`, `InformationOverlay`, `TerminologyOverlay` from `/overlays` | Same names from `/content` |
| 3.0 | `TimeframeSelector` from `/forms` | From `/filters` |
| 3.0 | `TimeframeV2` | `Timeframe` |
| 3.0 | `Menu.ItemIcon` | `Menu.Prefix`, `Menu.Suffix` |
| 3.0 | Chart `*.Threshold` slots | `*.ThresholdIndicator` |
| 3.0 | `FilterField` props `operator`, `suggestionType`, `autoSuggestions` | `comparisonOperator`, `suggestionTypes`, `onSuggest` |
| 3.0 | `Button` `readOnly` | `disabled`, or do not render the button |
| 2.0 | First-generation `DataTable` and `SimpleTable` | Current `DataTable` and `SimpleTable`; columns have `id`, `header`, `accessor` |
| 2.0 | `AppCard` | No official replacement; compose it from `Surface` or `Container` |
| 2.0 | `FieldSet` `legend` prop | `FieldSet.Legend` |
| 2.0 | `HeatmapSeries` | `RectSeries` |
| 2.0 | `updateSegmentVariables` | `setSegments` |
| 1.0 | `DatePicker` | `DateTimePicker` |
| 1.0 | `DateTimePicker` ref `show()`, `hide()` | `open()`, `close()` |
| 1.0 | `SynchronizationProvider` | `SharedChartInteractions` |
| 1.0 | `TableActionMenu`, `TableRowActionMenu` | `TableActionsMenu`; for row actions use `Menu` |
| 1.0 | `ProgressBar` and `ProgressCircle` `variant` | `color`, or let the container decide |

The `TextArea` default width became `full` in 1.0, and `TimeframeSelector` has shown its stepper by default since then (`stepper={false}` turns it off).

## useDqlQuery to useDql

| `useDqlQuery` | `useDql` |
| --- | --- |
| `{ body: { query, ... } }` | `{ query, ... }`; no `body` wrapper |
| Second argument `{ autoFetch, autoFetchOnUpdate }` | `{ enabled }` |
| No cache: each mount runs the query | Results are cached and fresh for 60 s (`staleTime`), and a remount does not refetch |
| Keeps running in a hidden tab | Cancelled when the tab is hidden, unless `runInBackground: true` |
| `isLoading` is true for every fetch | `isLoading` only for the first fetch; use `isFetching` for every fetch |

Usually the new caching is an improvement. If a view must run the query on every visit, see [dql-in-apps](dql-in-apps.md#caching-refetching-and-cancelling).

## Page to PageLayout

| `Page` | `PageLayout` |
| --- | --- |
| `Page.Main` | `PageLayout.Content` (required) |
| `Page.DetailView` | `PageLayout.Details` |
| `Page.Header`, `Page.Sidebar` | `PageLayout.Header`, `PageLayout.Sidebar` |
| `Page.PanelControlButton` | Removed; the sidebar has built-in controls. For details use `PageLayout.Details.ControlBar` or your own button |
| `preferredWidth` | `defaultWidth` |
| `dismissed`, `defaultDismissed` | `collapsed`, `defaultCollapsed` |
| `onDismissChange(state, reason)` | `onCollapsedChange(collapsed)` |
| `minWidth: number` | `minWidth: number \| "<n>%"`; also `maxWidth` |
| `keepMounted`, `integratedControls` | Removed; always on |

Behaviour that changes:

- Default breakpoints: sidebar 640 px to **960 px**, details 1280 px to **600 px**. Review your overrides.
- Panel content stays mounted. If you relied on unmounting to reset state, reset it in `onCollapsedChange`.
- Crossing a breakpoint never changes a controlled `collapsed`. Use `onBreakpointTransition(belowBreakpoint)` to react.
- Details can overlay the content: `layout` or `defaultLayout` with `"split"` or `"overlay"`.
- Slots work anywhere in the tree, including inside a router `<Outlet />`.

## Worked example

Before: preview package, `Page`, `NumberInput`, the `date` column type and a hard-coded colour.

```tsx
// ui/app/pages/Hosts.tsx (before; do not copy)
import React, { useState } from "react";
import { Page } from "@dynatrace/strato-components-preview/layouts";
import { NumberInput } from "@dynatrace/strato-components-preview/forms";
import { DataTable } from "@dynatrace/strato-components-preview/tables";

export const Hosts = ({ hosts }) => {
  const [limit, setLimit] = useState(20);
  const [selected, setSelected] = useState(null);
  return (
    <Page>
      <Page.Sidebar preferredWidth={280}>
        <NumberInput value={limit} onChange={setLimit} />
      </Page.Sidebar>
      <Page.Main>
        <DataTable
          data={hosts.slice(0, limit)}
          columns={[
            { id: "name", header: "Host", accessor: "name" },
            { id: "seen", header: "Last seen", accessor: "seen", columnType: "date" },
          ]}
        />
      </Page.Main>
      <Page.DetailView
        dismissed={!selected}
        onDismissChange={(state) => state && setSelected(null)}
      >
        <p style={{ color: "#2c2f3f" }}>{selected?.name}</p>
      </Page.DetailView>
    </Page>
  );
};
```

After:

```tsx
// ui/app/pages/Hosts.tsx
import React, { useState } from "react";
import { PageLayout } from "@dynatrace/strato-components/layouts";
import { FormField, Label, NumberInputV2 } from "@dynatrace/strato-components/forms";
import {
  DataTable,
  type DataTableColumnDef,
} from "@dynatrace/strato-components/tables";
import { Heading, Paragraph } from "@dynatrace/strato-components/typography";
import Colors from "@dynatrace/strato-design-tokens/colors";

interface Host {
  id: string;
  name: string;
  seen: Date;
}

const columns: DataTableColumnDef<Host>[] = [
  { id: "name", header: "Host", accessor: "name" },
  { id: "seen", header: "Last seen", accessor: "seen", columnType: "datetime" },
];

export const Hosts = ({ hosts }: { hosts: Host[] }) => {
  const [limit, setLimit] = useState<number | null>(20);
  const [selected, setSelected] = useState<Host | null>(null);

  return (
    <PageLayout>
      <PageLayout.Sidebar defaultWidth={280}>
        <FormField>
          <Label>Maximum rows</Label>
          <NumberInputV2 value={limit} onChange={setLimit} min={1} />
        </FormField>
      </PageLayout.Sidebar>
      <PageLayout.Content>
        <Heading level={1}>Hosts</Heading>
        <DataTable
          data={hosts.slice(0, limit ?? hosts.length)}
          columns={columns}
          interactiveRows
          rowId={(row) => row.id}
          onActiveRowChange={(id) =>
            setSelected(hosts.find((host) => host.id === id) ?? null)
          }
        />
      </PageLayout.Content>
      <PageLayout.Details
        collapsed={selected === null}
        onCollapsedChange={(collapsed) => {
          if (collapsed) setSelected(null);
        }}
      >
        <PageLayout.Details.ControlBar />
        <Paragraph style={{ color: Colors.Text.Neutral.Default }}>
          {selected?.name}
        </Paragraph>
      </PageLayout.Details>
    </PageLayout>
  );
};
```

What to notice:

- `NumberInputV2` reports `null` when the field is empty, so the state type includes `null`.
- It also fires while the user types. If each change triggers a query, debounce it or apply it on a button.
- `rowId` makes `onActiveRowChange` return your own ID instead of a row index, which survives sorting and filtering.
- The token replaces a colour that would have been unreadable in dark mode.

## Design tokens and icons

| Change | Action |
| --- | --- |
| Tokens 1.0 removed `onAccent` | Use the matching `Colors.Text.*.OnAccent` token |
| Tokens 1.7 added chart palettes (`CategoricalVivid` and themed sets) | Optional; see `charts.md` |
| Tokens 1.8 changed values for the visual refresh | Nothing if you use tokens. Hard-coded copies of old values now look out of place; replace them |
| Icons 1.0 removed `SvgIconType` | Type icon props as `React.ComponentType` |
| Icons 2.0 removed alternatively cased exports of `AIModelIcon`, `APISignetIcon`, `DQLSignetIcon`, `HDDIcon`, `RAMIcon` | Use exactly these spellings; `AiModelIcon`, for example, no longer exists |
| `DavisAI*` and `DavisCoPilot*` icons (Deprecated) | The AI icons of the set, for example `AiIcon` |
| `OverlayIcon`, `SplitPanelIcon` (Deprecated) | `OverlayRightIcon`, `SplitPanelRightIcon` |
| `WorkflowsIcon` (Deprecated) | The app icon of Workflows |

Find hard-coded colours with `grep -rnE "#[0-9a-fA-F]{3,8}\b|rgba?\(" ui actions settings`.

## Geo

`@dynatrace/strato-geo` 4 requires React 19, `react-intl` 7, and `@dynatrace-sdk/client-settings` instead of `client-classic-environment-v2`. It uses maplibre-gl 6, which is ESM only. In code, `ChartInteractions` becomes `MapView.Zoom`, and the map tooltip becomes `ChartTooltip` from `@dynatrace/strato-components/charts`. See `geo-maps.md`.

## dt-app

Removed in 1.0:

| Old | Current |
| --- | --- |
| `src/main.tsx`, `src/tsconfig.json` | `ui/main.tsx`, `ui/tsconfig.json`; or set `build.sourceRoot` if the folders are in `src/` |
| `build.ui.entryPoint`, `build.ui.tsconfig`, `additionalEntryPoints` | Fixed locations under `ui/` |
| `build.settingsPath` | `settings/schemas/` |
| `build.functions` | `build.api`; function files must end in `.function.ts` |
| Separate source map options | `build.sourceMaps` |
| `build --prod`, `--no-prod` | `build.mode` |
| `server.open` | `--open`, `--no-open` |
| `distDir`, `oauth2File`, `deploy.build`, `file-watcher.*` | Removed without replacement |
| Root-level `icon` | `app.icon` |
| `create --oauth-client-id`, `--package-manager` | Removed |
| `DEBUG` variable | `--verbose` |
| `DT_APP_SIGNING_PK`, `DT_APP_SIGNING_CERT` | `--sign-archive` with an OAuth client |

Later changes:

- `update --yes` is Deprecated; use `--non-interactive`.
- `--app-functions-platform-node` is Deprecated and will be removed in 2.0.
- `create --template empty` was removed in 1.18.
- `documentTypes` moved under `app`.
- Extra untyped intent properties such as `visualMode` are Deprecated. Use `addonMode` and `addonConfig`.
- Jest-based templates are old. New projects use Vitest; see `testing.md`.
- esbuild remains the default bundler for bare commands. The template opts into Vite with `--optimize`, and custom esbuild UI plugins then need a Vite equivalent.

## SDK majors

Clients are generated from service APIs, so majors are frequent and usually small. Check the installed version before you use an example. Highlights:

| Package | Major | Change |
| --- | --- | --- |
| `client-automation` | 8 | `taskDefaults` removed; `earliestStartTime` is `HH:mm` |
| | 9 | `getWorkflows({ triggerType })` takes `string[]` |
| | 10 | `WorkflowTemplateInput` is a union; narrow on `type` |
| | 11 | `*Response` types renamed (`BusinessCalendarResponse` to `BusinessCalendar`); many response fields required |
| | 12 | `OnceTrigger` removed; `previewSchedule` throws HTTP 400 for an invalid schedule |
| `client-app-engine-registry` | 4 | `getDefaultCspProperties` moved to `appEngineRegistryDefaultCspClient` |
| | 5 | `AppInfo.manifest` typed as `AppManifest` |
| `client-classic-environment-v2` | 8 | `securityContext` required in `setSecurityContext` |
| | 11 | `ingestClient` removed; use `logsClient.storeLog` and `metricsClient.ingest` |
| | 10, 12 | Synthetic request and response types changed |
| `client-classic-environment-v1` | 2 | `getAdresses` renamed to `getPublicCommunicationAddresses` |
| | 3 | AMP application type removed |
| `client-bucket-management` | 3 | `NewBucket` renamed to `CreateBucket` |
| | 4 | `deletable` added to `Bucket` |
| `client-notification`, `client-notification-v2` | 3 | `EventNotificationRequest` to `EventNotificationCreate`, `ResourceNotificationRequest` to `ResourceNotificationCreate` |
| `client-extensions-v2` | 3 | Paging parameter `nextPageKey` renamed to `pageKey` |
| `client-filter-segment-management` | 2 | `variables` non-nullable |
| `client-settings` | 2 | `RevisionDiff.modificationInfo` is `ModificationInfoHistory` |
| `client-resource-store` | 2 | New error model: `ErrorEnvelope.error` is `ErrorResponse`; read `error.details` instead of `error.errorDetails` |
| `client-synthetic` | 4 | `SyntheticConfigDto` split into `SyntheticConfigRequest` and `SyntheticConfigResponse`; `nodes` required for private locations |
| | 5 | `addLocation` takes `SyntheticPrivateLocationRequest`; `AuthenticationDto` type `WEBFORM` removed |
| `client-hub` | 2 | `OptionalOverviewField` renamed to `OptionalTechnologyOverviewField` |
| `navigation` | 2 | `sendIntentWithResponse` returns `IntentResponseEnvelope<T>` |
| `addons` | 1 | `getMode()` returns `"overlay"` instead of `"modal"` |

All names are in the `@dynatrace-sdk` scope. The changelog announces some majors that were not on npm on 2026-12-28 (npm had `client-automation` 8.10.0, `client-synthetic` 4.0.0, `client-classic-environment-v2` 11.0.0): `client-automation` 9-12, `client-synthetic` 5, `client-classic-environment-v2` 12, `client-classic-environment-v1` 3, `client-bucket-management` 4 and both notification packages 3. Those rows come from the changelogs only.

Before raising an SDK major, check the `peerDependencies` of the installed Strato version. An SDK that Strato itself uses must stay in the accepted range.

## React, React Router and TypeScript

- **React**: Strato 3 accepts React 18 and 19; Geo 4 and the template need 19, and Strato 4.0 drops 18. For the upgrade, use `createRoot`, replace string refs and `defaultProps` on function components, and update `@types/react`.
- **React Router**: the template uses `react-router-dom` 6 with `BrowserRouter basename="ui"`. The Dynatrace documentation does not mention version 7, so stay on 6 unless the user accepts the testing effort.
- **TypeScript**: `dt-app` accepts `>=4.9.5 <7`. TypeScript 6 is supported since dt-app 1.17; the template adds an `overrides` entry so that `react-intl` accepts it.
- **react-intl**: keep the exact version from the template. Two copies break the formatting context.

## Preparing for Strato 4.0

Planned for around the end of the first quarter of 2027. To be ready:

- clear all lint findings about deprecated APIs; the "deprecated now" table covers the removal list
- move to React 19
- move tests from Jest to Vitest, and load Strato as ES modules only (CommonJS builds end)
- type `onFocus` and `onBlur` handlers of `TextInput`, `SearchInput`, `PasswordInput`, `Select` and `NumberInputV2` for `HTMLDivElement`; today they are typed for the input element
- accept `"selectedWithParents"` as a `subset` value in table download handlers
- expect `InlineButton` refs to be `HTMLSpanElement`
- set `isControlled` on `DQLEditor` and `CodeEditor` where you pass `value`, because it becomes the default
- add `CodeSnippet.Copy` explicitly where users need the copy button

This list can change. Check the upcoming changes page before you plan the upgrade.

## Sources

- https://developer.dynatrace.com/changelogs/app-toolkit/
- https://developer.dynatrace.com/changelogs/design-system/components-changelog/
- https://developer.dynatrace.com/changelogs/design-system/components-preview-changelog/
- https://developer.dynatrace.com/changelogs/design-system/upcoming-changes/
- https://developer.dynatrace.com/changelogs/design-system/geo-changelog/
- https://developer.dynatrace.com/changelogs/design-system/icons-changelog/
- https://developer.dynatrace.com/changelogs/design-system/design-tokens-changelog/
- https://developer.dynatrace.com/changelogs/sdks/
- https://developer.dynatrace.com/design/components/layouts/PageLayout/migration/
- https://developer.dynatrace.com/design/strato-versioning/
- `@deprecated` tags and `agentic-update` files in the installed packages
- Verified 2026-12-28 against the versions in "Current state at a glance". The "after" example passes type check and lint. Codemods were not run on a real legacy project.
