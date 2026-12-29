# Geo maps

How to show locations, regions, and connections on a map with `@dynatrace/strato-geo`. Full prop lists: `strato-api/MapView.md` and `strato-api/<Layer>.md`.

## Contents

[Setup](#setup) | [Choose a layer](#choose-a-layer) | [Points on a map](#points-on-a-map) | [Regions by value](#regions-by-value) | [Connections](#connections) | [Colors and legends](#colors-and-legends) | [View state and interactions](#view-state-and-interactions) | [Rules and gotchas](#rules-and-gotchas) | [Sources](#sources)

## Setup

- Install `@dynatrace/strato-geo`. It is a separate package with one entry point: import everything from `@dynatrace/strato-geo`, without subpaths. Version 4 needs React 19 and is ESM only.
- Install its peer dependencies too, among them `@dynatrace-sdk/client-settings` and `@dynatrace-sdk/client-platform-management-service`.
- `MapView` reads the tenant settings (schema `builtin:geo-settings`) for disputed borders and a possible disabled state. Add the scope `settings:objects:read`. The page does not name the scope; it follows from the settings SDK. If the admin has disabled maps, `MapView` shows a message in place of the map.
- `MapViewProvider` sets these values yourself (`countryCode`, `displayWorldMap`), for example in tests.

## Choose a layer

| Layer | Shows | Data |
|---|---|---|
| `DotLayer` | Places as shapes or icons | `{ latitude, longitude, … }[]` |
| `BubbleLayer` | Places with a value as size | The same, plus `radius={(item) => number}` |
| `ChoroplethLayer` | Countries or states colored by value | Records with an ISO 3166-2 region code, `regionAccessor` |
| `ConnectionLayer` | Lines between places | `{ path: Location[] }[]` |
| `BaseLayer` | Which countries and states are drawn | `include`, `exclude` |

Layers are children of `MapView`. Later children are drawn on top. A bar chart or `TopList` compares values better than a map: use a map only if the location matters.

## Points on a map

```tsx
// ui/app/components/LocationsMap.tsx
import React from 'react';
import { ChartTooltip } from '@dynatrace/strato-components/charts';
import { BubbleLayer, MapView, ThresholdLegend, type Location } from '@dynatrace/strato-geo';
import Colors from '@dynatrace/strato-design-tokens/colors';

export type Site = Location & { name: string; users: number; errorRate: number };

export const LocationsMap = ({ sites, loading }: { sites: Site[]; loading: boolean }) => (
  <MapView height={400} loading={loading}>
    <BubbleLayer
      data={sites}
      radius={(site) => site.users}
      radiusRange={[8, 40]}
      color="legend"
      valueAccessor="errorRate"
    >
      <BubbleLayer.Tooltip>
        {({ color, data }) => {
          const site = data as Site; // the slot types the item only as Location
          return (
            <ChartTooltip.SeriesItem color={color} name={site.name} value={`${site.errorRate} %`} />
          );
        }}
      </BubbleLayer.Tooltip>
    </BubbleLayer>
    <ThresholdLegend
      ranges={[
        { from: 0, to: 2, color: Colors.Charts.Threshold.Good.Default },
        { from: 2, to: Infinity, color: Colors.Charts.Threshold.Bad.Default },
      ]}
    />
  </MapView>
);
```

- `BubbleLayer` `scale` is `'linear'` (default), `'log'`, or `'none'`. With a scale, `radius` returns the value and `radiusRange` (default `[10, 100]` px) sets the sizes. With `'none'`, `radius` is the size in pixels (default 12).
- `sizeInterpolation` is `'zoom'` or `'fixed'`: whether bubbles grow with the zoom level.
- `DotLayer` takes `shape` (`pin` by default, or `circle`, `square`, `diamond`, `heart`, `cross`, `star`, `triangle`, a character, or a Strato icon), `shapeSize` (32 px), `background`, and `bearing` (0 to 360).

## Regions by value

```tsx
// ui/app/components/CountryMap.tsx
import React from 'react';
import { BaseLayer, ChoroplethLayer, MapView, SequentialLegend } from '@dynatrace/strato-geo';

export type CountryStat = { country: string; sessions: number };

export const CountryMap = ({ stats }: { stats: CountryStat[] }) => (
  <MapView height={400}>
    <BaseLayer exclude={['AQ']} />
    <ChoroplethLayer
      data={stats}
      regionAccessor="country"
      color="legend"
      valueAccessor="sessions"
    />
    <SequentialLegend min={0} colorPalette="blue-steel" />
  </MapView>
);
```

Codes: `'DE'` for a country, `'ES-MD'` for a state. In `BaseLayer`, `'*'` means all countries and `'ES-*'` all states of Spain. `getAllCountries()` returns the known countries.

## Connections

A route on the map (fragment):

```tsx
<ConnectionLayer
  data={[{ path: [{ latitude: 48.3, longitude: 14.3 }, { latitude: 42.4, longitude: -71.1 }] }]}
  curve="smooth"
  line="dashed"
  directionIndicator="end"
  thickness={3}
/>
```

`curve` is `'linear'` (default) or `'smooth'`, `line` is `'solid'` (default) or `'dashed'`, and `thickness` goes from 1 to 64 (default 2). The documentation prose names `connectionIndicator` and the curve value `line`; the types have `directionIndicator` and `linear`.

## Colors and legends

- `color` on a layer is a CSS color, or a function of the data item.
- `color="legend"` with `valueAccessor` takes colors from the legend. Only one legend per map; it colors all layers with `color="legend"`.

| Legend | Value | Configuration |
|---|---|---|
| `SequentialLegend` | Number | `colorPalette`, `min`, `max`; equal steps |
| `ThresholdLegend` | Number | `ranges`: `{ from, to, color }[]`. `Infinity` is allowed. The prose says `min` and `max`; the types and examples use `from` and `to` |
| `CategoricalLegend` | String | `colorPalette`: palette name, colors, or `{ category: color }` |

## View state and interactions

- `initialViewState={{ longitude, latitude, zoom }}` for the start position (zoom 0 to 22). For a controlled map, use the view state props with `onViewStateChange`.
- Slots: `<MapView.Zoom />` enables zoom, `<MapView.Toolbar />` configures the toolbar, `<MapView.DownloadCSV />` adds the CSV download of all layers, `<MapView.ErrorState>` sets the error text.
- The ref offers `zoomIn()`, `zoomOut()`, `zoomToFit()`, `reset()`, and `downloadData()`.
- **Deprecated**: `ChartInteractions` (use `MapView.Zoom`), and `Tooltip`, `TooltipAtoms`, and `ChartTooltip` from this package (use `ChartTooltip` from `@dynatrace/strato-components/charts`).

## Rules and gotchas

- Set `height`. Without it the map has no size. The width follows the parent.
- Coordinates are numbers. Convert strings, and drop records without coordinates.
- Browsers limit the number of WebGL contexts. Do not show many maps on one page. When a context is lost, `MapView` shows a message with a refresh button.
- Hide a tooltip with `<DotLayer.Tooltip hidden />`. The render function of `BubbleLayer` gets the closest bubble and the nearby ones; other layers get one item.
- A map is not accessible to all users. Offer the same data in a table.

## Sources

- https://developer.dynatrace.com/design/data-visualizations/geo-maps/ (MapView with sub-pages, BaseLayer, BubbleLayer, ChoroplethLayer, ConnectionLayer, DotLayer)

Verified 2026-12-28 against `@dynatrace/strato-geo` 4.3.1 and `@dynatrace/strato-components` 3.20.1.
