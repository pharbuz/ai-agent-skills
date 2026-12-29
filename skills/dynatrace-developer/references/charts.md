# Charts and data visualizations

How to choose a Strato chart, give it data in the right shape, and configure units, colors, thresholds, interactions, and states. All charts come from `@dynatrace/strato-components/charts`. Full prop lists: `strato-api/<Component>.md`, for example `strato-api/TimeseriesChart.md`.

## Contents

[Choose a chart](#choose-a-chart) | [Data shapes](#data-shapes) | [TimeseriesChart with DQL](#timeserieschart-with-dql) | [Units and formatters](#units-and-formatters) | [Colors and color rules](#colors-and-color-rules) | [Thresholds](#thresholds) | [Axes, legend, tooltip, size](#axes-legend-tooltip-size) | [Zoom, pan, select, shared crosshair](#zoom-pan-select-shared-crosshair) | [Series actions, intents, download](#series-actions-intents-download) | [Loading, empty and error states](#loading-empty-and-error-states) | [Categorical and part-to-whole charts](#categorical-and-part-to-whole-charts) | [Single values, gauges, meter bars](#single-values-gauges-meter-bars) | [HistogramChart, HoneycombChart](#histogramchart-honeycombchart) | [XYChart](#xychart) | [Annotations](#annotations) | [Shared configuration](#shared-configuration) | [Deprecated APIs](#deprecated-apis) | [Sources](#sources)

## Choose a chart

| Question | Component |
|---|---|
| How does a value change over time? | `TimeseriesChart` (line, area, bar, band) |
| Trend without axes, in a tile or cell | `Sparkline` |
| One number now, optionally with trend | `SingleValue`; many of them: `SingleValueGrid` |
| Compare categories, grouped or stacked | `CategoricalBarChart` |
| Top N ranking with labels in the bars | `TopList` |
| Share of a total, few slices | `DonutChart` (with total in the center), `PieChart` |
| Share of a total, many items or hierarchy | `TreeMap` |
| Value against a known maximum | `GaugeChart`, `MeterBarChart`; several segments: `MultiMeterBarChart` |
| State of many entities at once | `HoneycombChart` |
| Distribution of a numeric value | `HistogramChart` |
| Heatmap, scatter, waterfall, mixed series, numeric x-axis | `XYChart` |
| Events or phases on a time axis | `AnnotationsChart`, or annotations inside another chart |
| Values by location | `MapView`, see `geo-maps.md` |

Use the specific chart before `XYChart`: it needs less configuration. Exports that start with `_` (for example the Sankey and flame charts) are internal. Do not use them.

## Data shapes

| Chart | Data |
|---|---|
| `TimeseriesChart`, `Sparkline` | `Timeseries[]`: `{ name: string \| string[], unit?, datapoints: { start: Date, end?: Date, value: number }[] }` |
| `CategoricalBarChart` | `CategoricalBarChartData[]`: `{ category, value: number \| Record<string, number>, unit? }` |
| `PieChart`, `DonutChart` | `ChartData` plus `labelAccessor`, `valueAccessor` |
| `HoneycombChart` | `ChartData` plus `valueAccessor` (default `'value'`; number or string values) |
| `TreeMap` | `ChartData` plus `groupBy` (1 to 3 fields), `valueAccessor`, `nameAccessor?` |
| `TopList` | array of objects plus `labelAccessor`, `valueAccessor` |
| `XYChart` | array of objects plus accessors on each series |
| `HistogramChart` | `HistogramSeries[]`: `{ name, bins: { from, to, value }[], unit?, color? }` |
| `SingleValue` | `data`: number or string |
| `GaugeChart`, `MeterBarChart` | `value`: number, or an object plus `valueAccessor` |

`ChartData` is a flat array of records, so most DQL results fit without conversion. Three rules:

- Values must be numbers. Grail `long` values can arrive as strings; convert them with `Number()` or `toDouble()` in DQL.
- An accessor with dots means a nested path. Escape flat Grail keys. Honeycomb documentation uses double quotes (`'"dt.entity.host"'`), XYChart documentation uses square brackets. Renaming the field in DQL (`fields host = dt.entity.host`) avoids the question.
- `records` can contain `null`. Filter them out first.

## TimeseriesChart with DQL

`convertToTimeseries(records, types, hiddenFieldIds?)` converts the result of `timeseries` or `makeTimeseries` to `Timeseries[]`. Dimensions become the series name. It throws on malformed data, so do not call it with an undefined result.

**Fields of type `smartscape_id` are dropped**: grouping only by `dt.smartscape.host` gives series without a name. Add string fields in DQL, for example `| fieldsAdd host = getNodeName(dt.smartscape.host), host_id = toString(dt.smartscape.host)`. `host.name` as a dimension is simpler, but merges hosts with the same name. The parts of a series name follow the field order in `types`, so use `userData` to find a dimension. Each series keeps its dimensions in `userData.dimensions` (`{ field: { name, type }, value }[]`).

```tsx
// ui/app/components/CpuChart.tsx
// scopes: storage:metrics:read, storage:buckets:read
import React, { useMemo } from 'react';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { TimeseriesChart, convertToTimeseries } from '@dynatrace/strato-components/charts';

const QUERY = `timeseries cpu = avg(dt.host.cpu.usage), by: { host.name }, from: now() - 2h
| sort arrayAvg(cpu) desc
| limit 10`;

export const CpuChart = () => {
  const { data, isLoading, error } = useDql({ query: QUERY });

  const series = useMemo(
    () => (data ? convertToTimeseries(data.records, data.types) : []),
    [data],
  );

  if (error) {
    // Rendering the error text in place keeps "failed" distinct from "no data".
    return <div role="alert">Couldn't load CPU usage: {error.message}</div>;
  }

  return (
    <TimeseriesChart data={series} variant="line" gapPolicy="connect" loading={isLoading} height={300}>
      <TimeseriesChart.YAxis label="CPU usage" min={0} max={100} />
      <TimeseriesChart.Legend position="bottom" />
      <TimeseriesChart.EmptyState>No CPU data in this timeframe</TimeseriesChart.EmptyState>
    </TimeseriesChart>
  );
};
```

- Limit the number of series in DQL. More than about ten lines are hard to read.
- `variant`: `line` (default), `area`, `bar`. Override per series with `TimeseriesChart.Line`, `.Area`, `.Bar`, `.Band` as children.
- `gapPolicy`: `'gap'` (default), `'connect'`, or a threshold object that connects only short gaps. No effect on bars.
- `valueRepresentation="relative"` shows percentages of the total. `curve` is `'linear'` or `'smooth'`.
- `convertQueryResultToTimeseries(result)` takes the whole result. `convertToTimeseriesBand` builds min/max bands.
- `getDimensions` and `checkTimeseriesFormat` help when you build series yourself.

## Units and formatters

`unit` and `formatter` accept a unit from `@dynatrace-sdk/units`. A formatter is a function `(value, unit) => string` or options with an `input` unit and an optional `output` unit.

For values that are already 0-100, use `unit="percent"`. Example: `formatter={{ input: units.data.byte, output: units.data.megabyte, maximumFractionDigits: 1 }}`. See the snippet in [Thresholds](#thresholds).

A `TimeseriesChart` shows at most two units: the first on the left axis, the second on the right axis. Series with further units are not displayed. Without `output`, the formatter picks a readable unit.

## Colors and color rules

Order of precedence: color on the series, then the last matching `ColorRule`, then `colorPalette`.

- Palettes assigned by index: `categorical` (default), `swamps`, `fireplace`, `blue-steel`, `purple-rain`, and others. Append `-inverted` to reverse.
- Palettes assigned by value: `log-level`, `log-status`, `apdex`, `vulnerability-risk-level`, `vulnerability-status`. Use them when names match these domains.
- Custom palette: an array of colors, or a map from name to color. A map keeps a color stable when the set of series changes.
- Take colors from `@dynatrace/strato-design-tokens/colors` (`Colors.Charts.…`), so that they work in light and dark mode. Use status colors only for status.
- In `CategoricalBarChart` and `TopList`, `colorPaletteMode` is `'single-color'` by default. Set `'multi-color'` only when color carries meaning.

`ColorRule` props: `comparator`, `matchValue`, `color` or `colorPalette`, and optional `valueAccessor`. Comparators: `equals`, `not-equals`, `less-than`, `less-or-equal`, `greater-than`, `greater-or-equal`, `starts-with`, `ends-with`, `contains`, `matches-phrase`, and `not-` forms of the text ones. Table thresholds use other names, see `tables.md`.

The documentation contradicts itself for gauges and meter bars: it says the first matching rule wins in one place and the most specific rule in another. Write rules that do not overlap.

## Thresholds

```tsx
// ui/app/components/LatencyChart.tsx
import React from 'react';
import { units } from '@dynatrace-sdk/units';
import { TimeseriesChart, type Timeseries } from '@dynatrace/strato-components/charts';
import Colors from '@dynatrace/strato-design-tokens/colors';

export const LatencyChart = ({ data }: { data: Timeseries[] }) => (
  <TimeseriesChart data={data}>
    <TimeseriesChart.YAxis
      label="Response time"
      formatter={{ input: units.time.microsecond, output: units.time.millisecond }}
    />
    <TimeseriesChart.ThresholdIndicator
      data={{ value: 500_000 }}
      color={Colors.Charts.Threshold.Bad.Default}
      label="SLO limit"
    />
  </TimeseriesChart>
);
```

Threshold values use the raw unit of the data, not the formatted one. `{ value }` draws a line, `{ min, max }` a band. Pass an array with `date` for thresholds that change over time. `position` selects the left axis, right axis, or both. If that axis is hidden, the threshold disappears too. `CategoricalBarChart`, `HistogramChart`, `XYChart`, `Sparkline`, `GaugeChart`, and `MeterBarChart` have a `ThresholdIndicator` slot too. On a gauge it takes `value` and `color`.

## Axes, legend, tooltip, size

- **Size**: width 100%, height 300 px by default. Below 160 px, annotations are hidden; below 50 px, also the axes. Give the container a definite height if you use a percentage.
- **YAxis**: `min` and `max` take a number, `'auto'`, `'data-min'`, or `'data-max'`; `scale` is `'linear'` or `'log'`. Relative values need a linear scale. Keep zero as the baseline for bars.
- **Legend**: `hidden`, `position` (`'auto'`, `'right'`, `'bottom'`), `ratio` (5 to 80 percent; default 25, for pie and donut 75 when the legend is on the right). Hide it when a chart has one series and a title.
- **Tooltip**: `variant="shared"` lists all series at a point in time; default is `'single'`. `CategoricalBarChart` uses `'grouped'` instead. For custom content, pass a render function and build it from `ChartTooltip`; its arguments differ per chart. `hidden` turns it off.
- `truncationMode` is `'start'`, `'middle'` (default), or `'end'`.

## Zoom, pan, select, shared crosshair

`TimeseriesChart`, `HistogramChart`, and `XYChart` have zoom, pan, and select switched on. Add the slot only to disable it or to add actions to a selection. Keyboard: E explore, Z zoom, P pan, R reset.

```tsx
// ui/app/components/LinkedCharts.tsx
import React from 'react';
import {
  ChartSeriesAction,
  SharedChartInteractions,
  TimeseriesChart,
  type Timeseries,
} from '@dynatrace/strato-components/charts';

export const LinkedCharts = ({
  charts,
  onRangeChange,
}: {
  charts: Timeseries[][];
  onRangeChange: (from: Date, to: Date) => void;
}) => (
  <SharedChartInteractions>
    {charts.map((data, index) => (
      <TimeseriesChart key={index} data={data} height={200}>
        <TimeseriesChart.Select
          actions={(_series, [from, to]) => (
            <ChartSeriesAction>
              <ChartSeriesAction.Item onSelect={() => onRangeChange(from, to)}>
                Use as timeframe
              </ChartSeriesAction.Item>
            </ChartSeriesAction>
          )}
        />
      </TimeseriesChart>
    ))}
  </SharedChartInteractions>
);
```

- `SharedChartInteractions` synchronizes the crosshair of the charts inside it. The documentation prose calls it `SynchronizationProvider`; that name is not exported.
- The user drags to select an area. `Enter` zooms in; your `actions` appear in the selection tooltip. Zooming does not load finer data: offer an action that changes the page timeframe.
- Turn off zoom or pan with `<TimeseriesChart.Zoom disabled />` and `<TimeseriesChart.Pan disabled />`.
- React to zooming with `onZoomChange`: a prop of `XYChart.XAxis` and of `TimeseriesChart` itself (in the types, not in the documentation prose).
- The `TimeseriesChart` ref gives `zoomIn()`, `zoomOut()`, `reset()`, `downloadData()`, and `getConfig()`.

## Series actions, intents, download

- `seriesActions={(series) => <ChartSeriesAction>…</ChartSeriesAction>}` adds a menu to legend items and data points. Children: `ChartSeriesAction.Item` (`onSelect`, `disabled`), `.ItemIcon`, `.Intent`. The function may return a `Promise`. The argument is typed `unknown`; it is the series object that you passed in `data`, so compare it by identity or cast it to your type to read an ID. `TopList` and `XYChart` series call the prop `actions`.
- `<TimeseriesChart.Intent payload options>` adds "open in another app" to the toolbar. Pass the DQL as `dt.query`; see `intents.md`.
- The toolbar is shown on hover. `<TimeseriesChart.Toolbar hidden />` removes it. CSV download is always active in `TimeseriesChart`, `HistogramChart`, and `XYChart` (do not add the deprecated `DownloadCSV` slot). `CategoricalBarChart`, `PieChart`, `DonutChart`, `HoneycombChart`, and `TreeMap` need the `DownloadCSV` slot.

## Loading, empty and error states

| State | How |
|---|---|
| Loading | `loading` prop. Keep the previous data while refetching |
| Empty | `<Chart.EmptyState>` slot; shown when `data` is empty |
| Broken data | `<Chart.ErrorState>` slot; catches errors thrown while the chart renders |
| Query failed | Your job: the chart does not know about the query. Render a message in the same place |

`GaugeChart` and the meter bars have no empty state slot: check for a missing value yourself and do not show 0.

## Categorical and part-to-whole charts

```tsx
// ui/app/components/ErrorBreakdown.tsx
import React from 'react';
import {
  CategoricalBarChart,
  DonutChart,
  SingleValue,
  TopList,
  TreeMap,
  type CategoricalBarChartData,
} from '@dynatrace/strato-components/charts';
import { Flex } from '@dynatrace/strato-components/layouts';

const byRegion: CategoricalBarChartData[] = [
  { category: 'eu-west', value: { http4xx: 120, http5xx: 14 } },
  { category: 'us-east', value: { http4xx: 80, http5xx: 31 } },
];

const byService = [
  { team: 'Shop', service: 'checkout', errors: 31 },
  { team: 'Shop', service: 'cart', errors: 12 },
  { team: 'Core', service: 'login', errors: 7 },
];

export const ErrorBreakdown = () => (
  <Flex flexDirection="column" gap={16}>
    <CategoricalBarChart data={byRegion} layout="horizontal" groupMode="stacked">
      <CategoricalBarChart.ValueAxis label="Errors" />
      <CategoricalBarChart.CategoryAxis label="Region" />
    </CategoricalBarChart>

    <TopList data={byService} labelAccessor="service" valueAccessor="errors" />

    <DonutChart data={byService} labelAccessor="service" valueAccessor="errors">
      <DonutChart.Grouping threshold={{ type: 'number-of-slices', value: 5 }} name="Other" />
      <DonutChart.Inner>
        {({ absoluteValue }) => (
          <SingleValue data={absoluteValue} label="Errors" alignment="center" />
        )}
      </DonutChart.Inner>
    </DonutChart>

    <TreeMap
      data={byService}
      groupBy={['team', 'service']}
      valueAccessor="errors"
      labelsDisplay="all"
    />
  </Flex>
);
```

- `groupMode`: `'stacked'` (default) for contributions to a total, `'grouped'` to compare values.
- `layout` is `'vertical'` by default. Use `'horizontal'` for long category names.
- Pie and donut merge slices below 2 percent into "Other" by default. Change it with the `Grouping` slot (`relative`, `absolute`, `number-of-slices`).
- Slice labels show the percentage. `<DonutChart.Labels hidden />` removes them, `valueType="absolute"` shows values.
- `TopList` sorts descending. Pass `comparator` for another order. It scrolls when the bars do not fit into `height`.
- `TreeMap` `groupBy` with three fields uses the first as root label. `labelsDisplay` is `'none'` (default), `'nodes'`, `'clusters'`, `'clusters-and-values'`, or `'all'`.

## Single values, gauges, meter bars

```tsx
// ui/app/components/KpiRow.tsx
import React from 'react';
import {
  GaugeChart,
  MeterBarChart,
  SingleValue,
  type Timeseries,
} from '@dynatrace/strato-components/charts';
import { Flex } from '@dynatrace/strato-components/layouts';
import Colors from '@dynatrace/strato-design-tokens/colors';

export const KpiRow = ({ latency, trend }: { latency: number; trend: Timeseries[] }) => (
  <Flex gap={16}>
    <div style={{ width: 240, height: 140 }}>
      <SingleValue data={latency} label="Response time" unit="ms">
        <SingleValue.Trend value={-12} label="vs. last week" inverseTrend="color" />
        <SingleValue.Sparkline data={trend} variant="area" />
      </SingleValue>
    </div>

    <GaugeChart value={82} unit="percent" height={140}>
      <GaugeChart.Label />
      <GaugeChart.ThresholdIndicator value={90} color={Colors.Charts.Threshold.Bad.Default} />
    </GaugeChart>

    <MeterBarChart value={64} max={128} name="Memory">
      <MeterBarChart.Label>Memory</MeterBarChart.Label>
      <MeterBarChart.Value />
      <MeterBarChart.Max />
    </MeterBarChart>
  </Flex>
);
```

- `SingleValue` fills its container and has no height prop: size the wrapper.
- `Trend`: a positive `value` means upward and good. For latency or cost set `inverseTrend="color"`. The type names the color override `colorsOverride`; the documentation prose says `colorOverrides`.
- Defaults for `GaugeChart` and `MeterBarChart` are `min` 0 and `max` 100. `MultiMeterBarChart` takes `<MultiMeterBarChart.Segment name value />` children and an optional `Legend` slot; its default `max` is the sum of the segments.
- Labels appear only if you add their slots (`Label`, `Min`, `Max`, `Value`).
- `SingleValueGrid` takes an array of values or objects, with `labelAccessor`, `colorAccessor`, `prefixIconAccessor`, and the `Value`, `Trend`, and `Sparkline` slots with accessors.

## HistogramChart, HoneycombChart

DQL `range()` creates the bins. Each record has a `range` record with `start` and `end`:

```tsx
// ui/app/components/DurationHistogram.tsx
// scopes: storage:spans:read, storage:buckets:read
import React, { useMemo } from 'react';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { HistogramChart, type HistogramSeries } from '@dynatrace/strato-components/charts';

const QUERY = `fetch spans, from: now() - 1h
| fieldsAdd ms = toLong(duration) / 1000000.0
| summarize count = count(), by: { bin = range(ms, 50) }`;

type Bin = { start: number | string; end: number | string };

export const DurationHistogram = () => {
  const { data, isLoading } = useDql({ query: QUERY });

  const series = useMemo<HistogramSeries[]>(() => {
    const bins = (data?.records ?? []).flatMap((record) => {
      const bin = record?.bin as Bin | null | undefined;
      return bin
        ? [{ from: Number(bin.start), to: Number(bin.end), value: Number(record?.count) }]
        : [];
    });
    return bins.length > 0 ? [{ name: 'Spans', bins }] : [];
  }, [data]);

  return (
    <HistogramChart data={series} loading={isLoading}>
      <HistogramChart.XAxis label="Duration (ms)" />
      <HistogramChart.YAxis label="Spans" />
      <HistogramChart.Legend hidden />
    </HistogramChart>
  );
};
```

One honeycomb tile per host (fragment):

```tsx
<HoneycombChart data={hosts} valueAccessor="cpu" min={0} max={100} labelsDisplay="none" />
```

Numeric honeycomb values get colors by range, string values by category (for example `colorPalette="log-level"`). `shape` is `'hexagon'` (default), `'square'`, or `'circle'`. Custom numeric ranges (`ColoredRange[]`) still need the deprecated `colorScheme` prop: the types of `colorPalette` accept only palette names and custom palettes.

## XYChart

Each series needs `xAxisId` and `yAxisId` that match the `id` of an axis child. Without both axes, nothing is drawn.

```tsx
// ui/app/components/LoadHeatmap.tsx
import React from 'react';
import { XYChart } from '@dynatrace/strato-components/charts';

export type LoadCell = { service: string; from: string; to: string; load: number };

export const LoadHeatmap = ({ cells }: { cells: LoadCell[] }) => (
  <XYChart data={cells} height={320}>
    <XYChart.XAxis id="time" type="time" position="bottom" />
    <XYChart.YAxis id="service" type="categorical" position="left" label="Service" />
    <XYChart.RectSeries
      xAxisId="time"
      yAxisId="service"
      x0Accessor="from"
      x1Accessor="to"
      y0Accessor="service"
      valueAccessor="load"
      valueAccessorLabel="Load"
      valueMin={0}
      valueMax={100}
      colorPalette="blue-steel"
    />
  </XYChart>
);
```

| Series | Required accessors |
|---|---|
| `LineSeries` | `x0Accessor`, `y0Accessor`, `seriesIdAccessor`, `nameAccessor`; `x1`/`y1` for ranges |
| `DotSeries` | `x0Accessor`, `y0Accessor`, `nameAccessor`; `shape` |
| `AreaSeries` | `x0` and `y1` for an area; add `y0` for a band. Several series stack |
| `BarSeries` | Vertical: `x0` and `y1`. Horizontal: `y0` and `x1`. `variant`: `single`, `stack`, `group` |
| `RectSeries` | `x0`, `y0`, `valueAccessor`; `x1`/`y1` unless the axis is categorical |

- Axis `type`: `numerical`, `log`, `time`, `categorical`. Only the first axis at each position is visible, four in total.
- `group` needs a categorical primary axis. `stack` needs a non-categorical growth axis.
- `gapPolicy` belongs to the axis and works for lines only.
- `disableZoom`, `disablePan`, `initialZoom`, and `infiniteZoom` are props of `XAxis`.
- With several series slots, the legend shows only the first one.
- The tooltip function gets `linePayload`, `areaPayload`, and so on. Return `undefined` for the default tooltip, `null` for none. `XYChart.CustomTooltip` is deprecated.

## Annotations

Show deployments or problems on a chart's time axis. `start` and `end` are `Date` objects (fragment):

```tsx
<TimeseriesChart data={data}>
  <TimeseriesChart.Annotations>
    <TimeseriesAnnotations.Track label="Deployments">
      {deployments.map(({ version, start, end }) => (
        <TimeseriesAnnotations.Marker key={version} title={version} symbol="D" start={start} end={end} />
      ))}
    </TimeseriesAnnotations.Track>
  </TimeseriesChart.Annotations>
</TimeseriesChart>
```

`HistogramAnnotations` and `XYChartAnnotations` do the same for the other charts. `AnnotationsChart` with `AnnotationsChart.Track` and `AnnotationsChart.Marker` stands alone. A marker without `end` is a point. `priority` decides which marker is on top. Annotations are hidden below 160 px chart height.

## Shared configuration

Each main chart has a `…Config` provider, for example `TimeseriesChartConfig`, `XYChartConfig`, `DonutChartConfig`. It takes `value`: an object, or the string from `ref.current.getConfig()`. Props on the chart win over the provider. Use it for consistent defaults or to restore a user's view. Custom tooltip functions are not part of the exported configuration.

## Deprecated APIs

| Deprecated | Use |
|---|---|
| `ChartInteractions`, `ChartToolbar` components | `<Chart>.Zoom`, `.Pan`, `.Select`, `.Toolbar` slots |
| `data={{ slices }}` in pie and donut | `ChartData` with `labelAccessor`, `valueAccessor` |
| Hierarchical `tree` data in `TreeMap` | Flat `data` with `groupBy` |
| `HoneycombTile…Data` types, `colorScheme` | `ChartData`, `valueAccessor`, `colorPalette` |
| `TimeseriesUnit`, `CategoricalUnit`, `SingleValueUnit` | `string \| Unit` |
| `_ChartTooltip` and other underscore tooltip parts | `ChartTooltip` |
| Imports from `@dynatrace/strato-components-preview/charts` | `@dynatrace/strato-components/charts` |

## Sources

- https://developer.dynatrace.com/design/data-visualizations/charts/ (all component pages, ChartColoring, ChartInteractions, ChartStates, ShareChartConfig, convertToTimeseries)
- https://developer.dynatrace.com/develop/guides/visualize-data-in-apps/prepare-histogram-data/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1, `@dynatrace-sdk/units` 1.5.0, and `@dynatrace-sdk/react-hooks` 1.15.4.
