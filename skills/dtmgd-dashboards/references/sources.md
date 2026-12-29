# Sources and open questions

Checked in December 2026. Every page below has a Markdown version: append `.md`
to the URL. Base: `https://docs.dynatrace.com/managed/`.

## Official pages

| Topic | Path |
|---|---|
| Dashboards API | [reference/api-config-v1/dashboards](https://docs.dynatrace.com/managed/reference/api-config-v1/dashboards) |
| Tiles in the UI | [available-tiles](https://docs.dynatrace.com/managed/observe/dashboards/concepts-and-reference/available-tiles) |
| Dashboard settings | [dashboard-settings](https://docs.dynatrace.com/managed/observe/dashboards/concepts-and-reference/dashboard-settings) |
| Scope and refresh | [how-dashboards-scope-and-refresh-data](https://docs.dynatrace.com/managed/observe/dashboards/concepts-and-reference/how-dashboards-scope-and-refresh-data) |
| Dynamic filters | [add-dynamic-filters-to-a-dashboard](https://docs.dynatrace.com/managed/observe/dashboards/build-dashboards/add-dynamic-filters-to-a-dashboard) |
| Sharing | [share-a-dashboard](https://docs.dynatrace.com/managed/observe/dashboards/share-and-organize/share-a-dashboard) |
| Data Explorer visualization settings | [visualization-settings](https://docs.dynatrace.com/managed/observe/explorer-classic/visualization-settings) |
| Data Explorer advanced mode | [explorer-advanced-query-editor](https://docs.dynatrace.com/managed/observe/explorer-classic/explorer-advanced-query-editor) |
| Metric selector | [metric-selector](https://docs.dynatrace.com/managed/reference/api-environment-v2/metrics/metric-selector) |
| Metric expressions | [metric-expressions](https://docs.dynatrace.com/managed/reference/api-environment-v2/metrics/metric-expressions) |
| Built-in metrics | [built-in-metrics](https://docs.dynatrace.com/managed/observe/metrics-classic/built-in-metrics) |
| Entity selector | [entity-selector](https://docs.dynatrace.com/managed/reference/api-environment-v2/monitored-entities/entity-selector) |
| Problem selector | [problems-get](https://docs.dynatrace.com/managed/reference/api-environment-v2/problems/problems-get) |
| Timeframe expressions | [ui-timeframe-selector](https://docs.dynatrace.com/managed/adopt/dynatrace-ui/ui-timeframe-selector) |
| Monaco | [configuration](https://docs.dynatrace.com/managed/operate/configuration) |

Tile sub-models are not on the public Managed pages. They come from the OpenAPI
document behind each cluster's own API Explorer (Configuration API v1). That
version is authoritative for that cluster.

## Evidence base

- Configuration API v1 and Environment API v2 OpenAPI documents of a Managed cluster
- 45 dashboard exports with 1,420 tiles, used only for structural patterns. No
  names, IDs, or addresses from them are included
- `metricExpressions` derivation compared with 554 exported Data Explorer
  tiles: 499 identical. Most others differ in filter order, or hold tables and
  honeycombs that the UI folds

## Where sources disagree

| Topic | Documentation or model | Exports |
|---|---|---|
| `metric`, `filterBy`, `splitBy` in a query | Required | `null` in advanced queries |
| `nameSize` | `small`, `medium`, `large` | Also `null` and empty string |
| Markdown length | 1,000 characters | One tile with more than 2,000 |
| `LOG_QUERY` | Log tile in the UI docs, not in the API enum | Present |
| `problemSelector` | No `entityId` criterion | `entityId("…")` |

Prefer the documented form in new tiles. Preserve the exported form when editing.

## Not verified

- Whether the server regenerates missing or stale `metricExpressions`
- The full grammar of `timeframe` strings and SLO `metric` options
- Valid `filtersPerEntityType` keys beyond the observed ones
- Maximum number of tiles or payload size
- Server acceptance of the templates in `assets/`; they passed offline checks only

## Refreshing the data files

`assets/builtin-metrics.tsv` lists keys, units, and aggregations from the public
built-in metrics pages. Newer clusters may have more keys.

`assets/dashboard-model.json` holds, for each schema, required properties, types,
and enums. If a cluster upgrade adds tile types or properties, compare it with
that cluster's OpenAPI document. Do not store the document's `servers` entry; it
contains the cluster address and environment ID.
