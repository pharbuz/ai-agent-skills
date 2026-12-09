# Enrichment by data source

Load the section for the source the user's telemetry comes from. Each section
gives the ordered options, exact syntax, precedence, coverage and limits.
Central rule details (rule types, conditions, DPL) are in
[ingest-enrichment-rules.md](ingest-enrichment-rules.md).

## Contents

- [General fallback order](#general-fallback-order)
- [OneAgent](#oneagent)
- [Kubernetes (Dynatrace Operator)](#kubernetes-dynatrace-operator)
- [AWS, Azure, Google Cloud](#aws-azure-google-cloud)
- [OpenTelemetry](#opentelemetry)
- [Real User Monitoring](#real-user-monitoring)
- [Synthetic](#synthetic)
- [Extensions](#extensions)
- [Verification queries](#verification-queries)

## General fallback order

Stop at the first step that meets the need; each step adds effort.

1. Built-in primary fields (cluster, namespace, host group, cloud account) —
   nothing to configure.
2. Enrich at deployment/source (OneAgent host tags, `DT_TAGS`, Kubernetes
   annotations, OTel resource attributes, Bindplane Dynatrace Enrichment
   Processor, Synthetic/extension settings).
3. Central ingest enrichment rules (promote K8s labels/annotations, cloud tags,
   host/process properties, or literals) — no deployment changes.
4. OpenPipeline: primary Grail tag rules (before routing) or processors inside a
   custom pipeline (after routing). Last resort.

At-source enrichment beats OpenPipeline because the value exists before routing
and bucket selection. Values derived by processors in a pipeline cannot
influence the route that selected that pipeline. Pipeline groups can run
base-pipeline processors before the member-pipeline placeholder.

## OneAgent

Versions: primary field/tag enrichment needs OneAgent 1.333+; ingest
enrichment configuration needs OneAgent 1.343+; multi-value host-level
`dt.security_context` needs 1.349+. Dynatrace Classic is not supported.

### Options (in order)

1. Built-in: `dt.host_group.id`; on Kubernetes also cluster/namespace.
2. At source:
   - Host level — applies to host and all its Smartscape nodes (processes,
     containers, disks, network interfaces). Modes: Full-Stack, Infrastructure,
     Discovery.
     ```bash
     # Linux installer
     Dynatrace-OneAgent-Linux.sh --set-host-tag="primary_tags.environment=production" --set-host-tag="dt.security_context=confidential"
     ```
     ```powershell
     .\Dynatrace-OneAgent-Windows.exe --set-host-tag="primary_tags.environment=production" --set-host-tag="dt.security_context=confidential"
     ```
     ```bash
     # existing installation
     oneagentctl --set-host-tag="dt.cost.costcenter=12345"
     oneagentctl --set-host-tag="primary_tags.team=bravo"
     ```
     Bulk alternative: **Deployment status** > **OneAgents** > filter hosts >
     select all > `modify host properties` (or `modify host tags`) > **Run
     action** > add key-value pairs > **Apply**. OneAgent restarts; logs are
     enriched after the log module restarts, spans need a restart of the
     monitored application.
   - Process level — `DT_TAGS` environment variable, space-separated pairs,
     keep the `primary_tags.` prefix. Modes: Full-Stack, Infrastructure,
     Discovery, Application-only. Use for shared hosts and serverless/managed
     platforms (AWS Lambda, Azure Functions, ECS on Fargate).
     ```bash
     DT_TAGS="primary_tags.environment=production primary_tags.team=bravo primary_tags.application=payment-processing" java -jar checkout-service.jar
     ```
3. **Ingest enrichment configuration** (**Settings** > **Collect and capture** >
   **Ingest enrichment configuration**): host/process property or custom rules;
   no host change, no restart; applied on the next agent refresh (about 5 min).
   Scopes: environment and host group (host group wins). Enrichments on a host
   are inherited by its processes, containers, disks and network interfaces.
4. OpenPipeline primary Grail tag rules.

Multiple `dt.security_context` values:

- Host level (1.349+): repeat `--set-host-tag="dt.security_context=<v>"`;
  remove one value with `oneagentctl --remove-host-tag=dt.security_context=<v>`.
- Process level: JSON array, `DT_TAGS='dt.security_context=["team-a","team-b"]'`.
- A process-level `dt.security_context` replaces the whole host-level set (no
  merge).
- `--set-host-property=dt.security_context` is deprecated; use
  `--set-host-tag`.
- After changing `dt.security_context`, restart deep-monitored and
  OTel-monitored processes.

### Precedence

1. Process level (`DT_TAGS`) 2. Host level (installer/`oneagentctl`)
3. Ingest enrichment rule. Host tags fill keys the process did not set.
Within one source the first matching rule wins. Rules applied by the Dynatrace
Operator (Kubernetes rules, pod annotations) count as at-source and beat other
ingest enrichment rules for the same key regardless of rule order.

Worked example: host `business_unit=ecommerce, environment=dev`; .NET process
`DT_TAGS` `business_unit=finance, team=alpha` → result `finance, alpha, dev`.

### Limits

- Max 20 primary tags per host or process (combined); process tags win, then
  host tags fill up; excess is silently dropped with no warning. Example: 20
  host + 10 new process tags → 10 process + first 10 host.
- Enriching all data of a host from a process or service property is not
  supported.
- Existing tags reach all signals only with the `primary_tags.*` prefix.
- Other components' data is not enriched by OneAgent (Kubernetes platform
  events/metrics need Kubernetes metadata enrichment).
- The OneAgent guide lists cloud tags as "not yet available as input fields
  for OneAgent", while the AWS/Azure guides (OneAgent 1.343+, rolling out) use
  the instance tags OneAgent reads from instance metadata as **Host/process
  property** sources (`aws.tags.<key>`, `azure.tags.<key>`). If such a rule
  produces nothing, check the OneAgent version and instance-metadata tag access,
  then fall back to `DT_TAGS` or host tags.
- Application-only PaaS on hyperscalers (Azure App Service, AWS Elastic
  Beanstalk, Google App Engine): OneAgent cannot read resource tags.

### Coverage

| Environment | Host level | `DT_TAGS` | Ingest enrichment config |
| :- | :- | :- | :- |
| Linux/Windows hosts | yes | yes | yes |
| OneAgent extensions | yes | yes | yes |
| Kubernetes workloads (via Operator; Cloud Native Full Stack or Application Monitoring, not Classic Full Stack) | yes | yes | yes |
| AWS Lambda, Azure Functions | no | yes | no (code module only; would add startup latency) |
| Amazon ECS on Fargate | no | yes | yes, environment scope only (no host group) |
| Mainframe | no | process level via `zremoteagentuserconfig.conf`, not `DT_TAGS` | no |

OneAgent-collected logs carry `DT_TAGS` tags; logs arriving another way (for
example CloudWatch Logs via the AWS connection) do not.

Fargate: use **Custom value** rules at environment scope with a condition such
as `matchesValue(aws.ecs.cluster, "*:cluster/<cluster-name>")` (the field holds
the cluster ARN), or set `DT_TAGS` in the container definition. Custom value
rules with a condition apply only to OneAgent data.

EC2/Azure VMs with OneAgent: OneAgent exposes instance tags as host properties
`aws.tags.<key>` / `azure.tags.<key>`; map them with **Host/Process property**
rules at host-group scope. On AWS, enable access to instance tags in instance
metadata first (off by default). Cloud tag rules apply only to data arriving via
the cloud connection; OneAgent does not evaluate them.

## Kubernetes (Dynatrace Operator)

Versions: Operator 1.10+, OneAgent 1.333+, ActiveGate 1.343+. Workload/pod rule
types and workload-level annotations: Operator 1.11+, ActiveGate 1.347+. Primary
tag target in central rules: Operator 1.10+ (1.11+ for workload/pod), Dynatrace
1.348+, ActiveGate 1.345+.

Prerequisite for every option:

```yaml
spec:
  metadataEnrichment:
    enabled: true
```

Default enrichment covers all namespaces except `kube-*`, `openshift-*`,
`gke-*`, `gmp-*` and the Operator namespace. A `namespaceSelector` limits
enrichment to matching namespaces; others get incomplete fields. Prefer no
selector or one that matches all monitored namespaces.

### Options (try in order)

1. Built-in `k8s.cluster.name`, `k8s.namespace.name`.
2. Central rules promoting existing labels/annotations (no manifest change).
   Target **Primary tag** writes `primary_tags.<key>` on the edge; target
   **Kubernetes tag** forwards `k8s.<level>.<label|annotation>.<key>` and needs
   an OpenPipeline primary Grail tag rule to become a primary tag. Two rules on
   one source can populate both targets. Changes take up to 15 min; restart
   pods (enrichment applies when a pod is scheduled). Rules created before the
   DynaKube is deployed apply immediately.
3. Dedicated annotations `metadata.dynatrace.com/<key>` on Namespace, workload
   object metadata (not its pod template) or Pod:
   ```yaml
   metadata:
     annotations:
       metadata.dynatrace.com/primary_tags.team: payments
       metadata.dynatrace.com/primary_tags.environment: production
       metadata.dynatrace.com/dt.security_context: confidential
       metadata.dynatrace.com/dt.cost.costcenter: it_services
       metadata.dynatrace.com/dt.cost.product: fin_app
   ```
   Any other `metadata.dynatrace.com/<key>` is ignored. Level precedence: pod >
   workload > namespace. Pod annotations do not enrich Kubernetes platform
   metrics, Kubernetes events, Smartscape entities or Prometheus metrics (logs
   and spans only); use namespace level for those.
4. DynaKube attributes:

   | Field | Scope |
   | :- | :- |
   | `.spec.resourceAttributes` | All signals: OneAgent injection, OTLP exporter injection, standalone log monitoring, ActiveGate |
   | `.spec.oneAgent.<mode>.additionalResourceAttributes` | OneAgent only; overrides duplicates in `resourceAttributes` |
   | `.spec.otlpExporterConfiguration.additionalResourceAttributes` | OTLP exporter only; overrides duplicates |

   ```yaml
   apiVersion: dynatrace.com/v1beta6
   kind: DynaKube
   spec:
     resourceAttributes:
       primary_tags.team: 'alpha'
     oneAgent:
       cloudNativeFullStack:
         additionalResourceAttributes:
           primary_tags.team: 'charly'
   ```
   Keys with `primary_tags.` become primary tags; the three special fields are
   supported. Operator writes OneAgent attributes to `dt_node_metadata.properties`,
   `dt_metadata.properties`, `dt_metadata.json` and the `metadata.dynatrace.com`
   pod annotation; OTLP attributes to `OTEL_RESOURCE_ATTRIBUTES` and the pod
   annotation; standalone log monitoring and ActiveGate use only
   `.spec.resourceAttributes`. Use distinct keys in OneAgent vs OTLP
   `additionalResourceAttributes` when both inject the same pod (same key =
   undefined behavior). Key sanitization: characters outside `a-zA-Z0-9-_.` are
   replaced and leading/trailing non-alphanumerics stripped (warning); empty
   result, collisions, or keys over 63 characters are errors.
5. OpenPipeline (last resort).

Precedence across sources: `metadata.dynatrace.com` annotations > DynaKube
resource attributes > central rules.

Coverage: central rules and dedicated annotations both reach Grail traces,
OneAgent metrics, JMX/PMI metrics, service metrics, Kubernetes platform
metrics, Kubernetes events, Smartscape Kubernetes entities, Prometheus scraping,
OneAgent log module logs, FluentBit logs, OTel Collector spans/metrics/logs and
OneAgent events (OneAgent-based items need Cloud Native Full Stack or
Application Monitoring).

After configuration: fields land on emitted telemetry, not as properties in the
Kubernetes entity details. From Dynatrace 1.348 the Kubernetes app offers
filter-bar/facet filtering, a primary tag column and built-in dashboard filters.

Setup checks: rule metadata type (Label/Annotation/Literal) and exact key;
source exists (`kubectl get namespace <name> -o yaml`); `metadataEnrichment`
enabled and `namespaceSelector` matches; pod has `metadata.dynatrace.com/`
annotations (`kubectl get pod <pod> -o yaml`).

Legacy schema migration (`builtin:kubernetes.generic.metadata.enrichment` →
`builtin:ingest.enrichment.config`): see
[ingest-enrichment-rules.md](ingest-enrichment-rules.md#kubernetes-legacy-schema-migration).

## AWS, Azure, Google Cloud

Requires Dynatrace 1.348+ and **new** cloud connections (Cloud Platform
Monitoring). Classic connections (via ActiveGate) are not supported — upgrade
them first.

Built-in: AWS `aws.account.id`, `aws.region`; Azure `azure.subscription`,
`azure.resource.group`, `azure.location`; GCP `gcp.project.id`, `gcp.region`.

Options are alternatives, not steps:

1. Central rules (recommended): rule type **AWS tag**, **Azure tag**, **GCP
   label** (label key, e.g. `team`) or **GCP tag** (tag ID, e.g.
   `payroll/app`). Targets: **Security context**, **Cost center**, **Cost
   product**, or **Cloud tag**. **Primary tag is not a target for cloud rules.**
   To get `primary_tags.*`, forward with **Cloud tag**, then add an OpenPipeline
   primary Grail tag rule with two sources: the record field and the Smartscape
   notation (Smartscape source needs Dynatrace 1.343+):
   - AWS: `aws.tags.team` and `` `tags:aws`[team] ``
   - Azure: `azure.tags.team` and `` `tags:azure`[team] ``
   - GCP: `gcp.labels.team` and `` `tags:gcp_labels`[team] ``
   One rule can list equivalents from all clouds and Kubernetes.
   Key transformation: AWS keys are lowercased, whitespace becomes `_`, and
   characters other than digits, ASCII letters, `.` and `_` are stripped
   (`My TEAM` → `aws.tags.my_team`). GCP tag ID `payroll/app` →
   `gcp.tags.payroll.app`. Values keep their original form. A **Custom** rule
   can write a literal to the special fields or directly as a primary tag.
2. OneAgent on cloud compute (OneAgent 1.343+; AWS and Azure): **Host/process
   property** rule using the instance tag as source; target any special field or
   **Primary tag**.
3. OpenPipeline processing (last resort).

Scopes: AWS account, Azure subscription, GCP project (cloud connections only),
Kubernetes cluster (Operator/ActiveGate: Kubernetes and Custom rules), host
group (OneAgent: Host/process and Custom rules), environment. Environment rules
are appended after scope-specific ones; first rule for a target wins.

Connection-level enrichment migration: **Settings** > **Collect and capture** >
**Cloud and virtualization** > **AWS** / **Azure** / **GCP (Preview)** > connection
> **Manage** > **Use new unified enrichment settings**. First enabling migrates
existing connection-based enrichment to central configuration automatically. In
1.348 the toggle exists only for new connections; existing connections get it
from 1.349. Connection-based enrichment will be phased out. Cloud connection
settings also offer **Tag enrichment** (propagate a tag key's value to all
signals) and **Dynatrace attribute enrichment** (map a tag to a special field)
where central configuration is not yet available.

Changes to `builtin:ingest.enrichment.config` or
`builtin:openpipeline.primary-grail-tag` take up to 10 minutes for cloud data.
Only explicitly selected cloud tags are enriched; unselected tags remain
regular tags on Smartscape entities. For cost/department from a combination of
tags, derive in OpenPipeline. Cloud tags do not automatically enrich process- and
service-level signals of OneAgent-monitored compute; use `DT_TAGS` or host
property rules.

ECS on Fargate cloud data: put AWS tags on both the ECS service and the cluster
(ECS cloud metrics are reported against the cluster) and propagate service tags
to tasks. CloudWatch log records get AWS tags only when Dynatrace links them to
their AWS resource.

## OpenTelemetry

Built-in fields arrive automatically if OTel data goes through OneAgent
injection or the Operator. For direct OTLP or Collector paths, enrich at source:

```bash
export OTEL_RESOURCE_ATTRIBUTES="primary_tags.team=alpha,primary_tags.app=myapp,dt.security_context=confidential,dt.cost.costcenter=12345"
```

```yaml
processors:
  resource:
    attributes:
      - key: primary_tags.team
        value: 'alpha'
        action: upsert
      - key: dt.security_context
        value: 'confidential'
        action: upsert
```

- `OTEL_RESOURCE_ATTRIBUTES` is comma-separated; `DT_TAGS` is space-separated.
- Collector `upsert` overrides SDK values; `insert` adds only if absent.
- Precedence (last writer wins): OpenPipeline > Collector > SDK.
- No central configuration for standalone OTel attributes yet; for OTel from
  Kubernetes workloads, Kubernetes central rules work today.
- The Collector can add Kubernetes metadata including primary fields.
- Bindplane: add the Dynatrace Enrichment Processor to set `primary_tags.*` and
  the special fields before data reaches Dynatrace.
- Coverage: spans, metrics, logs (resource attributes and OpenPipeline);
  service metrics derived from spans get resource-level primary fields/tags and
  `dt.security_context` automatically (not via OpenPipeline).
- Only the exact `primary_tags.<key>` convention is recognized.

## Real User Monitoring

RUM data enters via the `rumagent` ingest source; tagging cannot be configured
at source and ingest enrichment rules do not reach it. Use OpenPipeline
processors per configuration scope, anchored on `frontend.name`. Put processors
in a base pipeline at the top of a pipeline group so tags exist before team
pipelines.

Scopes (**Settings** > **Process and contextualize** > **OpenPipeline** > …):
Smartscape events (FRONTEND nodes), User events, User sessions, Events, Davis
events, Business events, Metrics. Apply changes in each scope separately.

- One frontend group → one team: **Add fields** processor, condition
  `isNull(primary_tags.team) and matchesValue(frontend.name, {"Astroshop", "Astroshop Mobile"})`,
  field `primary_tags.team` = `shop-team`. `matchesValue` is case-insensitive
  and supports wildcards (`"Astroshop*"`); use `==` for case-sensitive. One
  processor per team; `isNull` makes the first match win.
- Many names → many teams: **Inline lookup** processor, condition
  `isNull(primary_tags.team) and isNotNull(frontend.name)`, source
  `frontend.name`, target `primary_tags.team`, empty default, key/value table.
  Exact match only; all inline lookup tables in a pipeline (incl. groups) share
  a 100 KB limit.
- User sessions: `frontend.name` is an array; use a **DQL** processor:
  ```dql
  fieldsAdd primary_tags.team = arrayRemoveNulls(array(
    if(in(frontend.name, {"Astroshop", "Astroshop Mobile"}), "shop-team"),
    if(in(frontend.name, {"Checkout", "Checkout Beta"}), "checkout-team")
  ))
  ```
  Matching condition alternative: `arrayContains(frontend.name, "Astroshop") and isNull(primary_tags.team)`.
- `dt.security_context` for RUM: DQL processors in the relevant scopes.

## Synthetic

Configure per monitor (Browser, HTTP, NAM): **Synthetic** > monitor > **Edit** >
**Primary Grail tags**, or `primaryGrailTags` in the monitor API body:

```json
{ "primaryGrailTags": [ { "key": "team", "value": "team-payments" } ] }
```

Tags go to the monitor's events, metrics and Smartscape node at every execution;
nothing is inherited from location, host group or other entities, and ingest
enrichment rules do not reach Synthetic. Limits: key and value required; key
≤ 50 chars, value ≤ 200 chars; one value per key; max 10 tags per monitor;
private locations need ActiveGate 1.331+.

## Extensions

Prerequisites: OneAgent 1.343+, ActiveGate 1.343+, EEC 1.343+.

| Type | Primary fields | Primary tags |
| :- | :- | :- |
| Local (on OneAgent) | Inherited from host only; cannot be configured (`primaryFields` ignored) | Inherited from host + configurable |
| Remote (on EEC) | Configurable | Configurable |

Set in **Extensions** > extension > monitoring configuration: per endpoint
(in the endpoint form) or whole configuration (last page), sections **Primary
fields** / **Primary tags**. API: `PUT
/api/v2/extensions/{extensionName}/monitoringConfigurations/{configurationId}`
with top-level `primaryTags` / `primaryFields` arrays of `{"key","value"}`;
tag keys are written with the prefix, e.g. `"key": "primary_tags.team"`.
Per-endpoint location depends on the extension schema.

Precedence: endpoint > configuration > host (local only). Max 20 primary tags
per monitoring configuration; excess silently dropped. Segments filter extension
signal data, not entities created by extensions.

## Verification queries

```dql
fetch logs
| filter k8s.namespace.name == "checkout" AND primary_tags.team == "payments"
```

```dql
fetch spans
| filter primary_tags.team == "bravo" AND primary_tags.environment == "production"
```

```dql
fetch bizevents
| filter dt.cost.costcenter == "it_services"
| summarize sum(value), by: {dt.cost.product}
```

```dql
timeseries request_count = sum(dt.service.request.count),
  filter: primary_tags.app == "astroshop",
  by: { primary_tags.team, dt.smartscape.service }
```

```dql
smartscapeNodes "AWS*"
| filter primary_tags.app == "astroshop"
| fieldsKeep name, type, primary_tags.team, primary_tags.app, primary_tags.stage
```

```dql
smartscapeNodes "HOST"
| filter matchesValue(dt.security_context, "astroshop-prod")
| fieldsKeep name, dt.security_context
```

```dql
fetch dt.synthetic.events
| filter primary_tags.team == "team-payments"
| filter result.state == "FAIL"
| fields timestamp, monitor.name, event.type, primary_tags.team, result.state
```

```dql
timeseries av = avg(dt.synthetic.http.availability),
  by: { primary_tags.team },
  filter: isNotNull(primary_tags.team)
```

```dql
fetch user.sessions
| filter matchesValue(primary_tags.team, "shop-team")
| summarize avg(duration), by: {primary_tags.team, frontend.name}
```

Use `matchesValue` for fields that may hold several values
(`dt.security_context` is returned as a list on Smartscape nodes;
`primary_tags.*` on `user.sessions` is an array). The documentation filters
these with `matchesValue` rather than `==`.
