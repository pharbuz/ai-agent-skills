# Snapshot maintenance and provenance

The lookup is offline and requires Python 3.8 or later. Run these commands from the skill directory.

```bash
python3 scripts/lookup_api.py groups
python3 scripts/lookup_api.py search PATCH collectors
python3 scripts/lookup_api.py endpoint POST /v1/apply --section request --resolve 1
python3 scripts/lookup_api.py --contract gitbook schema model.ConfigurationVersions
python3 scripts/lookup_api.py component '#/definitions/model.RolloutStatus'
```

The operation index is derived on demand. The 34 literal tags include the singular and plural agent-type and agent-version groups. The untagged system license route is searchable by its path. Find account routes with `search accounts` and project aliases with `search projects`. Upstream classifications can differ from resource names.

## Coverage recorded on 2026-12-16

| Publication | Format | Operations discovered / represented | Named schemas discovered / represented | Missing / unexpected operations | Unresolved references |
| --- | --- | ---: | ---: | ---: | ---: |
| Cloud Swagger | Swagger 2.0 | 141 / 141 | 218 / 218 | 0 / 0 | 0 |
| GitBook's 36 API child pages | OpenAPI 3.1.1 | 141 / 141 | 218 / 218 | 0 / 0 | 0 |

The publications agree on all operation keys and named schema keys. Both leave the release version blank and specify the `/v1` base. Both mark two operations deprecated. Each supplies inline parameters and responses. No separate reusable parameter, response, header, request body, or security-scheme registries are published in this snapshot. The lookup also exposes 11 overview-only entries, including ten documented legacy aliases with no separate published contracts. See [discrepancies](discrepancies.md) for path-template, serialization, authorization, error and deployment caveats.

## Sources and attribution

[The generated snapshot](../assets/contract.json) records the retrieval date, specification versions, operation origins, and SHA-256 digests of all 45 retrieved public inputs. The Cloud contract was discovered from the Swagger UI configuration. The GitBook contract comes from the OpenAPI snippets in the API child pages enumerated by the documentation index, including its Models page. The overview, classic and scoped key guides, REST configuration, regional guidance, and custom-resource guide supply supplementary evidence. [Swagger UI](https://app.bindplane.com/swagger/index.html) · [Swagger definition](https://app.bindplane.com/swagger/doc.json) · [Documentation index](https://docs.bindplane.com/llms.txt) · [API overview](https://docs.bindplane.com/cli-and-api/api.md) · [Models](https://docs.bindplane.com/cli-and-api/api/models.md)

The snapshot is a factual projection of the two contracts. It retains structural keywords, field names, functional labels, reference relationships, defaults, and vendor extensions. The projection omits upstream prose descriptions, example annotations, and external documentation objects. Use the returned sources or a matching local archive for these annotations, including behavioral constraints expressed only in prose. The projection is intended for lookup. Use a matching original document with tools that expect a native Swagger or OpenAPI description.

Bindplane owns its source documentation and trademarks. The Cloud definition has no license declaration. Redistribution permission for the original publications was not established. The repository's MIT license covers the original skill material. Bindplane's terms apply to its materials. Keep full archives outside the repository. [Bindplane terms](https://bindplane.com/legal/terms-of-service) · [Repository license](../../../LICENSE)

## Refresh and verify

```bash
python3 -B scripts/update_references.py --archive /path/outside/repo/bindplane-upstream
python3 -B scripts/update_references.py --write --from-directory /path/outside/repo/bindplane-upstream --retrieved-on YYYY-MM-DD
python3 -B scripts/update_references.py --from-directory /path/outside/repo/bindplane-upstream
python3 -B scripts/validate_skill.py --upstream-dir /path/outside/repo/bindplane-upstream
```

The first command reports changes and saves the fetched inputs. It exits with status 1 when the snapshot differs. Review operation and model changes, deprecations, changed source checksums, and any differences between the two inventories. Replay the reviewed inputs with their UTC retrieval date to replace the snapshot atomically. The refresher fails before replacing the snapshot if retrieval, parsing, duplicate checking or local reference validation fails. It edits only the generated asset. Review [usage](usage.md), [discrepancies](discrepancies.md), and [evaluation expectations](../tests/README.md) whenever their sources or covered behavior change.

The validator requires `jsonschema`, Bash and cURL for example fixtures. Install the Python dependency in a temporary environment. With the optional archive, it independently reconstructs inventories from the original documents, verifies source checksums, and compares operation and schema structures against the projection. It also checks lookup outputs, local links, and examples using a loopback mock or in-process fixtures. The official skill-creator validator provides an additional YAML frontmatter check. The model-based suite uses Codex and is separate from the offline checks.

Retrieve an original operation with annotations from a matching source archive while keeping lookup offline.

```bash
python3 scripts/lookup_api.py --contract gitbook endpoint GET /v1/collectors \
  --section request --upstream-dir /path/outside/repo/bindplane-upstream
```
