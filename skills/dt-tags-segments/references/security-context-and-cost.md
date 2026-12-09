# Security context, Grail permissions and cost allocation

Load this file for access-control design on Grail data, `dt.security_context`
setup, IAM policy statements, or DPS cost attribution.

## Contents

- [Decide the access-control layer](#decide-the-access-control-layer)
- [Set dt.security_context](#set-dtsecurity_context)
- [IAM policy statements for Grail data](#iam-policy-statements-for-grail-data)
- [Entities and Smartscape](#entities-and-smartscape)
- [Cost allocation](#cost-allocation)

## Decide the access-control layer

1. Bucket-level permissions are enough for a basic concept: route data into
   buckets in OpenPipeline by matching deployment primary fields, then grant
   buckets.
2. Record-level permissions on permission-relevant primary fields
   (`dt.host_group.id`, `k8s.cluster.name`, `k8s.namespace.name`,
   `aws.account.id`, `azure.subscription`, `azure.resource.group`,
   `gcp.project.id`, …) when a deployment scope maps to an audience.
3. `dt.security_context` only when one deployment scope holds data for
   different audiences: shared hosts/namespaces, regulated data, multi-tenant
   units. The value can encode a hierarchy, e.g.
   `department-A/department-AB/team-C`.

Segments never grant or restrict access; management-zone access control maps to
IAM policies, not segments.

## Set dt.security_context

Order of preference (set as early as possible; at source is always preferred
over OpenPipeline because the value then exists before routing):

1. At source:
   - OneAgent host tag: `oneagentctl --set-host-tag="dt.security_context=<value>"`
     (installer `--set-host-tag`, or Deployment Status). Applies to all host
     telemetry and host-related entities (process group instances, disks).
     Multiple values: repeat the flag (OneAgent 1.349+); remove one with
     `--remove-host-tag`.
   - Process: `DT_TAGS="dt.security_context=<value>"`; multiple values as JSON
     array `DT_TAGS='dt.security_context=["team-a","team-b"]'`. Replaces the
     host-level set entirely.
   - Kubernetes: namespace label/annotation via central rule (target Security
     context) or `metadata.dynatrace.com/dt.security_context` annotation.
   - OpenTelemetry: `dt.security_context` in `OTEL_RESOURCE_ATTRIBUTES` or a
     Collector processor.
   - Extensions: per monitoring configuration or endpoint.
   - Synthetic: as a monitor tag.
2. Central configuration (**Settings** > **Collect and capture** > ingest
   enrichment): map a cloud/K8s tag or label, a host/process/K8s/cloud
   attribute (optionally with a DPL extractor), or a fixed value per scope;
   restrict with conditions.
3. OpenPipeline **Set security context** processors (spans, logs, metrics),
   deriving from any combination of primary fields, primary tags and attributes.
   RUM: DQL processors per configuration scope.

After changing `dt.security_context` on a host, restart deep-monitored and
OTel-monitored processes. Spans to service metrics: `dt.security_context`
propagates automatically.

## IAM policy statements for Grail data

Every reader needs bucket access plus table access:

```text
ALLOW storage:buckets:read WHERE storage:bucket-name MATCH ("default_*", "common_logs");
ALLOW storage:logs:read WHERE storage:bucket-name="default_logs";
```

Table permissions: `storage:logs:read`, `storage:events:read`,
`storage:security.events:read`, `storage:metrics:read`,
`storage:bizevents:read`, `storage:spans:read`, `storage:entities:read`,
`storage:smartscape:read`, `storage:system:read`, `storage:user.events:read`,
`storage:user.sessions:read`.

Record-level conditions (`storage:<field>`):

| Field | Tables |
| :- | :- |
| `dt.security_context` | events, security.events, bizevents, system, logs, metrics, spans, entities, smartscape, user.events, user.sessions |
| `k8s.namespace.name`, `k8s.cluster.name`, `host.name`, `dt.host_group.id`, `gcp.project.id`, `aws.account.id`, `azure.subscription`, `azure.resource.group` | events, security.events, bizevents, logs, metrics, spans, smartscape |
| `frontend.name` | user.events, user.sessions, metrics, smartscape |
| `event.kind`, `event.type`, `event.provider` | events, security.events, bizevents, system |
| `metric.key` | metrics |
| `log.source` | logs |
| `type` | smartscape |

Rules:

- `=`, `IN`, `STARTSWITH` work only on single-string fields; on arrays they are
  always false. Use `MATCH` for multi-value fields such as
  `dt.security_context`:
  ```text
  ALLOW storage:logs:read WHERE storage:dt.security_context MATCH ("crn-70400-*");
  ```
- Combine bucket and record conditions:
  ```text
  ALLOW storage:logs:read WHERE storage:bucket-name="unrestricted_logs";
  ALLOW storage:logs:read WHERE storage:bucket-name="default_logs" AND storage:dt.security_context="TeamA";
  ```
- Team-per-namespace plus shared infrastructure:
  ```text
  ALLOW storage:logs:read WHERE storage:k8s.namespace.name="namespace1";
  ALLOW storage:logs:read WHERE storage:dt.host_group.id MATCH ("shared_host_*");
  ```
- Limits: 100 statements per policy, 200 policies per account.
- Details without a dedicated permission field → put them into
  `dt.security_context` at source or in the pipeline.
- Field-level hiding uses fieldsets: `ALLOW storage:fieldsets:read WHERE
  storage:fieldset-name="builtin-sensitive-spans"`.

## Entities and Smartscape

- `storage:entities:read` filters only by `storage:entity.type` (upper snake
  case, e.g. `PROCESS_GROUP_INSTANCE`) and `storage:dt.security_context`
  (multi-value; `startsWith` matches any value):
  ```text
  ALLOW storage:entities:read WHERE storage:dt.security_context = "mySecurityContext";
  ```
- An entity policy does **not** filter related metrics, logs or traces (unlike
  management zones). Grant table permissions separately.
- Classic entity security context mapping: **Settings** > **Topology model** >
  **Grail Security Context** > entity type > **Destination property**:
  `managementZones` (default for most types), `entity.detected_name`, or
  `dt.security_context`. Grail logs/spans/metrics/events never inherit an
  entity's management zones.
- Generic entity types (e.g. extensions): add an extraction rule for
  `dt.security_context` from the data source dimension.
- Smartscape nodes: `dt.security_context` is optional, empty by default,
  multi-value. Use fieldsets on the `smartscape` table to hide fields from
  `smartscapeNodes`/`smartscapeEdges`.

## Cost allocation

`dt.cost.costcenter` and `dt.cost.product` attribute DPS consumption; set them
as early as possible and align with deployment scopes.

| Deployment | Granularity | Method |
| :- | :- | :- |
| OneAgent | Host / host group | Map `dt.host_group.id` or `host.name` to cost fields in the OpenPipeline Cost Allocation stage (preferred), or host tags at install / central configuration |
| OneAgent | Process | `DT_TAGS` with both fields per process |
| Kubernetes | Cluster / namespace | Map `k8s.cluster.name` / `k8s.namespace.name` in OpenPipeline |
| Kubernetes | Existing namespace labels | Central rule label → Cost center / Cost product |
| Kubernetes | Pod | DynaKube attributes or `metadata.dynatrace.com/dt.cost.*` pod annotations (pod annotations reach logs and spans only) |
| Any | Combination of attributes | Enrich source labels first, then derive in OpenPipeline |
| Cloud | Tag | Cloud tag rule → Cost center / Cost product |

Verify:

```dql
fetch bizevents
| filter dt.cost.costcenter == "it_services"
| summarize sum(value), by: {dt.cost.product}
```
