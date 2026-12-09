# Central ingest enrichment rules and OpenPipeline primary Grail tag rules

Load this file to create, review or automate central rules
(`builtin:ingest.enrichment.config`) or OpenPipeline primary Grail tag rules
(`builtin:openpipeline.primary-grail-tag`).

## Contents

- [Ingest enrichment configuration](#ingest-enrichment-configuration)
- [Rule types and targets](#rule-types-and-targets)
- [Scopes and priority](#scopes-and-priority)
- [Conditions](#conditions)
- [DPL value extraction](#dpl-value-extraction)
- [Limits](#limits)
- [Settings API schema](#settings-api-schema)
- [Worked example: K8s namespace labels to security and cost](#worked-example-k8s-namespace-labels-to-security-and-cost)
- [Kubernetes legacy schema migration](#kubernetes-legacy-schema-migration)
- [OpenPipeline primary Grail tag rules](#openpipeline-primary-grail-tag-rules)

## Ingest enrichment configuration

Location: **Settings** > **Collect and capture** > **Ingest enrichment
configuration** (or search **Ingest Enrichment Config**). Create: **New rule** >
**Rule type** > source and target > review **Resulting mapping** > **Create**.
Edit/delete/reorder from the row's **More** menu (**Move rule up/down**) or by
dragging.

Prerequisites: OneAgent 1.343+, ActiveGate 1.343+ (1.347+ for K8s
workload/pod rules), Operator 1.10+ (1.11+ for workload/pod), and the new
enrichment schema turned on for the scope.

**Opt-in trap:** until **Settings** > **Kubernetes Telemetry Enrichment** >
**Use new unified enrichment settings** is turned on for the cluster or
environment scope, the legacy Kubernetes enrichment rules stay active. The
ingest enrichment page stays editable and does not warn — rules created there
have no effect for Kubernetes until you opt in. Cloud connections have their own
**Use new unified enrichment settings** toggle on the connection.

Each rule has:

- **Source**: metadata key or literal.
- **Target**: primary field or tag to write.
- **Propagated value**: preview of the effective value; a rule overridden by a
  higher-priority rule shows **Loses to higher value**.
- **Condition** (optional; host/process and custom rules only).

Rules run before the processing pipeline, so their output is usable for
routing, bucket assignment, access control and cost allocation. Rules take
effect within minutes (OneAgent: next refresh, ~5 min; Kubernetes: up to 15
min and only for pods created afterwards — restart pods; cloud: up to 10 min).

## Rule types and targets

| Rule type (UI) | API `type` | Source written to telemetry | Allowed targets |
| :- | :- | :- | :- |
| Kubernetes namespace label | `K8S_NAMESPACE_LABEL` | `k8s.namespace.label.<key>` | Cost product, Security context, Cost center, Kubernetes tag, Primary tag |
| Kubernetes namespace annotation | `K8S_NAMESPACE_ANNOTATION` | `k8s.namespace.annotation.<key>` | same |
| Kubernetes workload label | `K8S_WORKLOAD_LABEL` | `k8s.workload.label.<key>` | same |
| Kubernetes workload annotation | `K8S_WORKLOAD_ANNOTATION` | `k8s.workload.annotation.<key>` | same |
| Kubernetes pod label | `K8S_POD_LABEL` | `k8s.pod.label.<key>` | same |
| Kubernetes pod annotation | `K8S_POD_ANNOTATION` | `k8s.pod.annotation.<key>` | same |
| AWS tag | `AWS_TAG` | `aws.tags.<key>` | Cost product, Security context, Cost center, Cloud tag (no Primary tag) |
| GCP label | `GCP_LABEL` | `gcp.labels.<key>` | same as AWS |
| GCP tag | `GCP_TAG` | `gcp.tags.<tag-id>` | same as AWS |
| Azure tag | `AZURE_TAG` | `azure.tags.<key>` | same as AWS |
| Host/Process property | `HOST_PROCESS_PROPERTY` | — | Cost product, Security context, Cost center, Primary tag |
| Custom value | `CUSTOM` | literal | Cost product, Security context, Cost center, Primary tag |

Notes:

- Workload and pod rule types are rolling out and may be invisible; namespace
  types are available. Host/process property rules are rolling out (OneAgent
  1.343+).
- Kubernetes rules need `metadataEnrichment` enabled in the DynaKube.
- Host/Process property source: pick from a curated list (cloud, Kubernetes,
  host, process, Cloud Foundry, OS, general) or **Custom / other**; replace
  `<key>` placeholders. Example input fields: `dt.host_group.id`, `host.name`,
  `host.tags.<key>`, `k8s.cluster.name`, `k8s.namespace.name`,
  `aws.account.id`.
- **Primary tag name** is the bare key; stored as `primary_tags.<name>`. The
  special fields are stored under their own names.
- Which component evaluates: Kubernetes rules → Operator and ActiveGate (values
  passed to OneAgent code modules); Host/Process property → OneAgent; cloud tag
  rules → cloud connection only.

## Scopes and priority

| Scope | API scope | Used by |
| :- | :- | :- |
| Environment | `environment` | All; tenant-wide default |
| Kubernetes cluster | `KUBERNETES_CLUSTER` (`KUBERNETES_CLUSTER-<id>`) | Operator/ActiveGate (Kubernetes and Custom rules) |
| Host group | `HOST_GROUP` (`HOST_GROUP-<id>`) | OneAgent (Host/process and Custom rules) |
| AWS account | `AWS_ACCOUNT` (`AWS_ACCOUNT-aws.account.id:<account-id>`) | AWS connection |
| Azure subscription | `AZURE_MICROSOFT_RESOURCES_SUBSCRIPTIONS` | Azure connection |
| GCP project | `GCP_PROJECT` | GCP connection |

- Narrower-scope rules merge with environment rules and win for the same
  target (environment rules are appended after scope rules).
- Within a scope, rules are evaluated top-down; for each target the first rule
  that yields a value wins.
- Open a scope from the entity page (cluster, host group) > **Settings** >
  **Ingest Enrichment Config**, or **Go to scope** on the settings page.
- Prefer scoping rules to a host group, cluster or account rather than
  environment-wide; it keeps rules targeted and leaves room for overrides.
- OneAgent code modules on ECS Fargate have no host group: only environment
  rules reach them (limit with a condition).

## Conditions

Only for Host/Process property and Custom rules evaluated by OneAgent;
Kubernetes and cloud rules ignore conditions. Empty condition = all signals in
scope.

| Function | Use | Example |
| :- | :- | :- |
| `matchesValue` | Equals; `*` for prefix/suffix/substring | `matchesValue(aws.account.id, "123456789012")`, `matchesValue(dt.process_group.detected_name, "*app.jar")` |
| `matchesPhrase` | Contains / begins / ends with | `matchesPhrase(host.name, "prod")` |
| `isNull` | Field absent | `isNull(dt.security_context)` |
| `isNotNull` | Field present | `isNotNull(k8s.namespace.name)` |

Combine with `AND`, `OR`, `NOT`:
`isNotNull(k8s.namespace.name) AND NOT matchesValue(k8s.namespace.name, "kube-system")`.
Not supported: nested functions (`matchesValue(matchesValue(...), true)`,
`isNull(isNotNull(x))`), regex, any other DQL matcher function.

## DPL value extraction

Host/Process property rules only, toggle **Override value with DPL expression**
(API `valueExtraction`). Supported subset: `LD`/`LDATA`; anchors
`BOS`/`BOF`, `EOS`/`EOF`; single/double-quoted literals; character groups
(`[a-z]`, `[^abc]`, `!` negation, escapes `\t \r \n \\`); sequence and
alternative groups (nested); quantifiers `* + {min,max} {min,} {,max} {val}`,
optional `?`, export name `:value`. If the pattern does not match, no tag is
written (no partial output).

Host name `<env>-<team>-<region>-<role>-<index>` → five rules on source
`host.name`, condition `matchesPhrase(host.name, "*-*-*-*-*")`:

| Target | Expression |
| :- | :- |
| `environment` | `LD:value'-'LD'-'LD'-'LD'-'LD` |
| `team` | `LD'-'LD:value'-'LD'-'LD'-'LD` |
| `region` | `LD'-'LD'-'LD:value'-'LD'-'LD` |
| `role` | `LD'-'LD'-'LD'-'LD:value'-'LD` |
| `index` | `LD'-'LD'-'LD'-'LD'-'LD:value` |

## Limits

| Limit | Value |
| :- | :- |
| Rules per scope | 50 |
| Cloud tag rules per scope (AWS/Azure/GCP) | 20 (count toward 50) |
| Unique primary tag targets per scope | 20 (several rules to one tag count once) |
| Target length | 1–350 chars |
| Value source length | 1–2048 chars |
| DPL expression length | 1–2048 chars |
| Primary tags per host or process | 20; excess silently dropped |

Dynatrace Classic is not supported.

## Settings API schema

Schema `builtin:ingest.enrichment.config`; read with a token having
`settings.read`: `GET /api/v2/settings/schemas/builtin:ingest.enrichment.config`.

| Property | Required | Meaning |
| :- | :- | :- |
| `type` | yes | Enum from the rule-type table |
| `valueSource` | yes | Key (K8s, cloud, host/process) or literal (`CUSTOM`) |
| `valueExtraction` | no | DPL; only for `HOST_PROCESS_PROPERTY` |
| `target` | yes | `primary_tags.<key>`, `dt.security_context`, `dt.cost.costcenter`, `dt.cost.product`, or forwarded tag such as `k8s.namespace.label.<key>` |
| `condition` | no | DQL condition |

Example values (from the migration reference):

```json
{ "type": "K8S_NAMESPACE_LABEL", "valueSource": "domain", "target": "primary_tags.domain" }
```

## Worked example: K8s namespace labels to security and cost

Namespace labels `team: <team>` and `cost-unit: <bu>`. Rules in order:

1. Kubernetes namespace label `team` → Security context
2. Kubernetes namespace label `cost-unit` → Cost center
3. Kubernetes namespace label `team` → Cost product
4. Custom value `untagged` → Security context, condition
   `isNull(dt.security_context)` (fallback for unlabeled namespaces)

Result for `team: payments`, `cost-unit: fintech`: `dt.security_context:
payments`, `dt.cost.costcenter: fintech`, `dt.cost.product: payments`;
unlabeled namespaces get `dt.security_context: untagged`. Add the rules at the
cluster scope to restrict them to one cluster.

## Kubernetes legacy schema migration

| | Legacy | New |
| :- | :- | :- |
| Schema | `builtin:kubernetes.generic.metadata.enrichment` | `builtin:ingest.enrichment.config` |
| Inheritance | Cluster rules **replace** environment rules | Cluster rules **merge** with environment rules (cluster wins) |
| Domain tags | `primaryGrailTag` flag | **Kubernetes tag** target |
| Primary tags on edge | Not supported | **Primary tag** target |

- Opt-in available from Dynatrace 1.345 per cluster or environment. If the new
  schema has no rules for that scope, existing rules are copied automatically
  (originals untouched; you can switch back). If rules exist, nothing migrates.
- A legacy `primaryGrailTag: true` rule becomes two rules: domain tag
  (`k8s.namespace.label.<key>`) plus `primary_tags.<key>`; the new key is
  lowercased and disallowed characters become `_`.
- Rules defined at both levels can change behavior after migration (merge vs
  replace): for example an environment `department → dt.cost.costcenter` rule
  starts applying on clusters that had their own rules.
- To skip auto-migration, create at least one object in the new schema before
  opting in; to re-trigger, delete all rules in that scope and opt in again.
  Repeated opt-in/out does not duplicate rules.
- Older UI path (legacy): **Settings** > **Cloud and virtualization** >
  **Kubernetes telemetry enrichment** > **Add rule** (metadata type, source,
  target special field, or **Enrich telemetry with label/annotation directly**
  for a custom primary tag). Namespace level only; rules take up to 45 minutes;
  `kubectl -n dynatrace rollout restart deployment dynatrace-operator` applies
  them immediately; then restart application pods.

## OpenPipeline primary Grail tag rules

Use to promote existing record fields to `primary_tags.*` globally (any record
type, evaluated before ingest preprocessing and routing), or as a fallback.

Prerequisites: `settings:objects:write` on `builtin:openpipeline.primary-grail-tag`;
source fields must be top-level with single string/numeric values (normalize
afterwards with a DQL processor if needed). Available since Dynatrace 1.342.

Steps: **Settings** > **Process and contextualize** > **OpenPipeline** >
**Primary Grail tags** > **New rule**:

1. Rule name.
2. **Primary Grail tag field name**: key after the fixed `primary_tags.` prefix
   (`env` → `primary_tags.env`).
3. Matching condition — default `true` matches everything and **overwrites**
   existing `primary_tags.<key>` values (including Operator- or
   `DT_TAGS`-provided ones). Use `isNull(primary_tags.<key>)` to only fill gaps.
4. Ordered source fields; the first non-null value wins. For cloud tags or
   Kubernetes labels/annotations add the Smartscape notation as an extra source
   or nodes are not tagged.
5. **Keep source field**: on keeps sources and sets tags on top-level and nested
   fields; off removes sources (primary fields and important Semantic Dictionary
   fields such as `k8s.namespace.name`, `aws.account.id` are always kept) and
   does not set tags on nested fields.
6. **Save and close**.

Consolidation example — one rule `team`, condition `isNull(primary_tags.team)`,
sources in order: `aws.tags.team`, `` `tags:aws`[team] ``, `azure.tags.team`,
`` `tags:azure`[team] ``, `gcp.labels.team`, `` `tags:gcp_labels`[team] ``,
`k8s.namespace.label.team`, `` `tags:k8s.labels`[team] ``.

Other OpenPipeline options:

- Processors in a custom pipeline (Add fields, Inline lookup, DQL) when values
  need transformation or combination; they run after routing.
- **Set security context** processors (spans, logs, metrics) to derive
  `dt.security_context`.
- Cost Allocation stage to map deployment fields (`dt.host_group.id`,
  `host.name`, `k8s.cluster.name`, `k8s.namespace.name`) to
  `dt.cost.costcenter` / `dt.cost.product`.
- Scope OpenPipeline primary tag rules (global) vs signal-specific processing
  rules by how broadly the enrichment must apply. Max primary tag keys per
  record follow general OpenPipeline limits.
