---
name: dtmgd-dashboards
description: >-
  Design, generate, modify, review, and validate dashboards for Dynatrace
  Managed (Dashboards Classic). USE FOR: dashboard JSON with
  dashboardMetadata and tiles; Configuration API v1 /dashboards payloads;
  DATA_EXPLORER, MARKDOWN, HEADER, SLO, OPEN_PROBLEMS, HOSTS, SERVICES tiles;
  metric selectors, thresholds, and visualization settings on tiles; tile
  bounds and layout; management zone, timeframe, and dynamic filters; service
  health, infrastructure, SLO, and executive dashboards; reviewing or
  extending an exported dashboard; Monaco dashboard templates; empty tiles or
  rejected uploads. Trigger on "Dynatrace Managed dashboard", "classic
  dashboard", "Data Explorer tile", or JSON containing tileType. DO NOT USE
  FOR: latest Dynatrace (SaaS) dashboards or notebooks with DQL, Grail,
  variables, or a tiles/layouts map (use dt-app-dashboards), DQL (use
  dynatrace-dql), or querying a Managed cluster from the CLI (use dtmgd).
---

# Dynatrace Managed dashboards (Classic)

Dynatrace Managed dashboards are JSON documents with `dashboardMetadata` and a
`tiles` **array** placed by pixel `bounds`. Charts use **metric selectors**.
There is no Grail, no DQL, no `$variables`, and no tiles/layouts map.

Statements in the references carry an evidence label:

| Label | Meaning |
|---|---|
| **[Doc]** | Official Managed documentation or the Configuration API model |
| **[Observed]** | Seen in real exports, not documented; may change between versions |
| **[Advice]** | Design recommendation, not a product rule |
| **[Varies]** | Depends on cluster version or environment; check before relying on it |

## Before you start

Classify the request, then load only what it needs.

| Request | Read |
|---|---|
| Create a dashboard | [design.md](references/design.md), [metric-queries.md](references/metric-queries.md), then a template below |
| Modify or extend | [dashboard-json.md](references/dashboard-json.md), [tiles.md](references/tiles.md), and [metric-queries.md](references/metric-queries.md) when a metric tile is added or changed |
| Review or fix | [review-and-troubleshooting.md](references/review-and-troubleshooting.md) |
| Validate against or upload to a cluster, Monaco | [api-and-deployment.md](references/api-and-deployment.md) |
| Request mentions DQL, Grail, variables, or a SaaS feature | [managed-vs-saas.md](references/managed-vs-saas.md) |

Establish these inputs. Take them from the request or files when possible. Ask
only when the answer changes the design; otherwise state an assumption or leave
a `REPLACE_*` placeholder and list it.

| Input | If missing |
|---|---|
| Audience and the question the dashboard answers | Assume an operations team triaging health; say so |
| Scope: management zone, tags, or entities | Dashboard-level management zone placeholder; `null` when the request targets named entities, because a wrong zone would hide them |
| What "application" means: backend services or a web/mobile application (RUM) | Assume services; name RUM tiles as an option |
| Owner | `REPLACE_OWNER`; the field is mandatory |
| Metric keys that are not `builtin:` | Never guess. Ask, or give the lookup request |
| Entity, SLO, and management zone IDs | Never guess. Placeholder plus lookup request |
| Thresholds | Propose values labelled as examples |
| Delivery: UI upload, API, or Monaco | Plain JSON that works for UI and API |

## Create

1. Turn the goal into two to five questions, and each question into a metric,
   dimension, and visualization ([design.md](references/design.md)).
2. Confirm every metric key. Search
   [builtin-metrics.tsv](assets/builtin-metrics.tsv) (key, unit, aggregations),
   for example `grep "host.disk" assets/builtin-metrics.tsv`. Do not load the
   whole file.
3. Start from the closest template and remove what the user did not ask for:
   - [minimal-dashboard.json](assets/minimal-dashboard.json): one header, one chart
   - [service-health-dashboard.json](assets/service-health-dashboard.json):
     response time, throughput, failures
   - [infrastructure-dashboard.json](assets/infrastructure-dashboard.json):
     hosts in one management zone
4. Prefer scope at dashboard level (`dashboardFilter`) over IDs in each tile.
5. Lay out on the 38 px grid, status first, diagnostics below.
6. Leave `metricExpressions` as `[]` and let `--fill-expressions` write it.
7. Validate, then deliver with the assumptions and placeholders listed.

