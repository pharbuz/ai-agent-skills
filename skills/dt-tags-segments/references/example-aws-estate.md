# End-to-end example: one tag schema across an AWS estate

Load this file when a user needs a complete, multi-source rollout plan. Adapt
names; keep the structure (rule per scope, fixed-value pair per scope,
OpenPipeline only where rules can't reach).

Estate: EKS cluster under Dynatrace Operator; EC2 instance with OneAgent; RDS
instance; Lambda function with OneAgent; ECS service on Fargate with the
OneAgent code module; AWS connection; RUM storefront; Synthetic browser monitor.

## Schema

| Tag | Value | Source |
| :- | :- | :- |
| `primary_tags.app` | `astroshop` | Namespace label (same for the app) |
| `primary_tags.stage` | `prod` | Namespace label (per environment) |
| `primary_tags.team` | per service | Workload label / AWS resource tag |
| `dt.security_context` | `astroshop-prod` | Fixed value (Custom value rule) |
| `dt.cost.costcenter` | `cc-4711` | Fixed value (Custom value rule) |

Set each tag at the broadest level where everything below shares one value.
Rules apply only in their own scope, so repeat the two fixed-value Custom rules
in every scope.

## Rules per scope

All in **Settings** > **Collect and capture** > **Ingest enrichment
configuration**, selecting the scope (API scope IDs `KUBERNETES_CLUSTER-<id>`,
`HOST_GROUP-<id>`, `AWS_ACCOUNT-aws.account.id:<account-id>`).

| Scope | Rule type | Source | Target |
| :- | :- | :- | :- |
| EKS cluster | Kubernetes namespace label | `app` | Primary tag `app` |
| EKS cluster | Kubernetes namespace label | `stage` | Primary tag `stage` |
| EKS cluster | Kubernetes workload label (Operator 1.11+, AG 1.347+) | `team` | Primary tag `team` |
| EC2 host group | Host/Process property | `aws.tags.team` / `aws.tags.app` / `aws.tags.stage` | Primary tag `team` / `app` / `stage` |
| AWS account | AWS tag | `team` / `app` / `stage` | Cloud tag |
| Environment + condition `matchesValue(aws.ecs.cluster, "*:cluster/astroshop")` | Custom value | `checkout` / `astroshop` / `prod` | Primary tag `team` / `app` / `stage` |
| every scope above | Custom value | `astroshop-prod` / `cc-4711` | Security context / Cost center |

Notes:

- EKS: enable `spec.metadataEnrichment.enabled: true`; restart pods after
  label changes.
- EC2: enable instance tags in instance metadata (off by default in AWS).
  The `AWS_EC2_INSTANCE` node itself comes from the AWS connection.
- AWS account: then add OpenPipeline primary Grail tag rules (**Settings** >
  **Process and contextualize** > **OpenPipeline** > **Primary Grail tags** >
  **New rule**) per key: field name `team`, condition
  `isNull(primary_tags.team)`, sources `aws.tags.team` and
  `` `tags:aws`[team] ``; repeat for `app`, `stage`. Keeping `isNull` prevents
  overwriting the Operator's pod value and Lambda's `DT_TAGS`.
- Lambda does not load ingest enrichment configuration:
  ```hcl
  environment {
    variables = {
      DT_TAGS = "primary_tags.team=checkout primary_tags.app=astroshop primary_tags.stage=prod"
    }
  }
  ```
- Fargate: code module loads only environment-scope rules (no host group).
  For cloud data, tag the ECS service and cluster and propagate service tags to
  tasks.
- RUM: in Smartscape events, User events, Events, Davis events, Business events
  and Timeseries/Metrics scopes add a DQL processor, condition
  `frontend.name == "Astroshop" and isNull(primary_tags.team)`:
  ```dql
  fieldsAdd primary_tags.team = "storefront",
            primary_tags.app = "astroshop",
            primary_tags.stage = "prod",
            dt.security_context = "astroshop-prod",
            dt.cost.costcenter = "cc-4711"
  ```
  User sessions: condition `arrayContains(frontend.name, "Astroshop") and isNull(primary_tags.team)`.
  All five fields are needed because fixed-value rules don't reach RUM.
- Synthetic: set `primary_tags.team`, `app`, `stage` and `dt.security_context`
  on the monitor.

## What lands where

| Configuration | Telemetry | Smartscape nodes |
| :- | :- | :- |
| Namespace label | Spans, logs, service/process/K8s metrics | Namespace, deployment, pod, container, process |
| Workload label | Same | Deployment, pod, container, process (not namespace) |
| Custom fixed values | Above plus cloud metrics and logs | K8s nodes, `HOST`, `DISK`, `PROCESS`, `NETWORK_INTERFACE`, AWS nodes |
| Host/Process on EC2 | Spans, logs, service/process metrics | `HOST`, `DISK`, `PROCESS`, `NETWORK_INTERFACE` |
| AWS tag + OpenPipeline | Cloud metrics, Lambda and RDS cloud logs | `AWS_EC2_INSTANCE`, `AWS_LAMBDA_FUNCTION`, `AWS_RDS_DB_INSTANCE`, `AWS_ECS_CLUSTER`, `AWS_ECS_SERVICE`, `AWS_ECS_TASK` |
| `DT_TAGS` on Lambda | Spans, metrics, OneAgent logs | none (function node via AWS tag row) |
| Fargate conditional rules | Spans, service/process metrics | `PROCESS`, `CONTAINER` |
| RUM processor | User events, sessions | `FRONTEND` |
| Synthetic | Monitor events, Synthetic metrics | Monitor node |

`SERVICE` nodes get nothing; build the team segment with the service-ID
variable pattern in [segments.md](segments.md#team-segment-from-primary-tags).

## Checks

```dql
fetch spans
| filter k8s.namespace.name == "astroshop"
| filter primary_tags.app == "astroshop"
| fields k8s.workload.name, primary_tags.team, primary_tags.app, primary_tags.stage
| limit 20
```

```dql
timeseries cpu = avg(cloud.aws.ec2.CPUUtilization.By.InstanceId),
  filter: primary_tags.app == "astroshop",
  by: { primary_tags.team }
```

```dql
fetch spans
| filter matchesValue(aws.ecs.cluster, "*:cluster/astroshop")
| filter primary_tags.app == "astroshop"
| fields aws.ecs.container.name, primary_tags.team, primary_tags.stage, dt.security_context
| limit 20
```
