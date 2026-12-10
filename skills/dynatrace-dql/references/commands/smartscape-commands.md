# DQL Smartscape commands

Use this file when you query topology in Smartscape on Grail: load nodes (`smartscapeNodes`), load relationships (`smartscapeEdges`), or navigate from nodes to related nodes (`traverse`).

## Contents

- [Smartscape on Grail basics](#smartscape-on-grail-basics)
- [smartscapeNodes](#smartscapenodes)
- [smartscapeEdges](#smartscapeedges)
- [traverse](#traverse)
- [Type patterns](#type-patterns)
- [Common mistakes](#common-mistakes)

## Smartscape on Grail basics

- **Permission:** `storage:smartscape:read`. Smartscape query results are included in the DPS license (no extra query cost).
- **Nodes** are entities; **edges** are relationships between two nodes. Nodes and edges are mutable (updated through upsert events), unlike logs/spans/metrics.
- **IDs:** node `id` has the dedicated data type `smartscapeId` (entity type + 16-character number, e.g. `HOST-000000000000007B`). It is not a string: compare with `id == toSmartscapeId("HOST-000000000000007B")` or `id ~ "HOST-000000000000007B"`. See [`toSmartscapeId`](../functions/conversion-and-casting-functions.md#tosmartscapeid).
- **Type:** every node has `type`, uppercase by convention (`HOST`, `K8S_NAMESPACE`, `AWS_EC2_INSTANCE`). The type determines the node's schema (defined in the Semantic Dictionary).
- **Lifetime:** nodes have no single timestamp; they have `lifetime.start` (first discovered) and `lifetime.end` (last observed). A query returns nodes whose lifetime overlaps the query timeframe.
- **Warning:** query timeframes starting less than 15 minutes in the past are automatically extended to 15 minutes.
- **Edges** store an edge type and two node IDs. Static edges (configuration-based, e.g. disk attached to host) inherit the node's lifetime; dynamic edges (signal-based, e.g. service `calls` service) are included based on when they were recorded.
- **`references`:** hidden node field holding all static edges; show it with `fieldsAdd references`, e.g. `smartscapeNodes CONTAINER | summarize by:references[runs_on.host], count()`.
- **Retention:** fixed 35 days (nodes with `lifetime.end` older than 35 days are deleted with their static edges; dynamic edges also after 35 days).
- **Tags:** field `tags` with nested contexts. Cloud/K8s tags use a different notation than on signals:

| Signal field | Smartscape notation |
|---|---|
| `aws.tags.*` | `tags:aws[*]` |
| `gcp.labels.*` / `gcp.tags.*` | `tags:gcp_labels[*]` / `tags:gcp_tags[*]` |
| `azure.tags.*` | `tags:azure[*]` |
| `k8s.namespace\|workload\|pod.label.*` | `tags:k8s.labels[*]` |
| `k8s.namespace\|workload\|pod.annotation.*` | `tags:k8s.annotations[*]` |

- **Signals -> nodes:** signal fields starting with `dt.smartscape.` hold the Smartscape IDs of the nodes the signal originated in; optional `dt.smartscape_source.id` / `dt.smartscape_source.type` point to the exact producing entity.
- **Segments** filter Smartscape nodes only, not edges. Fieldsets on the `smartscape` table apply to both `smartscapeNodes` and `smartscapeEdges`.
- Nodes can have a multi-valued `dt.security_context` (empty by default).
- **Edge types** (Semantic Dictionary): `belongs_to`, `calls`, `is_attached_to`, `is_part_of`, `runs_on`, `routes_to`, `contains` (opposite of `belongs_to`), `instance_of` (opposite: `instantiates`), `balanced_by`, `balances`, `uses`; experimental: `updates`, `is_assigned_to`, `monitors`, `sees`, `same_as`.
- Functions for resolving nodes by ID in other queries: [`getNodeName`](../functions/join-functions.md#getnodename), [`getNodeField`](../functions/join-functions.md#getnodefield).

## smartscapeNodes

Starting command that loads Smartscape nodes of one or more types.

**Syntax**
```
smartscapeNodes type [, from] [, to] [, timeframe], ...
```
Multiple types: `smartscapeNodes { HOST, PROCESS }`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| type | string, identifier, string pattern | yes | — | Node type. `"*"` = all types; specific types unquoted (`HOST`); patterns in double quotes (`"K8S_*"`). |
| timeframe | timeframe, string | no | global timeframe | Query timeframe. |
| from | timestamp, duration, string | no | — | Start, if no `timeframe`. A duration is an offset from `now()`. |
| to | timestamp, duration, string | no | — | End, if no `timeframe`. A duration is an offset from `now()`. |

**Returns:** node records with fields such as `id`, `type`, `name`, `tags`, `lifetime.start`, `lifetime.end` and type-specific fields.

```dql
smartscapeNodes "*"
| summarize count(), by: type
```

```dql
smartscapeNodes { HOST, PROCESS }
| fields id, type
| limit 10
```

```dql
// large object fields can be dropped
smartscapeNodes "K8S_*"
| fieldsRemove k8s.object
```

## smartscapeEdges

Starting command that loads Smartscape edges of one or more edge types.

**Syntax**
```
smartscapeEdges type [, from] [, to] [, timeframe ,] ...
```
Multiple types: `smartscapeEdges {runs_on, belongs_to}`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| type | string, identifier, string pattern | yes | — | Edge type. `"*"` = all; specific types unquoted (`runs_on`); patterns in double quotes (`"*to"`). |
| timeframe | timeframe, string | no | global timeframe | Query timeframe. |
| from | timestamp, duration, string | no | — | Start, if no `timeframe`. Duration = offset from `now()`. |
| to | timestamp, duration, string | no | — | End, if no `timeframe`. Duration = offset from `now()`. |

**Returns:** edge records with `type`, `source_id`, `source_type`, `target_id`, `target_type` (fields as used in the documented examples).

```dql
smartscapeEdges "*"
| summarize count(), by:{ source_type, type, target_type }
```

```dql
smartscapeEdges belongs_to
| filter source_type == "K8S_DEPLOYMENT" and target_type == "K8S_NAMESPACE"
| fieldsAdd namespace_tags = getNodeField(target_id, "tags")
| filter namespace_tags[owner] == "john.doe@example.com"
| fields source_id
```

```dql
smartscapeEdges {runs_on, belongs_to}
| filter target_type == "HOST"
| dedup type, source_type
| fields type, source_type
```

## traverse

Follows edges of the given types from source nodes to target nodes of the given types, in the given direction. Used after `smartscapeNodes` (or a previous `traverse`).

**Syntax**
```
traverse edgeType, …, targetType, … [, direction] [, fieldsKeep: field, …] [, nodeId]
```
Several edge or target types: `traverse {runs_on, belongs_to}, {HOST, K8S_CLUSTER}`.

| Parameter | Type | Req. | Default | Description |
|---|---|---|---|---|
| edgeType | string, identifier, string pattern | yes | — | Edge type(s) to follow; `"*"` = any; patterns in double quotes. |
| targetType | string, identifier, string pattern | yes | — | Target node type(s); `"*"` = any; patterns in double quotes. |
| direction | enumeration `forward`, `backward` | no | `forward` | `forward` follows edges from source to target (e.g. `PROCESS runs_on HOST`); `backward` follows them in reverse (e.g. from namespace to entities that `belongs_to` it). |
| fieldsKeep | string, field identifier, string pattern | no | — | Source-node fields to keep in `dt.traverse.history`. |
| nodeId | field identifier | no | `id` | Field containing the source node ID. |

**Returns:** the target nodes, plus `dt.traverse.history`: an array with one record per traverse step, each with `id`, `edge_type`, `direction` and any `fieldsKeep` fields of the source node. Access the first step with `dt.traverse.history[0][name]`.

```dql
smartscapeNodes PROCESS
| filter process.metadata[EXE_NAME] == "envoy"
| traverse runs_on, HOST, fieldsKeep:name
| fields process_name = dt.traverse.history[0][name], host_name = name
```

```dql
smartscapeNodes K8S_NAMESPACE
| filter tags[`example.com/annotation`] == "my-annotation"
| traverse belongs_to, K8S_SERVICE, direction: backward
```

```dql
smartscapeNodes CONTAINER
| filter k8s.workload.kind == "daemonset"
| traverse {runs_on, belongs_to}, {HOST, K8S_CLUSTER}, fieldsKeep:name
| fields container_name = dt.traverse.history[0][name], node_name = name, node_type = type
```

## Type patterns

Applies to node types in `smartscapeNodes`, edge types in `smartscapeEdges`, and both in `traverse`:
- `*` matches any sequence of zero or more characters and may appear anywhere (`"*EC2*"`, `"*to"`, `"AWS_*"`).
- Patterns must be in double quotes; exact type names may be unquoted.
- Maximum 64 wildcard characters per pattern; consecutive wildcards (`**`) are not supported.

## Common mistakes

- `filter id == "HOST-000000000000007B"` -> `id` is a `smartscapeId`: use `id == toSmartscapeId("HOST-000000000000007B")` or `id ~ "HOST-000000000000007B"`.
- `smartscapeNodes K8S_*` -> wildcard patterns need double quotes: `smartscapeNodes "K8S_*"`.
- `"K8S_**"` -> consecutive wildcards are not supported.
- `smartscapeNodes host` -> node type names are uppercase by convention: `HOST`.
- Filtering nodes by `aws.tags.team` -> on nodes use `tags:aws[team]` notation (see table).
- Traversing from a namespace to its services with default direction -> `K8S_SERVICE belongs_to K8S_NAMESPACE`, so use `direction: backward`.
- Expecting the source node's name after `traverse` -> add `fieldsKeep: name` and read `dt.traverse.history[0][name]`.
- Expecting nodes last seen yesterday in a "last 2 hours" query -> only nodes whose lifetime overlaps the timeframe are returned.
- Expecting data older than 35 days -> Smartscape retention is fixed at 35 days.
- Using segments to filter edges -> segments filter Smartscape nodes only.
