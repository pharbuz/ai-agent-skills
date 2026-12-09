# Migration: classic auto-tagging and management zones

Load this file when the user moves from Dynatrace Classic auto-tagging, entity
tags or management zones to primary Grail fields/tags and segments.

## Contents

- [Decide what to migrate](#decide-what-to-migrate)
- [Generic upgrade procedure](#generic-upgrade-procedure)
- [Source-specific notes](#source-specific-notes)
- [Management zones to segments](#management-zones-to-segments)
- [FAQ answers](#faq-answers)

## Decide what to migrate

Decide by need, not by source:

- Inventory classic auto-tagging rules, management zones and the permissions,
  dashboards and alerts that depend on them.
- Keep only tags that drive permissions, segment filtering, bucket assignment or
  alert routing (`team`, `appid`, `environment`, `business_unit`, `cmdbid`).
- Leave entity-only metadata (`last_restarted`, `deployment-tool`,
  `helm-version`, `last-audited-by`) behind.
- Check whether values already exist in infrastructure (cloud tags, Kubernetes
  labels, OneAgent host tags).
- Prefer configuring at source; otherwise central rules scoped to host group,
  Kubernetes cluster or cloud account.

Breaking changes to state up front:

- Auto-tagging rules and management zones are not evaluated for Grail data and
  not used by any Latest app; they remain only for Classic pages.
- Only `dt.security_context`, `dt.cost.product`, `dt.cost.costcenter` are
  accepted outside `primary_tags.*`.
- Max 20 primary tags per host or process; extra are silently dropped.
- Only explicitly selected cloud tags become primary tags (no automatic
  materialization of every cloud tag).
- Propagation delays apply; Dynatrace Classic is unsupported.
- Segments do not replace management-zone access control (use IAM policies).
- Service/host/process-group naming rules (`builtin:naming.services`) will be
  retired; existing dashboards, SLOs and alerts keep working.

## Generic upgrade procedure

1. **List** classic rules: condition (host group name, process name pattern,
   resource attribute) → tag key/value; dependent management zones and their
   consumers. Flag rules that only surface infrastructure now covered by
   built-in primary fields (host group, namespace, cluster, AWS account, Azure
   subscription, GCP project) — retire, don't migrate.
2. **Map** each remaining rule to one outcome: redundant (built-in field),
   special field (permissions/cost → `dt.security_context`,
   `dt.cost.costcenter`, `dt.cost.product`), a named primary field not filled
   automatically, or `primary_tags.<key>` (organizational context).
3. **Enrich**, least invasive first: built-in field → source (installer,
   `oneagentctl`, `DT_TAGS`, `OTEL_RESOURCE_ATTRIBUTES`, Collector processor) →
   central ingest enrichment rule (host group scope preferred) → OpenPipeline
   primary Grail tag rule (global) or targeted OpenPipeline processing rule.
4. **Verify** with DQL on the most relevant signal and spot-check a host,
   process, service or resource that used the old rule:
   ```dql
   fetch spans
   | filter primary_tags.team == "bravo" AND primary_tags.environment == "production"
   ```
   ```dql
   fetch logs
   | filter matchesValue(dt.security_context, "confidential")
   ```
5. **Retire**: re-point dashboards, alerts and permission policies to primary
   fields/tags or segments; delete redundant auto-tagging rules and management
   zones; keep those still needed by Classic pages.

Classic auto-tagging and primary tags can run side by side without conflict.

## Source-specific notes

- **OneAgent**: needs OneAgent 1.333+ (1.343+ for ingest enrichment
  configuration); no reinstall — use `oneagentctl` or redeploy env vars. Write
  permission in Settings is required for rules.
- **Cloud**: requires new cloud connections; upgrade classic ones first. In
  1.348 central configuration applies to new connections only; from 1.349
  existing connections get **Use new unified enrichment settings**, which
  migrates per-connection enrichment automatically. If central configuration is
  unavailable, use the provider connection settings. Derive values from tag
  combinations in OpenPipeline.
- **OpenTelemetry**: rename attributes to `primary_tags.<key>`; do it once in a
  Collector in front of services rather than per service; restart services or
  Collector after changes. Use an OpenPipeline primary Grail tag rule when the
  attribute cannot be changed (third-party code).
- **Kubernetes**: move from `builtin:kubernetes.generic.metadata.enrichment` to
  `builtin:ingest.enrichment.config`; see
  [ingest-enrichment-rules.md](ingest-enrichment-rules.md#kubernetes-legacy-schema-migration).

## Management zones to segments

Three Latest concepts replace management zones: data partitioning (buckets),
data access (IAM policies), data segmentation (segments).

Procedure:

1. **Identify dimensions**: split zone names into attributes —
   `easytrade_prod` → `app=easytrade`, `stage=prod`. Each attribute becomes a
   separate segment dimension; there is no 1:1 zone-to-segment mapping.
2. **Ensure enrichment** at source (without it segments cannot filter):
   - Dedicated hosts (one app/team): host group is propagated automatically;
     add `dt.security_context`, `dt.cost.costcenter`, `dt.cost.product`,
     optional `primary_tags.<key>` as host properties/tags (Deployment Status
     bulk action).
   - Shared hosts: set the same keys per process in `DT_TAGS` and
     `OTEL_RESOURCE_ATTRIBUTES` (space vs comma separators), restart processes.
   - Kubernetes: built-in namespace/cluster fields (namespace granularity);
     namespace labels/annotations via enrichment rules (recommended baseline);
     pod annotations under `spec.template.metadata.annotations` for pod-level
     needs (they win over namespace rules; combining needs Operator 1.6.2+; they
     do not enrich Kubernetes platform metrics or events).
   - Cloud: primary cloud fields propagate automatically; extend with tag
     enrichment or Dynatrace attribute enrichment.
3. **Create segments** in **Settings** > **Environment segmentation** >
   **Segments**.

Derived data caveat: host tags or environment-variable keys that are not
`primary_tags.*` do not reach derived data (service metrics, Davis problems);
only `dt.security_context`, `dt.cost.costcenter`, `dt.cost.product` carry
over. To surface such a tag on Davis problems: **Settings** > **Dynatrace
Intelligence** > **Root cause analysis** > **Problem fields** > **New field**,
set **Event field** and **Problem field**.

Segment patterns from classic entity tags (variable query → includes). Davis
problems carry the corresponding entity tags, so a secondary `$tag` variable
matches them in the data include, and an **Entities** include `tags = $tag`
covers classic entities:

| Classic basis | Variable query | Includes |
| :- | :- | :- |
| Host group = zone | `fetch dt.entity.host_group \| fields hgName = entity.name, tag = concat("HG:", entity.name)` | All data `dt.host_group.id = $hgName`; Entities `tags = $tag` |
| Host group name parts `<CMDBID>-<App>-<component>-<stage>` | `fetch dt.entity.host_group \| parse entity.name, "LD:CMDBID '-' LD:app '-' ld:component '-' Ld:stage" \| filter isNotNull(CMDBID) \| fieldsAdd tag = concat("CMDBID:",CMDBID ) \| fields CMDBID, tag \| dedup CMDBID \| sort CMDBID asc` | All data `dt.host_group.id = $CMDBID* OR entity_tags = $tag`; Entities `tags = $tag` |
| Kubernetes namespace | `fetch dt.entity.cloud_application_namespace \| fields namespace = entity.name \| dedup namespace \| fieldsAdd tag = concat("Namespace:", namespace)` | All data `k8s.namespace.name = $namespace OR entity.tags = $tag`; Entities `tags = $tag` |
| Host tag `App` (installer/`oneagentctl`) | `fetch dt.entity.host \| expand tag = tags \| fields tag \| filter startsWith(tag,"[Environment]App") \| parse tag, """'[Environment]App:' LD:app""" \| fields app, tag = concat("App:", app)` | All data `App = $app OR entity_tags = $tag`; Entities `tags = $tag` |
| Process/host/service name or metadata | Add a host tag (e.g. `Service` or `Segment`=zone name) via Deployment Status, then `fetch dt.entity.host, from: -10d \| expand tag = tags \| fields tag \| filter startsWith(tag, "[Environment]Service") \| dedup tag \| parse tag, "LD ':' LD:Service" \| fields Service,tag` | As above |
| Extensions (product per host group) | `fetch dt.entity.host_group \| fields hg = entity.name` | All data `dt.host_group.id = $hg OR dt.cost.product = $hg`; classic Host include `hostGroupName = $hg` plus related Service, Process Group, Process includes as needed |

(The pipes are escaped in the table; write them as plain `|` in DQL. The
problem-tag field appears as both `entity_tags` and `entity.tags` in the
documentation's examples — check which one your problem records carry before
saving.) Entity-based segment previews were documented as a known issue.

Host tags set via Deployment Status show on hosts with an `[Environment]`
prefix. Signals from processes with injected code modules need a process
restart after host tag changes.

## FAQ answers

- Same key in several places (OneAgent): `DT_TAGS` > host level > ingest
  enrichment rule; host tags fill gaps.
- Same key in several places (OTel): OpenPipeline > Collector > SDK.
- Select every cloud tag? No — only those needed for routing, permissions,
  segmentation or cost.
- Primary tags with classic cloud connections? No.
