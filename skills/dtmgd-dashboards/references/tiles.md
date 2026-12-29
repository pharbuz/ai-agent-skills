# Tile types

- [Choosing a tile](#choosing-a-tile)
- [Tile models](#tile-models)
- [Static tiles](#static-tiles)
- [Problems and SLOs](#problems-and-slos)
- [Entity health tiles](#entity-health-tiles)
- [Data Explorer tile](#data-explorer-tile)
- [Tiles to preserve, not author](#tiles-to-preserve-not-author)

Examples are **single tiles** for the `tiles` array, not complete payloads.
Complete dashboards are in [assets](../assets/).

## Choosing a tile

| Need | Tile |
|---|---|
| Any metric as chart, value, ranking, table | `DATA_EXPLORER` |
| Is anything broken now? | `OPEN_PROBLEMS` |
| Status against an objective | `SLO` |
| Health of a group of hosts or services | `HOSTS`, `SERVICES` |
| One service, database, or host | `SERVICE_VERSATILE`, `DATABASE`, `HOST` |
| Section title | `HEADER` |
| Explanation, links, runbooks | `MARKDOWN` |
| Logo or diagram | `IMAGE` |
| User sessions with USQL | `DTAQL` |

## Tile models

**[Doc]** All types have the shared properties from
[dashboard-json.md](dashboard-json.md#properties-shared-by-all-tiles). Extra
properties depend on the type:

| Extra properties | Tile types |
|---|---|
| none | `HEADER`, `PURE_MODEL`, `DOCKER`, `NETWORK`, `NETWORK_MEDIUM`, `APPLICATIONS_MOST_ACTIVE`, `UEM_ACTIVE_SESSIONS`, `DCRUM_SERVICES` |
| `markdown` | `MARKDOWN` |
| `image` | `IMAGE` |
| `entitySelector`, `problemSelector`, `useBackgroundColor` | `OPEN_PROBLEMS` |
| `filterConfig`, `chartVisible` | `HOSTS`, `SERVICES`, `APPLICATIONS`, `DATABASES_OVERVIEW`, `SYNTHETIC_TESTS` |
| `assignedEntities`, `metric` | `SLO`, `HOST`, `PROCESS_GROUPS_ONE`, `RESOURCES`, `APPLICATION_WORLDMAP`, `THIRD_PARTY_MOST_ACTIVE`, `UEM_CONVERSIONS_PER_GOAL` |
| `assignedEntities`, `metric`, `excludeMaintenanceWindows` | `SYNTHETIC_SINGLE_WEBCHECK` |
| `assignedEntities` | `SERVICE_VERSATILE`, `DATABASE`, `APPLICATION`, `MOBILE_APPLICATION`, `CUSTOM_APPLICATION`, `SYNTHETIC_HTTP_MONITOR`, `SYNTHETIC_SINGLE_EXT_TEST`, `SESSION_METRICS`, `USERS`, `BOUNCE_RATE`, `UEM_KEY_USER_ACTIONS`, `UEM_JSERRORS_OVERALL`, `UEM_CONVERSIONS_OVERALL`, `DEM_KEY_USER_ACTION`, `APPLICATION_METHOD`, `DEVICE_APPLICATION_METHOD`, `VIRTUALIZATION`, `AWS`, `LOG_ANALYTICS`, `OPENSTACK`, `OPENSTACK_AV_ZONE`, `OPENSTACK_PROJECT` |
| `queries`, `visualConfig`, … | `DATA_EXPLORER` |
| `query`, `type`, `customName`, `limit`, `timeFrameShift`, `visualizationConfig` | `DTAQL` |
| `filterConfig` | `CUSTOM_CHARTING` (legacy) |

`assignedEntities` holds environment-specific IDs. Types listed here exist in
the API model; whether a tile shows data depends on the monitored technology.

## Static tiles

```json
{
  "name": "Status now",
  "nameSize": null,
  "tileType": "HEADER",
  "configured": true,
  "bounds": { "top": 0, "left": 0, "width": 1216, "height": 38 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false
}
```

```json
{
  "name": "Markdown",
  "nameSize": null,
  "tileType": "MARKDOWN",
  "configured": true,
  "bounds": { "top": 38, "left": 0, "width": 608, "height": 152 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "markdown": "## Checkout\nOwner: **Payments team**\n\n- [New hosts](#newhosts;gtf=-2h;gf=all)\n- [Runbook](https://wiki.example.com/checkout)"
}
```

- Markdown supports headings, bold, lists, line breaks, horizontal rules, and
  links **[Doc]**. Do not assume HTML or tables.
- The documented limit is 1,000 characters. A longer tile was found in an
  export **[Observed]**, so enforcement may differ; stay below the limit.
- Links into the same environment should be relative: the part of the URL after
  the domain. Absolute links embed the host and environment ID.
- Images: JPG, GIF, PNG, WEBP, TIFF, BMP, SVG. Exports hold a data URI in
  `image` (250,000 characters at most). External URLs need an allowlist entry
  in the settings **[Doc]**.

## Problems and SLOs

```json
{
  "name": "Open availability problems",
  "nameSize": null,
  "tileType": "OPEN_PROBLEMS",
  "configured": true,
  "bounds": { "top": 38, "left": 0, "width": 304, "height": 152 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "entitySelector": null,
  "problemSelector": "severityLevel(\"AVAILABILITY\"),underMaintenance(false)",
  "useBackgroundColor": true
}
```

With `useBackgroundColor` the tile is red when problems are open and green
otherwise. Documented criteria include `severityLevel`, `impactLevel`,
`affectedEntities`, `impactedEntities`, `rootCauseEntity`,
`affectedEntityTypes`, `managementZones`, `managementZoneIds`, `entityTags`,
`underMaintenance`, and `text` (30 characters at most). Exports also contain
`entityId(…)`, which is not documented; use `affectedEntities` in new tiles.

```json
{
  "name": "Service-level objective",
  "nameSize": null,
  "tileType": "SLO",
  "configured": true,
  "bounds": { "top": 38, "left": 304, "width": 304, "height": 152 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "assignedEntities": ["REPLACE_SLO_ID"],
  "metric": "METRICS=true;LEGEND=true;PROBLEMS=true;decimals=2;customTitle=Checkout availability;"
}
```

For `SLO`, `assignedEntities` is the SLO ID and `metric` is a list of display
options **[Observed]**. The API describes `metric` only as a string, so copy an
option you need from a tile configured in the UI. The SLO must exist first;
list SLOs with `GET /api/v2/slo`.

## Entity health tiles

```json
{
  "name": "Service health",
  "nameSize": null,
  "tileType": "SERVICES",
  "configured": true,
  "bounds": { "top": 38, "left": 608, "width": 304, "height": 304 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "chartVisible": true,
  "filterConfig": {
    "type": "SERVICE",
    "customName": "Service health",
    "defaultName": "Service health",
    "chartConfig": {
      "legendShown": true,
      "type": "TIMESERIES",
      "series": [],
      "resultMetadata": {}
    },
    "filtersPerEntityType": {
      "SERVICE": { "AUTO_TAGS": ["REPLACE_TAG"] }
    }
  }
}
```

- `filterConfig: null` or an empty `filtersPerEntityType` shows everything the
  management zone allows.
- `type` matches the tile: `SERVICE` for `SERVICES`, `HOST` for `HOSTS`,
  `WEB_CHECK` for `SYNTHETIC_TESTS` **[Observed]**.
- Filter keys seen: `AUTO_TAGS`, `NAME`, `SERVICE_TO_PG` for services;
  `AUTO_TAGS`, `HOST_HOST_GROUPS` for hosts **[Observed]**. The API does not
  list valid keys. For other filters, configure one tile in the UI and copy it.

`APPLICATIONS` has the same model; exports hold `filterConfig: null`.

Tiles for one entity need its ID. Replace `tileType` and the ID for `HOST`,
`DATABASE`, or `APPLICATION`. For `HOST`, leave out the optional `metric`; its
values are not documented:

```json
{
  "name": "Service or request",
  "nameSize": null,
  "tileType": "SERVICE_VERSATILE",
  "configured": true,
  "bounds": { "top": 342, "left": 0, "width": 304, "height": 304 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "assignedEntities": ["REPLACE_SERVICE_ID"]
}
```

## Data Explorer tile

`DATA_EXPLORER` covers most needs. Query rules are in
[metric-queries.md](metric-queries.md).

```json
{
  "name": "Response time (p90)",
  "nameSize": null,
  "tileType": "DATA_EXPLORER",
  "configured": true,
  "bounds": { "top": 342, "left": 304, "width": 304, "height": 304 },
  "tileFilter": { "timeframe": null, "managementZone": null },
  "isAutoRefreshDisabled": false,
  "customName": "Response time (p90)",
  "queries": [
    {
      "id": "A",
      "metric": null,
      "metricSelector": "builtin:service.response.server:splitBy():percentile(90)",
      "spaceAggregation": "AUTO",
      "timeAggregation": "DEFAULT",
      "splitBy": [],
      "filterBy": null,
      "rate": "NONE",
      "enabled": true
    }
  ],
  "visualConfig": {
    "type": "SINGLE_VALUE",
    "global": {},
    "rules": [
      {
        "matcher": "A:",
        "unitTransform": "MilliSecond",
        "valueFormat": "0",
        "properties": { "color": "DEFAULT", "seriesType": null, "alias": "p90" },
        "seriesOverrides": []
      }
    ],
    "axes": { "xAxis": { "displayName": "", "visible": true }, "yAxes": [] },
    "heatmapSettings": { "yAxis": "VALUE" },
    "singleValueSettings": {
      "showTrend": true,
      "showSparkLine": true,
      "linkTileColorToThreshold": true
    },
    "thresholds": [
      {
        "axisTarget": "LEFT",
        "queryId": "A",
        "visible": true,
        "rules": [
          { "value": 0, "color": "#7dc540" },
          { "value": 500, "color": "#f5d30f" },
          { "value": 1000, "color": "#dc172a" }
        ]
      }
    ]
  },
  "queriesSettings": { "resolution": "" },
  "metricExpressions": [
    "resolution=Inf&(builtin:service.response.server:splitBy():percentile(90)):limit(100):names",
    "resolution=null&(builtin:service.response.server:splitBy():percentile(90))"
  ]
}
```

`visualConfig` essentials **[Doc]** unless marked:

| Property | Notes |
|---|---|
| `type` | `GRAPH_CHART`, `STACKED_AREA`, `STACKED_COLUMN`, `SINGLE_VALUE`, `TOP_LIST`, `TABLE`, `PIE_CHART`, `HONEYCOMB`, `HEATMAP`, `HISTOGRAM` (recent versions **[Varies]**) |
| `rules[]` | One per query. `matcher` is the query ID plus colon, `"A:"` **[Observed]** |
| `rules[].unitTransform` | `auto`, or a unit ID such as `MilliSecond`, `Second`, `Percent`, `GibiByte`, `MegaByte`. Observed in tiles: `auto`, `Second`, `Percent`, `%`, `Kilo`, `TB`, `none`. The other IDs come from the unit enum of the legacy chart model, so check the first tile in the UI **[Varies]**. Leave percentages, bytes, and bit/s on `auto` |
| `rules[].valueFormat` | `auto`, or digits such as `0` and `0.00`; exports also contain the comma form `0,00` **[Observed]** |
| `rules[].properties.seriesType` | `LINE`, `AREA`, `COLUMN`, `STACKED_AREA`, `STACKED_COLUMN` |
| `rules[].properties.color` | A theme name (`DEFAULT`, `BLUE`, `GREEN`, `RED`, …) |
| `rules[].seriesOverrides[]` | `{ "name", "color" }` with a hex colour for one series |
| `axes.yAxes[]` | `min` and `max` are strings, `"AUTO"` or a number in quotes; `queryIds` must name existing queries |
| `thresholds[]` | `rules` of `{ value, color }`. Leave the array empty when there is no meaningful limit |
| `singleValueSettings` | `showTrend`, `showSparkLine`, `linkTileColorToThreshold` |
| `honeycombSettings` | `showHive`, `showLegend`, `showLabels` |
| `tableSettings` | `hiddenColumns`, `isThresholdBackgroundAppliedToCell` |
| `graphChartSettings` | `connectNulls`; keep `false` so gaps stay visible |

## Tiles to preserve, not author

- `LOG_QUERY`: in exports, outside the public enum. Create in the UI.
- `CUSTOM_CHARTING`: legacy. Use `DATA_EXPLORER` for new tiles.
- `SCALABLE_LIST`: marked internal in the API model.
- Any type or property you do not recognize in a user's file.
