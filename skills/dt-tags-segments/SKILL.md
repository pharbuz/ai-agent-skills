---
name: dt-tags-segments
description: >-
  Design and configure Dynatrace primary Grail fields, primary Grail tags
  (primary_tags.*), dt.security_context, dt.cost.costcenter/dt.cost.product and
  segments. USE FOR: tagging strategy; enriching telemetry from OneAgent
  (oneagentctl --set-host-tag, DT_TAGS), Kubernetes (metadataEnrichment,
  metadata.dynatrace.com annotations, DynaKube resourceAttributes), AWS/Azure/GCP
  tags, OpenTelemetry resource attributes, RUM, Synthetic, extensions; ingest
  enrichment rules (builtin:ingest.enrichment.config) and OpenPipeline primary
  Grail tag rules; record-level Grail permissions; creating segments with
  includes, variables and filter conditions; segments returning empty data;
  migrating auto-tagging and management zones. DO NOT USE FOR: general DQL
  writing or optimization (use dynatrace-dql or dt-dql-essentials), DPL
  pattern syntax (dynatrace-dpl), dashboard/notebook JSON (dt-app-dashboards,
  dt-app-notebooks), or billing analysis (dt-platform-costs).
---

# Dynatrace primary Grail fields, tags and segments

Get organizational metadata (team, app, environment, security boundary, cost
center) onto **every** signal and Smartscape node, then use it for routing,
bucket assignment, IAM record permissions, cost allocation, alerting and
segments. Produce exact configuration (commands, YAML, rule definitions, DQL,
IAM statements, segment includes) and verify it with DQL.

## When to use

- Choosing tag keys or deciding which existing tags to promote.
- Setting primary tags or `dt.security_context` / `dt.cost.*` for any source.
- Writing or reviewing ingest enrichment rules, conditions, DPL extraction, or
  OpenPipeline primary Grail tag rules.
- Designing record-level access on Grail data.
- Building, debugging or permissioning segments; explaining their DQL impact.
- Replacing classic auto-tagging, entity tags and management zones.

## When not to use

- Pure DQL authoring unrelated to tags/segments → `dynatrace-dql`.
- DPL grammar beyond the OneAgent subset → `dynatrace-dpl`.
- Dynatrace Classic-only setups: primary Grail enrichment does not support
  Classic; say so instead of improvising.

## Inputs

| Input | Required | Notes |
| :- | :- | :- |
| Goal (routing, buckets, permissions, cost, segments, alerting) | Yes | Drives which fields matter |
| Data sources (OneAgent mode, Kubernetes + Operator version, cloud connection type, OTel path, RUM, Synthetic, extensions) | Yes | Ask if unknown; determines the method |
| Existing tags/labels and classic rules | Recommended | Reuse instead of inventing |
| Component versions | Recommended | Many features are version-gated |

## Core facts (always apply)

- Three field kinds: built-in **primary Grail fields** (`k8s.cluster.name`,
  `k8s.namespace.name`, `dt.host_group.id`, `aws.account.id`, `aws.region`,
  `azure.subscription`, `azure.resource.group`, `azure.location`,
  `gcp.project.id`, `gcp.region`, …), customer **primary Grail tags**
  `primary_tags.<key>`, and the **special fields** `dt.security_context`,
  `dt.cost.costcenter`, `dt.cost.product`. Nothing else is accepted as a custom
  target.
- Only these propagate across all signal types and to derived service metrics,
  Davis events and problems. Any other key (plain host tag `App`, OTel attribute
  `team`) stays on the emitting signal only.
- Standard tags (cloud tags, K8s labels, entity tags) live only on Smartscape
  nodes; forwarded tags (`aws.tags.team`, `k8s.namespace.label.team`) are on
  telemetry but are **not** primary tags until promoted.
- Enrich as early as possible. Source/central-rule values exist before routing;
  OpenPipeline processor values do not influence the route that selected the
  pipeline.
- Configure everything with field matchers (`primary_tags.team == "payments"`),
  never runtime entity IDs.
- `SERVICE` Smartscape nodes carry no primary tags.
- Limits: 20 primary tags per host/process and per extension monitoring
  configuration (excess silently dropped); 10 per Synthetic monitor.
