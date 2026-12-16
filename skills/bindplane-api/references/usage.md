# Bindplane REST API workflows

Use these workflows with the exact operation and schema from the lookup tool. The examples below are independently constructed, with placeholder identifiers and data.

## Connect and authenticate

- Use `https://app.bindplane.com` for Bindplane Cloud or the deployment's configured origin for self-hosted. Send `X-Bindplane-Api-Key`. Classic API keys are documented for self-hosted Enterprise and all Cloud plans. A classic key inherits the creating user's role and acts in the project where it was created. [API keys (classic)](https://docs.bindplane.com/cli-and-api/api-keys)
- Regional Cloud organizations can use separate origins. Use the organization's configured host and confirm that it matches the documented region before sending credentials. [Cloud regions](https://docs.bindplane.com/production-checklist/bindplane-cloud/regions.md)
- For any scoped key (`bps_`), also send the project ID as `X-Bindplane-Account-ID`, including for organization-scoped keys. The project must be covered by the key's scope. Organization-level permissions require an organization-scoped key. Project creation specifically requires `WriteOrganizations`. [Scoped API key permissions](https://docs.bindplane.com/cli-and-api/scoped-api-keys#permissions)
- The permission table names `ReadAgents` and `WriteAgents` for collectors, `ReadConfigurations` and `WriteConfigurations` for configurations, `ReadResources` and `WriteResources` for resources, and `ReadRollouts` and `WriteRollouts` for rollouts. Verify all permissions required by multi-resource operations. [Scoped API key permissions](https://docs.bindplane.com/cli-and-api/scoped-api-keys#permissions)
- Check whether the documented operation accepts API keys before implementing it. The scoped-key guide identifies UI-only actions that require a logged-in user, including project deletion, organization creation and deletion, SSO configuration, secret-key creation and deletion, and collector-version synchronization. The same guide currently says the grantable write permissions for collector types, collector versions, offline collector versions, and secrets unlock no API-key actions. Apply this guidance even when an operation appears in Swagger. [REST configuration](https://docs.bindplane.com/cli-and-api/configuration#using-your-api-key-with-the-rest-api) · [Scoped API key permissions](https://docs.bindplane.com/cli-and-api/scoped-api-keys#permissions)
- Read credentials from user-provided configuration or a secret store. Keep credential headers, collector configurations, audit records, and installation commands out of logs unless deliberately redacted. Keep TLS verification enabled and verify the target origin before attaching a key.

## Collectors

`GET /v1/collectors` returns `model.AgentsResponse` with an `agents` array. Its optional query parameters are strings. `query` supports documented examples such as `name:collector-1`, `selector` such as `configuration=my-config`, and `sort` uses a leading `-` for descending order. `offset` and `limit` are the documented pagination inputs. The contract does not specify their defaults, page caps, supported sort field names, or a cursor, total, or next-page field in the response. Configuration listing has its own parameters, including `configurationType`, and returns `model.ConfigurationsResponse`. Check each listing before implementing paging. [Collectors](https://docs.bindplane.com/cli-and-api/api/collectors) · [Configurations](https://docs.bindplane.com/cli-and-api/api/configurations)

For a scoped key, list collectors with a selector and a page size. Set the origin and inject the key and project ID through the environment.

```bash
curl --silent --show-error --fail-with-body --get \
  --header @- \
  --data-urlencode 'selector=configuration=my-config' \
  --data-urlencode 'limit=20' \
  "${BINDPLANE_BASE_URL:?Set the Bindplane origin}/v1/collectors" <<EOF_HEADERS
X-Bindplane-Api-Key: ${BINDPLANE_API_KEY:?Set the API key}
X-Bindplane-Account-ID: ${BINDPLANE_PROJECT_ID:?Set the project ID}
EOF_HEADERS
```

- Retrieve a collector by ID with `GET /v1/collectors/{id}` (`model.AgentResponse`). Its current and assigned configuration state appears in `agent.configurationStatus` (`model.ConfigurationVersions`). Retrieve the collector's configuration with `GET /v1/collectors/{id}/configuration` (`model.ConfigurationResponse` with `configuration` and `raw` fields). Encode the ID as one path segment.
- Read labels with `GET /v1/collectors/{id}/labels`. Send a JSON `model.AgentLabelsPayload` to `PATCH /v1/collectors/{id}/labels`. Add the string query value `overwrite=true` when replacing existing names. An empty value deletes the label. Bulk `PATCH /v1/collectors/labels` uses `model.BulkAgentLabelsPayload` with distinct selection fields and returns `model.BulkAgentLabelsResponse`, which can report per-ID failures.
- Discover versions with `GET /v1/agent-versions` or `GET /v1/agent-versions/detailed`. Send `model.PostAgentVersionRequest` with a `version` to `POST /v1/collectors/{id}/version`, or `model.PatchAgentVersionsRequest` with `ids` and `version` to `PATCH /v1/collectors/version`. The single-collector operation documents `409` when upgrades are unsupported. Both return `204` on success. Read `model.Agent` upgrade fields to track progress and verify what was installed. [Collectors](https://docs.bindplane.com/cli-and-api/api/collectors) · [Agent versions](https://docs.bindplane.com/cli-and-api/api/agent-versions)

Example label patch request body and example `200` response, each using its own schema. The representative response assumes the collector has only this label.

```json
{"labels":{"env":"qa"}}
```

```json
{"labels":{"env":"qa"}}
```

## Configurations and components

1. Read the current resource before updating it. Use `GET /v1/configurations/{name}` and inspect `model.Configuration`, `model.ConfigurationSpec`, and its nested `model.ResourceConfiguration` definitions. For resource history, use `GET /v1/{kind}/{name}/history` (`model.HistoryResponse`).
2. For sources, processors, destinations, and extensions, consult the instance groups (`/v1/sources`, `/v1/processors`, `/v1/destinations`, `/v1/extensions`) and their corresponding `-types` groups. Retrieve the applicable type by name and use its parameter definitions and component documentation to build the resource. Component parameters depend on the type and deployment.
3. Create or update resources with `POST /v1/apply`. Send JSON `model.ApplyPayload` with a `resources` array and check `model.ApplyResponse.updates` for item-level outcomes. Each array item is `model.AnyResource`, which specifies an object without detailed properties. Validate each item against its documented resource model, type definition, and deployment requirements separately. `acceptInvalid` permits saving incomplete or invalid parameters. The API documents that affected configurations must be completed before rollout. [Custom resource request](https://docs.bindplane.com/how-to-guides/infrastructure-and-operations/create-configurations-with-custom-resources-via-the-api.md)
4. Configuration copy and revert are separate side effects. `POST /v1/configurations/{name}/copy` takes `model.PostCopyConfigRequest`. `PUT /v1/configurations/{name}/revert` reverts to the current stable version. Scope deletes explicitly. The generic `POST /v1/delete` takes an array of `model.DeletePayload` objects and reports outcomes in `model.DeleteResponse`. The item schema leaves the object properties unspecified.

[Resources](https://docs.bindplane.com/cli-and-api/api/resources) · [Configurations](https://docs.bindplane.com/cli-and-api/api/configurations) · [Configuration types](https://docs.bindplane.com/cli-and-api/api/configuration-types) · [GitOps](https://docs.bindplane.com/how-to-guides/infrastructure-and-operations/gitops)

## Fleet, gateway, and offline upgrades

- `POST /v1/fleets/{name}/upgrade` and `POST /v1/gateways/{name}/upgrade` require `model.StartUpgradeRunPayload`. They return `201` with `model.UpgradeRunResponse` after creating the run. Collector upgrades proceed in the background. Each fleet or gateway can have one upgrade in progress. Read the corresponding `GET` route for the current or most recent run. A resource with no previous run returns a null upgrade.
- The corresponding `GET /v1/fleets/{name}/upgrade/agents` and `GET /v1/gateways/{name}/upgrade/agents` routes return `model.UpgradeRunAgentsResponse`. Pass the previous page's `nextCursor` as `cursor`. Optional filters are `stage` and `outcome`. The prose documents a default `limit` of 50 and a maximum of 500, with results ordered by agent ID. The lookup also exposes the `PUT` pause, resume, and cancel operations. Pausing or canceling leaves already dispatched updates running. [Upgrades](https://docs.bindplane.com/cli-and-api/api/upgrades.md)
- The streaming offline upload uses `POST /v1/offline-agent-version/{version}/stream` with raw gzip bytes as `application/octet-stream` and returns `204`. The optional `type` query parameter defaults to `observiq-otel-collector` per the operation documentation. Uploads replace artifacts for matching platforms and keep other platforms. Check authentication and deployment eligibility before implementation. [Offline Agent Version](https://docs.bindplane.com/cli-and-api/api/offline-agent-version.md)

## Rollouts

- To start one rollout, use `POST /v1/rollouts/{name}/start` with optional `model.RolloutOptions`. `POST /v1/rollouts/start` takes `model.StartRolloutsPayload` and reports each result in `model.StartRolloutsResponse`. The named start is a no-op for a started or stable rollout and resumes a paused rollout. Confirm the configuration and intended scope before a production rollout.
- Read `GET /v1/rollouts/{name}` or poll `GET /v1/rollouts/{name}/status`. Both return `model.ConfigurationResponse`. Inspect `configuration.status.rollout` and use the `model.RolloutStatus` enum. The status route documents `202` for the read. The `202` status alone gives no terminal outcome. Set a polling deadline and interval in the client. The documentation gives no polling interval.
- Pause or resume with `PUT /v1/rollouts/{name}/pause` or `PUT /v1/rollouts/{name}/resume`. Verify returned state because accepted operations can be no-ops. Resuming an errored rollout increases its error budget. `POST /v1/rollouts/{name}/update` can advance that rollout. `POST /v1/rollouts` evaluates all active rollouts. Both are writes.
- Progressive Rollouts require Enterprise. The Rollouts guide describes product RBAC, including the Admin role for starting rollouts. Check scoped-key permissions separately. [Rollout operations](https://docs.bindplane.com/cli-and-api/api/rollouts) · [Rollout behavior and RBAC](https://docs.bindplane.com/core-concepts/rollouts)

A read-only status check using Python and Requests. Use a configured origin such as `https://app.bindplane.com` and supply the configuration name in `BINDPLANE_CONFIGURATION_NAME`.

```python
import os
from urllib.parse import quote

import requests

base_url = os.environ["BINDPLANE_BASE_URL"].rstrip("/")
key = os.environ["BINDPLANE_API_KEY"]
headers = {"X-Bindplane-Api-Key": key}
if key.startswith("bps_"):
    headers["X-Bindplane-Account-ID"] = os.environ["BINDPLANE_PROJECT_ID"]

name = quote(os.environ["BINDPLANE_CONFIGURATION_NAME"], safe="")
response = requests.get(
    f"{base_url}/v1/rollouts/{name}/status",
    headers=headers,
    timeout=15,
    allow_redirects=False,
)
response.raise_for_status()
if response.status_code != 202:
    raise RuntimeError(f"Unexpected rollout status response: {response.status_code}")
rollout = response.json().get("configuration", {}).get("status", {}).get("rollout")
```

## Audit and troubleshooting

- `GET /v1/audit-events` returns a JSON array of `model.AuditEvent`. `GET /v1/audit-events/download` returns CSV as `application/octet-stream` on success. Both document `configuration-name`, `user`, `min-date`, and `max-date`. The date pattern is `YYYYMMDDHHMMSS`. Time zone and boundary inclusivity are undocumented in those operation contracts. [Audit events](https://docs.bindplane.com/cli-and-api/api/audit-events)
- On `401`, verify the origin, key status, authentication header, and scoped project header and membership. On `403`, examine the documented permissions and any permission named in the error. API-key usability and edition restrictions can vary by operation. [REST configuration](https://docs.bindplane.com/cli-and-api/configuration) · [Scoped API keys](https://docs.bindplane.com/cli-and-api/scoped-api-keys)
- For validation or conflict errors, compare the wire request with the operation's parameter and body schema. Use the specific response contract. Common error schemas `model.ErrorResponse` and `rest.ErrorResponse` describe an `errors` array of strings. Check batch results for item-level errors even after an HTTP success. Treat `204` as bodyless when the contract says so.
- The overview documents `429` and recommends exponential backoff. Quotas, a universal `Retry-After` policy, and a standard idempotency key are undocumented. Honor a supplied `Retry-After` header and bound automated retries for safe reads. After a mutation times out, inspect resource state before retrying. [API overview](https://docs.bindplane.com/cli-and-api/api.md)
- A `453` response can identify unaccepted policies and the acceptance route. Inspect `GET /v1/unaccepted-policies`. `PUT /v1/accept-policies` records legal acceptance for the caller and requires explicit user authorization. [Policies](https://docs.bindplane.com/cli-and-api/api/policies.md)
