# Security event query patterns

Use this file when you query `security.events`: vulnerability snapshots (latest state per vulnerability/entity), ingested third-party vulnerability findings, container-image scans, and compliance (security posture) results.

**Environment-dependent:** bucket names (`default_securityevents_builtin`, `default_securityevents`), `event.provider`, `event.type`, `event.level` values, and all `vulnerability.*`, `affected_entity.*`, `object.*`, `component.*`, `compliance.*` fields follow the security events data model and the products you have enabled; verify them with `fetch security.events | limit 10` before relying on them. Names, IDs, and standards below (`log4j`, `HOST-<id>`, `SOFTWARE_COMPONENT-<id>`, `DORA`, `CIS`, cluster/object names) are placeholders.

## Contents

- [Base pattern: latest vulnerability state](#base-pattern-latest-vulnerability-state)
- [Vulnerability KPIs](#vulnerability-kpis)
- [Vulnerabilities over time](#vulnerabilities-over-time)
- [Breakdowns and top-N](#breakdowns-and-top-n)
- [Vulnerable functions of a component](#vulnerable-functions-of-a-component)
- [Ingested vulnerability findings](#ingested-vulnerability-findings)
- [Container image scans](#container-image-scans)
- [Compliance results](#compliance-results)
- [Common mistakes](#common-mistakes)

## Base pattern: latest vulnerability state

Goal: open, non-muted vulnerabilities, using only the most recent snapshot of each vulnerability/entity pair.

```dql
fetch security.events, bucket:{"default_securityevents_builtin"}
| filter event.provider == "Dynatrace"
    and event.type == "VULNERABILITY_STATE_REPORT_EVENT"
    and event.level == "ENTITY"
| dedup {vulnerability.display_id, affected_entity.id}, sort:{timestamp desc}
| filter vulnerability.resolution.status == "OPEN"
    and vulnerability.mute.status != "MUTED"
| summarize {`Open vulnerabilities` = countDistinctExact(vulnerability.display_id)}
```

- Vulnerability state is stored as repeated snapshots. `dedup ..., sort:{timestamp desc}` keeps the newest record per key; without it you count historical states.
- Apply the status filters **after** `dedup`; filtering first would resurrect an older "OPEN" snapshot of something that is now resolved.
- `event.level == "ENTITY"` gives one record per vulnerability and affected entity; for one record per vulnerability, filter `event.level == "VULNERABILITY"` and dedup on `vulnerability.display_id` only.

## Vulnerability KPIs

Goal: variations of the base pattern; replace the last `filter`/`summarize` lines.

```dql
...
// critical only
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
    and vulnerability.risk.level == "CRITICAL"
| summarize {`Critical open vulnerabilities` = countDistinctExact(vulnerability.display_id)}
```

```dql
...
// with public internet exposure
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
    and vulnerability.davis_assessment.exposure_status == "PUBLIC_NETWORK"
| summarize {`With internet exposure` = countDistinctExact(vulnerability.display_id)}
```

```dql
...
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
| summarize {`Affected entities` = countDistinctExact(affected_entity.id),
    `Related hosts` = arraySize(collectDistinct(related_entities.hosts.ids, expand: true))}
```

- `countDistinctExact` gives exact counts; `countDistinct` is an alias of the approximate `countDistinctApprox`.
- `collectDistinct(arrayField, expand: true)` flattens array values before de-duplicating, so `arraySize` counts distinct hosts, not distinct arrays.
- Restrict to one entity type with `and affected_entity.type == "PROCESS_GROUP"`; to a management zone with `and in("<zone name>", affected_entity.management_zones.names)`.

## Vulnerabilities over time

Goal: open vulnerabilities (or affected entities) per 3-hour bucket.

```dql
fetch security.events, bucket:{"default_securityevents_builtin"}
| filter event.provider == "Dynatrace"
    and event.type == "VULNERABILITY_STATE_REPORT_EVENT"
    and event.level == "ENTITY"
    and vulnerability.resolution.status == "OPEN"
    and vulnerability.mute.status != "MUTED"
| summarize {Open = countDistinctExact(vulnerability.display_id),
    entities = countDistinctExact(affected_entity.id)},
    by:{timestamp = bin(timestamp, 3h)}
```

- Here there is no `dedup`: each snapshot reports the state at its time, so bucketing by `bin(timestamp, 3h)` yields a history.

## Breakdowns and top-N

Goal: open vulnerabilities per type; top 10 affected entities.

```dql
...
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
| summarize {Vulnerabilities = countDistinctExact(vulnerability.display_id)}, by:{vulnerability.type}
| sort Vulnerabilities desc
| limit 10
```

```dql
...
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
| summarize {`Affected entity name` = takeAny(affected_entity.name),
    Type = takeAny(affected_entity.type),
    Vulnerabilities = countDistinctExact(vulnerability.display_id)},
    by:{dt.source_entity = affected_entity.id}
| sort Vulnerabilities desc
| limit 10
```

- Use `takeAny` for attributes that are constant within the group (name/type of one entity ID); swap `vulnerability.type` for `vulnerability.risk.level` to split by risk.

## Vulnerable functions of a component

Goal: which vulnerable functions of one software component are reported, and how often.

```dql
...
| filter vulnerability.resolution.status == "OPEN" and vulnerability.mute.status != "MUTED"
    and affected_entity.vulnerable_component.id == "SOFTWARE_COMPONENT-<id>"
| expand vulnerable_function = affected_entity.vulnerable_functions
| filter isNotNull(vulnerable_function)
| summarize Usages = count(), by:{vulnerable_function}
| sort Usages desc
```

- `expand alias = arrayField` emits one record per array element; empty arrays produce no records.

## Ingested vulnerability findings

Goal: critical third-party findings, distinct vulnerable images and components.

```dql
fetch security.events, bucket:{"default_securityevents"}
| filter event.type == "VULNERABILITY_FINDING" and isNotNull(component.name)
| dedup {object.id, vulnerability.id, component.name, component.version}, sort:{timestamp desc}
| summarize {critical = countIf(dt.security.risk.level == "CRITICAL"),
    vulnerabilities = countDistinctExact(vulnerability.id),
    components = countDistinctExact(component.name),
    containerImages = countDistinctExact(container_image.digest)}
```

- The dedup key defines "one finding": affected object + vulnerability + component version. Replace `summarize` with `| sort timestamp desc` to list the most recent findings.
- `critical` counts findings; for distinct critical vulnerabilities filter `dt.security.risk.level == "CRITICAL"` first and use `countDistinctExact(vulnerability.id)`.

## Container image scans

Goal: number of scanned images and of scan events.

```dql
fetch security.events, bucket:{"default_securityevents"}
| filter object.type == "CONTAINER_IMAGE"
| dedup {container_image.digest}, sort:{timestamp desc}
| summarize {containerImages = count()}
```

```dql
fetch security.events, bucket:{"default_securityevents"}
| filter event.type == "VULNERABILITY_SCAN" and object.type == "CONTAINER_IMAGE"
| summarize {scanEvents = count()}
```

## Compliance results

Goal: latest compliance percentage per standard and system, parsed from a JSON summary.

```dql
fetch security.events, bucket:{"default_securityevents_builtin"}
| filter event.type == "COMPLIANCE_SCAN_COMPLETED"
| dedup {object.name}, sort:{timestamp desc}
| parse `scan.result.summary_json`, """JSON{JSON_ARRAY{JSON{ STRING:standardCode, INT:compliancePercentage }}:standardResultSummaries}(flat=true)"""
| expand standardResultSummaries
| fieldsFlatten standardResultSummaries
| fields timestamp, object.name,
    standard = standardResultSummaries.standardCode,
    compliance = standardResultSummaries.compliancePercentage
```

- Triple-quoted strings avoid escaping quotes inside DPL patterns. After `expand`, each element is a record; `fieldsFlatten` exposes its keys with the default prefix `standardResultSummaries.`.
- For history of one standard, drop the `dedup` and add `| filter standardResultSummaries.standardCode == "DORA"`.

Goal: pass/fail trend of one rule on one cluster, one data point per scan.

```dql
fetch security.events, bucket:{"default_securityevents_builtin"}
| filter event.type == "COMPLIANCE_FINDING"
    and k8s.cluster.name == "<cluster>"
    and compliance.rule.id == "<rule-id>"
| summarize {timestamp = takeFirst(timestamp),
    Passed = countIf(compliance.result.status.level == "PASSED"),
    Failed = countIf(compliance.result.status.level == "FAILED"),
    Manual = countIf(compliance.result.status.level == "MANUAL")}, by:{scan.id}
| makeTimeseries avg(Passed), avg(Failed), avg(Manual)
```

Goal: failed findings of the latest scan of a system for one standard.

```dql
fetch security.events, bucket:{"default_securityevents_builtin"}
| filter event.type == "COMPLIANCE_FINDING"
    and object.name == "<object>"
    and compliance.result.status.level == "FAILED"
    and compliance.standard.short_name == "CIS"
| join [
    fetch security.events, bucket:{"default_securityevents_builtin"}
    | filter event.type == "COMPLIANCE_SCAN_COMPLETED" and object.name == "<system>"
    | dedup object.name, sort:{timestamp desc}
    | fields scan.id
  ], on:{scan.id}
```

- The subquery yields the latest `scan.id`; the inner `join` keeps only findings from that scan.

## Common mistakes

- Filtering `OPEN` before `dedup` -> dedup to the latest snapshot first, then filter on status.
- Counting with `count()` on snapshot data -> `countDistinctExact(vulnerability.display_id)` (or the relevant ID).
- `sort x, direction:"descending"` / `sort {x, direction:"descending"}` -> `sort x desc`.
- Scanning all buckets -> pass `bucket:` to `fetch` (or filter on `dt.system.bucket`) to limit scanned data.
- `countDistinct` when an exact number is required -> `countDistinctExact`.
