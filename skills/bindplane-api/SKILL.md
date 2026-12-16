---
name: bindplane-api
description: Build and troubleshoot integrations with the Bindplane REST API. Use for exact Bindplane routes, API keys and project scope, parameters, payloads, response schemas, collectors, resources, rollouts, or API automation.
---

# Bindplane REST API

Use the offline lookup from this skill directory. It indexes the published API contracts without loading the complete reference into context.

```bash
python3 scripts/lookup_api.py search collectors
python3 scripts/lookup_api.py endpoint GET '/v1/collectors'
python3 scripts/lookup_api.py endpoint PATCH '/v1/collectors/{id}/labels' --section request
python3 scripts/lookup_api.py schema model.AgentsResponse --resolve 1
python3 scripts/lookup_api.py --contract gitbook endpoint GET '/v1/collectors'
```

- Find the exact method and templated path. Search by resource, tag, method, or operation ID when one exists. Use `groups`, `endpoints`, `schemas`, and `--help` for broader discovery.
- Read the operation and only the schemas needed for the task. Use `--section request` or `--section responses` to narrow the output. `--resolve N` fetches referenced nodes up to N edges without expanding recursive schemas inline.
- The default comes from the live Cloud Swagger UI's Swagger 2.0 definition. The separate GitBook OpenAPI 3.1.1 view has the same route inventory and different schema/media-type details. Match the user's deployment and release before choosing between them. The formats are specification versions. The documented API base path is `/v1`.
- Check the returned source links for upstream behavior, examples, and constraints expressed in prose. Treat absent operation metadata as undocumented. Trust the lookup's exact parameter names, required flags, content types, and response definitions only within the selected contract. Leave deployment gates, authorization, retries, or idempotency unspecified when the sources leave them unspecified.
- Use `https://app.bindplane.com` for Cloud or the user's configured self-hosted origin. Send `X-Bindplane-Api-Key`. A scoped `bps_` key also requires `X-Bindplane-Account-ID` with the project ID on every request. Load credentials from explicitly provided configuration or the environment. Keep them out of source, logs, and output. Check documented scope, role and license gates before assuming an operation is available.
- Validate outbound parameters and payloads against the selected contract and mock responses locally. Use exact path casing and encode path parameters as segments. Check query serialization, status codes, and media types operation by operation. For mutation, establish the target project and authorization before execution. Use fixtures to verify contracts.
- If a path is listed only in the overview or a spec contradicts itself, surface that evidence. Never infer a payload, alias, or endpoint from a nearby name.

Read [usage and workflow examples](references/usage.md) for auth, filtering, changes, rollouts, and troubleshooting. Read [source discrepancies](references/discrepancies.md) for legacy aliases and known gaps. Read [maintenance and provenance](references/maintenance.md) to refresh or validate the snapshot.