## Modify

1. Work from a fresh export of the current dashboard. Keep the original file.
2. Parse it and append or edit only the requested tiles. Do not retype,
   reorder, reformat, or "clean up" anything else, including properties you do
   not recognize.
3. Place new tiles in free space: `top` = the largest `top + height` in use. If
   the user wants them elsewhere, move the tiles below down by the inserted
   height. Change only their `bounds.top`, and list the moved tiles. A requested
   position implies this move, even with "do not touch anything else".
4. Match existing conventions: tile sizes, title style, colours, filters. The
   file's convention wins over general advice unless it makes a value misleading.
5. In tiles whose query you add or change, set `metricExpressions` to `[]` and
   run `--fill-expressions`. It leaves all other tiles alone.
6. Run the validator with `--baseline`. It lists each added, edited, moved, and
   removed tile; confirm that only intended ones appear. Report issues you noticed elsewhere; do not fix them unasked.

## Review

Run the validator first, then judge what a script cannot. Follow
[review-and-troubleshooting.md](references/review-and-troubleshooting.md) and
report findings by severity with the tile, the evidence, the effect on the
reader, and a concrete fix.

## Rules models get wrong

- **Never invent** metric keys, entity IDs, tile types, or JSON properties. If
  something is not in the references or the user's files, say it is unverified.
- `DTAQL` is a user-session query (USQL) tile. It does not accept DQL.
- `LOG_QUERY` appears in exports but not in the public tile enum. Preserve it;
  do not author it. Create such tiles in the UI.
- A Data Explorer query sets exactly one of `metric` (builder) or
  `metricSelector` (advanced). Keep the other as `null`.
- Response time metrics are in **microseconds**. Thresholds apply in the unit
  selected in `unitTransform`, so set the unit first.
- Averaging a rate metric over services weights an idle service like a busy
  one. For an overall failure rate, divide error count by request count.
- `percentile(N)` works only for metrics that offer it, such as
  `builtin:service.response.time`. Host CPU offers avg, max, and min.
- Colour rules on a tile are three values. Ascending means high is bad;
  descending means low is bad. If the user gives one limit, omit `value` in the
  unused rule. Tile colours never send an alert.
- Management zone and entity IDs differ per environment. Matching names is not
  enough when copying a dashboard.
- Dynamic filters offer a fixed set of keys. They are not free-form variables.
- JSON that parses, or passes the offline validator, is **not** server-validated.

## Validate

Standard library Python 3 only; the script never contacts Dynatrace.

```bash
python3 scripts/validate_dashboard.py dashboard.json --mode create --fill-expressions
```

```bash
python3 scripts/validate_dashboard.py new.json --baseline original.json
```

Unresolved `REPLACE_*` placeholders are errors, because the file cannot be
uploaded yet. While they are expected, add `--allow-placeholders` and list them
for the user. WARN lines need a fix or an explanation; INFO lines are context.
The bundled metric catalogue shows that a key is documented, not that this
environment has data for it.

Report validation at the level actually reached:

1. **Syntax**: the JSON parses.
2. **Offline model**: the script reports no errors; explain remaining warnings.
3. **Server**: `POST /dashboards/validator` returned 204. This is a live call;
   make it only when the user asks for it and provides access.
4. **Data**: the user or a query confirmed that tiles show data.

Do not upload, overwrite, or delete a dashboard without explicit approval.

## Deliver

- The complete JSON file, or for an edit the changed file plus the tiles added, edited, and moved
- Placeholders and assumptions, each with how to resolve it
- Validation level reached, and what remains unverified
- For designs: one or two sentences on why the layout answers the question

## References

- [dashboard-json.md](references/dashboard-json.md): document structure, metadata, filters, bounds
- [tiles.md](references/tiles.md): tile types, properties, tile examples
- [metric-queries.md](references/metric-queries.md): Data Explorer, metric selectors, filters, common metrics
- [design.md](references/design.md): visualization choice, layout, thresholds, dashboard patterns
- [review-and-troubleshooting.md](references/review-and-troubleshooting.md): review checklist, symptoms, corrections
- [api-and-deployment.md](references/api-and-deployment.md): UI upload, API, permissions, Monaco
- [managed-vs-saas.md](references/managed-vs-saas.md): SaaS-only features and Managed alternatives
- [sources.md](references/sources.md): official pages, evidence base, open questions