- New tag keys can take up to 24 h to appear in app filter dropdowns; DQL sees
  them immediately. Rule changes take minutes (OneAgent ~5 min, cloud up to
  10 min, Kubernetes up to 15 min plus pod restart).

## Workflow

### Step 1: Map the need to fields

1. If a built-in primary field already expresses the scope (cluster, namespace,
   host group, cloud account/region), use it — no configuration.
2. Access control → permission-relevant primary fields first; add
   `dt.security_context` only when one deployment scope mixes audiences.
3. Cost → `dt.cost.costcenter` / `dt.cost.product`.
4. Organizational context → `primary_tags.<key>`; start with ownership and
   environment, reuse existing tag vocabulary, agree on allowed values.

Checkpoint: a table of target field → source → method.

### Step 2: Pick the enrichment method per source

Use the first option that works ([details](references/enrichment-by-source.md)):

| Source | Preferred | Then | Last resort |
| :- | :- | :- | :- |
| OneAgent host | `oneagentctl --set-host-tag="primary_tags.team=bravo"` / installer | Ingest enrichment rule (Host/process property or Custom, host-group scope) | OpenPipeline |
| OneAgent process / serverless | `DT_TAGS="primary_tags.team=bravo primary_tags.stage=prod"` (space-separated) | Fargate: environment Custom rule with `aws.ecs.cluster` condition | OpenPipeline |
| Kubernetes | Central rule on namespace/workload/pod label with target **Primary tag** | `metadata.dynatrace.com/primary_tags.<key>` annotations; DynaKube `resourceAttributes` | OpenPipeline |
| AWS / Azure / GCP (new connections) | Central cloud tag rule → special field, or **Cloud tag** + OpenPipeline primary Grail tag rule (Primary tag is not a cloud-rule target) | Host/process property rule for OneAgent-monitored VMs | OpenPipeline processing |
| OpenTelemetry | `OTEL_RESOURCE_ATTRIBUTES="primary_tags.team=alpha,dt.security_context=x"` or Collector `resource` processor | Kubernetes central rules for K8s workloads | OpenPipeline |
| RUM | OpenPipeline processors on `frontend.name` in every configuration scope | — | — |
| Synthetic | Monitor **Primary Grail tags** / `primaryGrailTags` | — | — |
| Extensions | Monitoring configuration **Primary tags** / **Primary fields** (remote only) | Host tags (local) | — |

Precedence to state when keys collide: OneAgent `DT_TAGS` > host tag > ingest
rule (Operator-applied values beat ingest rules); Kubernetes annotation >
DynaKube attribute > central rule, and pod > workload > namespace; OTel
OpenPipeline > Collector > SDK; extensions endpoint > configuration > host;
central rules narrower scope > environment, first matching rule per target.

### Step 3: Write the configuration

- Central rules: [ingest-enrichment-rules.md](references/ingest-enrichment-rules.md)
  (rule types, targets, scopes, conditions, DPL, limits, API schema, Kubernetes
  opt-in).
- OpenPipeline primary Grail tag rules: set the matching condition to
  `isNull(primary_tags.<key>)` unless overwriting is intended (default `true`
  overwrites values from Operator and `DT_TAGS`); list both record and
  Smartscape sources (`aws.tags.team` and `` `tags:aws`[team] ``).
- Security/IAM and cost: [security-context-and-cost.md](references/security-context-and-cost.md).

### Step 4: Build segments

Follow [segments.md](references/segments.md). Decision rules:

- Filter on primary fields/tags in a **Data (all types)** include for
  cross-signal segments; one include block per type, blocks OR-combined.
- Use a variable for the dimension (`primary_tags.team = $primary_tags.team`),
  not one segment per value.
- Cover services with a secondary variable from service metrics plus an
  **Entities** include `type = "SERVICE" AND id in ($dt.smartscape.service)`.
- Use only `=` and `in()` with string fields; wildcards via `*` (not inside
  `in()`); `$var*` for starts-with.
- Grant `storage:filter-segments:read` (+ `write` to edit) and
  `app-engine:apps:run` on `dynatrace.segments.management` for variables.
- Segments filter, they never grant access; use IAM for access.

