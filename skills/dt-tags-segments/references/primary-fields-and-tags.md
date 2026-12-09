# Primary Grail fields and primary Grail tags — concepts and catalog

Load this file when you must explain the model, choose field names, design a
tag schema, or decide whether a field works across all signal types.

## Contents

- [Core model](#core-model)
- [Primary Grail field catalog](#primary-grail-field-catalog)
- [Special fields](#special-fields)
- [Primary Grail tags](#primary-grail-tags)
- [Propagation scope](#propagation-scope)
- [Standard tags vs primary Grail tags](#standard-tags-vs-primary-grail-tags)
- [Smartscape notation for tags](#smartscape-notation-for-tags)
- [Configure with data fields, not entity IDs](#configure-with-data-fields-not-entity-ids)
- [Tagging strategy](#tagging-strategy)
- [Classic auto-tagging vs Latest Dynatrace](#classic-auto-tagging-vs-latest-dynatrace)

## Core model

| Concept | Defined by | Prefix / name | Populated |
| :- | :- | :- | :- |
| Primary Grail field | Dynatrace (Semantic Dictionary, tag `primary-field`) | Fixed names such as `k8s.namespace.name`, `dt.host_group.id` | Automatically, where the source applies |
| Primary Grail tag | Customer | `primary_tags.<key>` (only the `primary_tags.*` namespace is reserved; full keys are never in the Semantic Dictionary) | By configuration (source, central rules, OpenPipeline) |
| Special fields | Dynatrace | `dt.security_context`, `dt.cost.costcenter`, `dt.cost.product` | By configuration; treated as part of the primary field set |

Shared behavior of all three:

- Available **before data enters the processing pipeline** (when set at the
  source or by central enrichment rules), so usable for OpenPipeline routing and
  Grail bucket assignment from the earliest stage.
- Enriched on logs, metrics, spans, events, problems and relevant Smartscape
  nodes; propagated to derived signals (service metrics, Davis events, Davis
  problems), so alerts carry the same ownership metadata as the triggering data.
- Appear as **top-level fields** in Grail; query them directly in DQL.
- Enriching data increases ingested, retained and queried volume and can affect
  DPS consumption.

Not every primary field exists everywhere: `dt.host_group.id` exists only if a
host group is configured for the host.

## Primary Grail field catalog

All type `string`. `permission` = usable as a condition in IAM record-level
policies.

| Field | Permission-relevant | Meaning / example |
| :- | :- | :- |
| `aws.account.id` | yes | 12-digit AWS account ID, `123456789012` |
| `aws.region` | no | `us-east-1` |
| `azure.subscription` | yes | Subscription ID (GUID) |
| `azure.resource.group` | yes | `demo-backend-rg` |
| `azure.location` | no | `westeurope` |
| `gcp.project.id` | yes | `dynatrace-gcp-extension` |
| `gcp.region` | no | `europe-west3` |
| `k8s.cluster.name` | yes | User-defined cluster name in Dynatrace; not necessarily unique |
| `k8s.namespace.name` | yes | Namespace of the pod |
| `dt.host_group.id` | yes | Host group **name** (not the host group entity ID; that is `dt.entity.host_group`) |
| `dt.space` | yes | Experimental. Space associated with the record |
| `deployment.release_product` | no | Product of the deployable unit, `astroshop` |
| `deployment.release_stage` | no | Deployment environment, `production` |
| `deployment.release_version` | no | Version string, `1.4.1` |

Automatically populated by source:

| Source | Fields filled without configuration |
| :- | :- |
| OneAgent | `dt.host_group.id` (if a host group is set); on Kubernetes also `k8s.cluster.name`, `k8s.namespace.name` |
| Dynatrace Operator (Kubernetes) | `k8s.cluster.name`, `k8s.namespace.name` |
| AWS connection | `aws.account.id`, `aws.region` |
| Azure connection | `azure.subscription`, `azure.resource.group`, `azure.location` |
| Google Cloud connection | `gcp.project.id`, `gcp.region` |
| OTel via OneAgent injection or Operator | `dt.host_group.id`, `k8s.cluster.name`, `k8s.namespace.name` |
| Local extensions | Inherited from the OneAgent host |
| RUM | `frontend.name` (primary field present on every user event and user session) |

On serverless OneAgent deployments these are **not** auto-detected; pass them
with `DT_TAGS` at deploy time: AWS `aws.account.id`, `aws.region`; Azure
`azure.subscription`, `azure.resource.group`, `azure.location`.

## Special fields

| Field | Purpose |
| :- | :- |
| `dt.security_context` | Record-level access control on all telemetry. Propagates to derived data incl. Davis events/problems. Can hold multiple values (array). |
| `dt.cost.costcenter` | Attribute DPS consumption to a cost center |
| `dt.cost.product` | Attribute DPS consumption to a product |

These three are the **only** custom targets accepted outside the
`primary_tags.*` convention (central enrichment rules, OneAgent, Operator
annotations). Any other custom target is rejected.

## Primary Grail tags

- Naming: `primary_tags.<key>`, for example `primary_tags.team`,
  `primary_tags.app`, `primary_tags.stage`.
- Value: string for single-value tags; array of strings for multi-value tags
  (for example `user.sessions` spanning several frontends).
- In central rules and OpenPipeline tag rules you enter only the bare key
  (`team`); Dynatrace adds the `primary_tags.` prefix.
- Attributes that do not follow `primary_tags.<key>` remain regular attributes:
  present on the emitting signal only, not propagated across signal types or to
  Davis events/problems.
- New primary tag keys can take **up to 24 hours** to appear in app filter
  dropdowns; data is already queryable with DQL.

Sources that can set primary Grail tags: OneAgent (installer, `oneagentctl`,
`DT_TAGS`), Kubernetes labels/annotations (central rules, `metadata.dynatrace.com`
annotations, DynaKube attributes), cloud tags (central rules + OpenPipeline
promotion), OpenTelemetry resource attributes (SDK, Collector, Bindplane
Dynatrace Enrichment Processor), host/process metadata (central rules),
Synthetic monitor settings, extension monitoring configurations, OpenPipeline.

## Propagation scope

- Primary Grail fields/tags are propagated globally across metrics, logs, spans
  and events.
- Other fields (for example `java.jar.file`) are local to a signal type. A
  segment or permission rule built on such a field applies only to that signal
  type.
- Rule: for segments, routing or permissions that must work across all signals,
  filter only on primary Grail fields, primary Grail tags or the special fields.
- `SERVICE` Smartscape nodes do **not** carry primary Grail tags. The tags are on
  the spans and service metrics a service produces and on the process,
  container, pod and host it runs on.
- A tag set at a narrower level is not inherited by broader levels (a workload
  label never tags the namespace node).
- Host-level enrichment flows to the host's processes, containers, disks and
  network interfaces and their signals.
- Kubernetes: a primary tag set at node level is not propagated to pods on that
  node.

## Standard tags vs primary Grail tags

| | Standard tags | Primary Grail fields/tags |
| :- | :- | :- |
| Examples | Cloud tags, Kubernetes labels/annotations, host/process tags | `primary_tags.*`, primary fields, special fields |
| Where available | Only on the respective Smartscape node | On every signal and every relevant Smartscape node |
| Routing, bucket assignment, cost allocation, access control on telemetry | Not possible | Possible |

Cloud tags forwarded as "Cloud tag" (`aws.tags.<key>`, `azure.tags.<key>`,
`gcp.labels.<key>`, `gcp.tags.<tag-id>`) and Kubernetes tags forwarded as
`k8s.namespace.label.<key>` etc. are on telemetry but are **not** primary tags
until promoted.

## Smartscape notation for tags

Cloud tags/labels and Kubernetes labels/annotations are named differently on
Smartscape nodes than on records. Use the Smartscape notation (with backticks
in DQL/OpenPipeline source lists) to reach nodes:

| Record field | Smartscape notation |
| :- | :- |
| `aws.tags.*` | `` `tags:aws`[*] `` |
| `gcp.labels.*` | `` `tags:gcp_labels`[*] `` |
| `gcp.tags.*` | `` `tags:gcp_tags`[*] `` |
| `azure.tags.*` | `` `tags:azure`[*] `` |
| `k8s.namespace.label.*`, `k8s.workload.label.*`, `k8s.pod.label.*` | `` `tags:k8s.labels`[*] `` |
| `k8s.namespace.annotation.*`, `k8s.workload.annotation.*`, `k8s.pod.annotation.*` | `` `tags:k8s.annotations`[*] `` |

`dt.security_context` on Smartscape nodes is optional, empty by default, may
hold multiple values and is returned as a list — filter it with `matchesValue`,
not `==`.

## Configure with data fields, not entity IDs

Pipeline routing, bucket selection and segments use DQL matchers on field
names/values, never runtime entity IDs. One matcher such as
`primary_tags.team == "payments"` covers OneAgent hosts, Kubernetes workloads,
AWS resources and OTel instrumentation alike and picks up new deployments that
carry the tag. Benefits: GitOps-friendly (configure before the first entity
exists), lower maintenance, no central rule engine (matchers are evaluated
statelessly at OneAgent startup and during service detection). Keep service
names clean; filter service lists by primary fields/tags instead of encoding
environment/region/team into names.

## Tagging strategy

Principle: follow the tagging strategy that already exists (cloud, Kubernetes,
CMDB such as ServiceNow); select which existing tags become primary tags; do
not create a parallel scheme.

Common attributes:

| Attribute | Example tags |
| :- | :- |
| Ownership | `team=payments` |
| Application | `application=checkout`, `appid=E874`, `cmdbid=CI0001234` |
| Environment | `environment=production` |
| Business unit | `business_unit=ecommerce` |
| Geography | `region=EMEA`, `country=DE` |
| Cost allocation | `costcenter=12345`, `product=checkout-service` |

Rules:

- Start lean: cover ownership and environment first (they unlock access control
  and segmentation).
- Decide per key whether values are constrained: use an allowlist for
  environment, region, security classification; team/app IDs are open-ended.
- Automate from day one via deployment pipelines, Helm, Terraform or OneAgent
  install scripts.
- Promote only tags meaningful on every signal (team, appid, environment,
  business_unit, cmdbid). Leave entity-only metadata (`last_restarted`,
  `deployment-tool`, `helm-version`, `last-audited-by`) as standard tags.
- Configure each tag at the broadest level where everything below shares one
  value (for example `app` and `stage` on the namespace, `team` per workload).

Migration path: (1) assess management zones and auto-tagging rules and map them
to deployment scopes; (2) start enriching at source (OneAgent install, K8s label
enrichment, cloud tag selection); (3) build pipelines, buckets, permissions and
segments on primary fields/tags as DQL matchers; (4) move dashboards, alerts and
workflows from management-zone filtering to segments or field filters.

## Classic auto-tagging vs Latest Dynatrace

| Classic (entity-first) | Latest (data-first) |
| :- | :- |
| Auto-tagging rules tag entities from entity properties and propagate vertically (process group to host and services) | Enrichment at source flows to every signal and Smartscape node; no propagation rules |
| Management zones built from auto-tag conditions, created manually per team/app/env | Segments built from independent dimensions combined at query time |
| Context encoded in host group names, parsed by auto-tag rules | Context set as separate primary tags |
| Naming rules (`builtin:naming.services`) change display names only | Names/context embedded in telemetry; naming rules will be retired |
| Query entity by tag, then fetch its data | Query data directly by primary fields/tags |

In Latest Dynatrace: auto-tagging rules have no effect on Smartscape on Grail and
are not used by any Latest app; management zones are not supported by any
platform feature or app. Both remain only on Classic pages. Central primary tag
configuration supersedes roughly 80% of classic auto-tagging/management-zone
use cases. Infrastructure context previously surfaced by auto-tags
(host group, namespace, cluster, AWS account, Azure subscription) is now a
built-in primary field — retire those rules. Primary Grail field/tag
enrichment does not support Dynatrace Classic.
