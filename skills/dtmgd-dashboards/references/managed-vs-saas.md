# Managed and SaaS

Latest Dynatrace dashboards (SaaS, Grail) and Dashboards Classic are different
products with incompatible JSON. Dashboards Classic also exists on SaaS, so
"classic" in SaaS material is often relevant, but confirm it in the Managed docs.

## Recognize the format

| | Managed, Dashboards Classic | Latest Dynatrace |
|---|---|---|
| Top level | `dashboardMetadata`, `tiles` | `version`, `variables`, `tiles`, `layouts` |
| `tiles` | Array | Object keyed by ID |
| Position | `bounds` in pixels | `layouts` in grid units |
| Queries | Metric selector, USQL | DQL |
| API | `/api/config/v1/dashboards` | Document service |
| Viewer filters | Management zone, dynamic filters | Variables, segments |

## Requests that need another solution

Say that the feature is not available in Managed dashboards, explain in one
sentence why, and offer the alternative. Do not translate silently.

| Asked for | On Managed |
|---|---|
| DQL tile, `fetch logs`, `timeseries` | Metric selector in `DATA_EXPLORER`. To count log events, a log metric that the user creates first; ask for its key. For log lines, a log tile created in the UI |
| Variables such as `$Service` | A dynamic filter on a service tag (needs such a tag), or one dashboard per management zone. No filter selects by service name |
| Segments, buckets | Management zones, tags |
| Code tile with JavaScript | No equivalent. Compute outside and ingest as a custom metric |
| Joining logs, spans, and metrics in one tile | Separate tiles side by side; metric expressions for arithmetic on metrics |
| Davis CoPilot or forecasting in a tile | Not available as a tile. `:timeshift(-1w)` gives a comparison with the past; do not call it a forecast |
| Notebooks | Markdown tiles and links |
| `dtctl` | Configuration API v1 or Monaco |

`DTAQL` is the tile for user-session queries (USQL). USQL reads session data
only and is unrelated to DQL.

## Converting a SaaS dashboard

1. List each tile's question, not its query.
2. Map the DQL metric to a `builtin:` key from the Managed catalogue. Names such
   as `dt.host.cpu.usage` are Grail names and differ from
   `builtin:host.cpu.usage`.
3. Rebuild the tile and layout. Report tiles without an equivalent.
4. Have the user compare one or two values; aggregation can differ.