### Step 5: Verify

Run DQL against each affected signal:

```dql
fetch logs
| filter primary_tags.team == "payments" AND k8s.namespace.name == "checkout"
```

```dql
smartscapeNodes "HOST"
| filter matchesValue(dt.security_context, "astroshop-prod")
| fieldsKeep name, dt.security_context
```

More checks: [enrichment-by-source.md](references/enrichment-by-source.md#verification-queries).
Report what was verified; if enrichment is missing, report it and use the
troubleshooting table — do not claim success.

## Troubleshooting

| Symptom | Likely cause → action |
| :- | :- |
| Kubernetes rules have no effect | New unified enrichment not opted in (**Kubernetes Telemetry Enrichment** > **Use new unified enrichment settings**); `metadataEnrichment` off; `namespaceSelector` excludes namespace; pods not restarted; version too old for workload/pod rules or Primary tag target |
| `primary_tags.<key>` missing but `k8s.namespace.label.<key>` / `aws.tags.<key>` present | Rule target was Kubernetes tag / Cloud tag → add OpenPipeline primary Grail tag rule |
| Tag on telemetry but not on Smartscape nodes | OpenPipeline rule lacks Smartscape notation source |
| Values from `DT_TAGS`/Operator overwritten | OpenPipeline tag rule condition `true` → use `isNull(primary_tags.<key>)` |
| Some tags silently missing | Over 20 tags per host/process/config |
| Tag works on spans but not service metrics/problems | Key lacks `primary_tags.` prefix or is not a special field |
| Tag missing in filter dropdown | Up to 24 h delay; query with DQL |
| Cloud tags not enriched | Classic cloud connection; tag not selected; connection-level toggle off; OneAgent-only data needs Host/process rule or `DT_TAGS` |
| Lambda/RUM/Synthetic untagged | Ingest rules don't reach them → `DT_TAGS` / OpenPipeline processors / monitor tags |
| Segment returns empty data | Data type not included; classic `dt.entity.*` tiles with Grail-field conditions; intersection of several segments; `join`/`lookup`/`in` sub-queries run unsegmented |
| Segment variable dropdown empty | Missing `app-engine:apps:run` for `dynatrace.segments.management` or no data access for the variable query |
| IAM record filter never matches | Field holds an array → use `MATCH` |

## Common pitfalls

| Pitfall | Correct approach |
| :- | :- |
| Creating a parallel naming scheme | Promote existing cloud/K8s/CMDB tags |
| Encoding env/team in host group or service names | Separate primary tags; filter lists by fields |
| Using entity-auto-tags or management zones in Latest apps | Not evaluated; use primary fields/tags and segments |
| Expecting entity IAM policy to filter logs/metrics | Grant table permissions (`storage:logs:read` …) with record conditions |
| Pod annotations for K8s platform metrics/events | Use namespace-level enrichment |
| Segment on a signal-local field for cross-signal filtering | Use primary fields/tags |
| Variables listing entity IDs | Only for services; otherwise model a dimension |

## References

- [references/primary-fields-and-tags.md](references/primary-fields-and-tags.md) — model, field catalog, propagation, Smartscape notation, strategy, Classic comparison
- [references/enrichment-by-source.md](references/enrichment-by-source.md) — OneAgent, Kubernetes, AWS/Azure/GCP, OTel, RUM, Synthetic, extensions, verification DQL
- [references/ingest-enrichment-rules.md](references/ingest-enrichment-rules.md) — central rules, conditions, DPL, limits, API schema, K8s schema migration, OpenPipeline tag rules
- [references/security-context-and-cost.md](references/security-context-and-cost.md) — `dt.security_context`, IAM statements, entity permissions, cost allocation
- [references/segments.md](references/segments.md) — includes, syntax, variables, DQL evaluation, permissions, limits, recipes
- [references/migration.md](references/migration.md) — auto-tagging and management-zone migration, segment patterns
- [references/example-aws-estate.md](references/example-aws-estate.md) — end-to-end schema across EKS, EC2, Lambda, Fargate, RDS, RUM, Synthetic

If a reference file is missing, list `references/` once, continue with the
facts above, and tell the user which coverage is reduced.
