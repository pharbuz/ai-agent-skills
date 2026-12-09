# Segments

Load this file to design, create, review or debug segments, their includes,
variables, permissions, or their effect on DQL queries.

## Contents

- [Model](#model)
- [Includes](#includes)
- [Include condition syntax](#include-condition-syntax)
- [Variables](#variables)
- [Evaluation in DQL](#evaluation-in-dql)
- [Visibility and permissions](#visibility-and-permissions)
- [Limits](#limits)
- [Using segments in apps](#using-segments-in-apps)
- [Recipes](#recipes)

## Model

- A segment is a stored set of filter conditions. Selecting it in an app injects
  its conditions into the app's DQL queries; it contains no data.
- Built from **includes**; a new segment is empty — a query for a data type that
  no include references returns **empty** results.
- Grail evaluates conditions at query time (like a timeframe, they reduce
  scanned data). Complex conditions cost query performance; simplify fields in
  OpenPipeline instead.
- Typical dimensions: business application, organizational unit,
  infrastructure component.
- Segments replace the **filtering** role of management zones, not their access
  control role (use IAM policies).
- Supported apps: Dashboards, Notebooks, Problems, Workflows, Distributed
  Tracing, Discovery & Coverage, Services, Smartscape, Kubernetes (segment
  selector).
- Manage at **Settings** > **Environment segmentation** > **Segments**, the
  **Segments** app, or **Manage segments** in an app's segment selector.

## Includes

| Include type | Use |
| :- | :- |
| Signal type (Logs, Metrics, Spans, Events, Business events, …) | Reference that data type directly (most efficient) |
| **All data types** / **Data (all types)** | Same condition for every signal type at once |
| **Entities** | Smartscape nodes, e.g. `type = "SERVICE" AND id in ($dt.smartscape.service)` |
| Classic entities (by type) under **More** | Legacy `dt.entity.*`; backward compatibility only |

- Include blocks are OR-combined; their order is display-only.
- Classic entity includes support one relationship traversal step (multiple
  parallel relationships from the same origin allowed), e.g. Kubernetes cluster
  → Kubernetes workload / service / Service / Host, and checkboxes to include
  the entity's related Metrics, Logs, Events, Business events, Spans.
- Entity-to-entity relationships work only with classic `dt.entity.*`, not
  Smartscape entities. For Smartscape services use the variable approach
  (see [Service segment](#service-segment-services-and-smartscape-apps)).
- Do not use `dt.entity.service` or other `dt.entity.*` attributes in includes
  for Services/Smartscape; use `dt.smartscape.service` / `dt.smartscape.*`.
  The editor warns on legacy attributes.
- Grail fields (e.g. `aws.account.id`) do not exist on classic entities: such a
  condition matches no classic entity and `dt.entity.*`-based tiles go empty.
  Filter classic entities by tag or use Smartscape on Grail.
- Build cross-signal segments only on primary fields, primary tags or special
  fields; signal-local fields filter only that signal.
- `SERVICE` nodes carry no primary tags: a tag-based segment needs an extra
  **Entities** include to cover services.

## Include condition syntax

Conditions use the filter field syntax:

- Operators allowed in segment includes: `=` and `in()` only; fields/values of
  type `STRING` and `ARRAY_OR_STRINGS` only.
- Wildcards with `=`: `key = *value` (ends with), `value*` (starts with),
  `*value*` (contains). Not inside `in ()` (exact match there).
- Implicit `AND` between statements; explicit `OR`; group with `()`.
- Escape special characters (space `* , ( ) ! < > = " $ : [ ] \ ~`) by quoting
  (`"Product Name" = "Widget A"`) or backslash (`\*`). Wildcards may sit
  outside or inside quotes: `*"Payment Service"*`.
- String matching is case-insensitive.
- Variables: `k8s.cluster.name = $cluster`; `$cluster*` (starts with) is the
  form documented for segments; the filter field also documents `*$cluster`
  and `*$cluster*`.
- Type conditions manually in the editor (the docs advise not to paste them).
  1–10 expressions per filter condition.
- Classic entity includes: only suggested properties; only equals, except
  `entity.name` which supports starts-with.

## Variables

- A variable query (DQL) or static `data` list populates values. Variable names
  and values must not contain `*`.
- First result column = **primary variable** (the dimension the user picks; its
  values fill the selector). Further columns = **secondary variables**, bound
  to the selected row(s).
  ```dql
  data
  record(name = "istio_network", key="custom_sen_high_kubernetes_istio_network_logs"),
  record(name = "platform_service", key="custom_sen_low_logs_platform_service_shared")
  ```
  → `$name` (primary), `$key` (secondary).
- Dynamic list example:
  ```dql
  fetch dt.system.buckets
  | filter dt.system.table == "logs"
  | fields bucket=name
  | sort bucket
  ```
- The variable query runs as the effective user on explicit interaction. Users
  without access to the queried data see an empty list. Avoid high-volume
  sources such as `logs` in variable queries.
- Model variables around a dimension (e.g. region). Do not replicate entity
  lookups via entity-ID variables — the documented exception is services,
  because `SERVICE` nodes carry no primary tags.
- Users can multi-select values when applying a dynamic segment.
- Metric-based service lookups are reliable up to 10,000 services; beyond that
  split into narrower segments (per cluster/region).

## Evaluation in DQL

- Only conditions relevant to the queried data object apply: `fetch logs` uses
  log conditions, `timeseries` uses metric conditions, and so on.
- Same data object, one segment: conditions OR-combined.
- Several selected segments: AND-combined (intersection).
- Applies to root-level data commands (`fetch`, `timeseries`) and root-level
  `append`. Sub-queries in `join`, `lookup`, `in` run **without** segment
  filtering → unfiltered, empty or unexpected results. Workarounds: for the same
  dataset replace `join` with `append` + `summarize`; or repeat the filter
  inside the `join` block.
- Segments are passed with DQL Query API requests (ExecuteRequest) as query
  context.
- Combined with timeframe, filters or permissions, a segment may produce empty
  results; apps then show no data. Dashboard tiles querying data not included in
  the segment go empty.

## Visibility and permissions

- **Unlisted** (default): only in the owner's list. **Anyone in the
  environment**: in everyone's list. Visibility controls listing, not access.
- Everyone with `storage:filter-segments:read` can use any segment, including
  unlisted ones referenced in shared dashboards/notebooks.
- Queries always respect IAM data permissions; segments never expose data.

| Permission | Grants |
| :- | :- |
| `storage:filter-segments:read` | Read/use segments |
| `storage:filter-segments:write` | Create/edit segments |
| `storage:filter-segments:share` | Share segments |
| `storage:filter-segments:delete` | Delete own segments |
| `storage:filter-segments:admin` | Write and delete all segments |

Variable resolution additionally needs:

```text
ALLOW app-engine:apps:run WHERE shared:app-id = 'dynatrace.segments.management';
```

Default policies Standard User, Pro User and Admin User include both. Empty or
incomplete variable dropdown with custom policies → missing app-engine
permission (or no data access for the variable query).

## Limits

| Item | Limit |
| :- | :- |
| Segments per environment | 10,000 |
| Include blocks per segment | 20 |
| Include blocks per type | 1 |
| Expressions per filter condition | 1–10 |
| Values in variable dropdown | 15,000 (and 5 MB) |
| Classic entities: extra include per entity type + relationship | 1 |
| Classic entities: selected variable values per segment | 100 |
| Classic entities: related-entity conditions | may be empty |

## Using segments in apps

1. Open the segment selector (**Filter by segments**), pick a segment, pick one
   or more variable values, **Apply**. Some apps refresh automatically, others
   need **Refresh** / **Run query**.
2. The selector shows the two most recent selections (up to 10 via **Show
   more**); **Pin in Notebooks** (per app) pins a selection.
3. Services app ships ready-made segments (AWS region, Kubernetes namespace,
   host group).

## Recipes

### Logs by Grail bucket

1. **Segment** > name > **Add from data types** > **Logs** > condition
   `dt.system.bucket = default_logs` > **Save** (one-off segment).
2. Make it dynamic: **Variable** with the `fetch dt.system.buckets` query above,
   then change the condition to `dt.system.bucket = $bucket`.

### Kubernetes clusters of a stack

Prereqs: Operator 1.8.0+, Kubernetes Platform Monitoring,
`storage:filter-segments:write` and `:read`. Kubernetes app > **Explorer** >
segment icon > **Manage segments** > **Segment** > name, visibility **Anyone in
the environment** > condition such as `k8s.cluster.name = gke-klu` > **Run
query** > **Save**. Apply in Problems, Services, ready-made dashboard
"Kubernetes Namespaces - Workloads". For namespaces use `k8s.namespace.name`
plus related entities of **Kubernetes namespaces
(dt.entity.cloud_application_namespace)**.

### Service segment (Services and Smartscape apps)

The service list uses metrics, the topology view uses Smartscape; cover both.

1. **Data (all types)** include: `aws.region = $aws.region` (keep conditions
   dynamic with `$field`).
2. Edit the variable:
   ```dql
   metrics
    | filter isNotNull(aws.region) and aws.region != ""
    | fields aws.region, dt.smartscape.service
    | summarize by: aws.region, dt.smartscape.service = collectDistinct(dt.smartscape.service)
    | sort lower(aws.region)
   ```
   → primary `$aws.region`, secondary `$dt.smartscape.service`.
3. **More** > **Entities** include: `type = "SERVICE" AND id in ($dt.smartscape.service)`.

Variants: `dt.host_group.id = $dt.host_group.id` (host group is not propagated
to service metrics, so all steps are required) or
`primary_tags.team = $primary_tags.team` (primary tags reach service metrics,
so the data include alone filters the Services list; add steps 2–3 for
Smartscape). Primary fields and tags filtered in a data include are carried
through to matching service metrics.

### Team segment from primary tags

```dql
metrics
| filter isNotNull(primary_tags.team) and primary_tags.team != ""
| fields primary_tags.team, dt.smartscape.service
| summarize by: primary_tags.team, dt.smartscape.service = collectDistinct(dt.smartscape.service)
| sort lower(primary_tags.team)
```

Includes: **Data (all types)** `primary_tags.team = $primary_tags.team` and
**Entities** `type = SERVICE AND id in ($dt.smartscape.service)`.

### Migrating management zones (classic entities and problems)

See [migration.md](migration.md#management-zones-to-segments) for patterns that
combine data conditions with entity tags (host group, host tag, namespace,
CMDB ID from host group names, extensions).
