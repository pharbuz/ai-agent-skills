#!/usr/bin/env python3
"""Refresh the attributed, factual projection of Bindplane's public contracts."""

import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from lookup_api import FENCED_JSON, SNAPSHOT, archive_path, operations, pointer, references, schema_map

DOCS = "https://docs.bindplane.com"
API = f"{DOCS}/cli-and-api"
UI = "https://app.bindplane.com/swagger/index.html"
INDEX = f"{DOCS}/llms.txt"
OVERVIEW = f"{API}/api.md"
AUTH = [f"{API}/{name}.md" for name in ("api-keys", "configuration", "scoped-api-keys")]
SUPPLEMENTAL = [
    f"{DOCS}/production-checklist/bindplane-cloud/regions.md",
    f"{DOCS}/how-to-guides/infrastructure-and-operations/create-configurations-with-custom-resources-via-the-api.md",
]
MODELS = f"{API}/api/models.md"
CHILD = re.compile(r"https://docs\.bindplane\.com/cli-and-api/api/[a-z0-9-]+\.md\b")
OVERVIEW_ENTRY = re.compile(r"^\* (.*?) - \x60([A-Z]+) (/v1/[^\x60]+)\x60", re.MULTILINE)
MAP_FIELDS = {
    "$defs", "components", "content", "definitions", "dependentSchemas", "encoding",
    "headers", "links", "parameters", "paths", "patternProperties", "properties",
    "requestBodies", "responses", "schemas", "securitySchemes", "securityDefinitions",
    "callbacks", "webhooks", "variables",
}
LITERAL_FIELDS = {"const", "default", "enum", "required", "security", "dependentRequired"}
ANNOTATIONS = {"description", "example", "examples", "externalDocs"}


def project(value):
    """Keep structural facts and functional labels. Preserve names in keyed maps."""
    if isinstance(value, list):
        return [project(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        if key in ANNOTATIONS:
            continue
        if key in LITERAL_FIELDS or key.startswith("x-"):
            result[key] = item
        elif key in MAP_FIELDS and isinstance(item, dict):
            if key == "components":
                result[key] = project(item)
            else:
                result[key] = {name: project(node) for name, node in item.items()}
        else:
            result[key] = project(item)
    return result


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object)


class Sources:
    def __init__(self, source_directory):
        self.source_directory = source_directory
        self.content = {}

    def read(self, url):
        if url not in self.content:
            if self.source_directory:
                data = archive_path(self.source_directory, url).read_bytes()
            else:
                request = Request(url, headers={"User-Agent": "BindplaneApiSkill/1.0"})
                with urlopen(request, timeout=30) as response:
                    redirected = urlsplit(response.geturl())
                    if redirected.scheme != "https" or redirected.netloc != urlsplit(url).netloc:
                        raise ValueError(f"Unexpected redirect from {url} to {response.geturl()}")
                    data = response.read(8_000_001)
            if not data or len(data) > 8_000_000:
                raise ValueError(f"Unexpected source size at {url}")
            self.content[url] = data
        return self.content[url].decode("utf-8")

    def archive(self, directory):
        for url, data in self.content.items():
            path = archive_path(directory, url)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


def merge_unique(target, source, label):
    for name, node in source.items():
        if name in target and target[name] != node:
            raise ValueError(f"Conflicting GitBook {label}: {name}. Preserve both before refreshing.")
        target[name] = node


def gitbook_contract(sources, children):
    document = {"paths": {}, "components": {}}
    locations = {}
    model_inventory = set()
    for url in children:
        count = 0
        for match in FENCED_JSON.finditer(sources.read(url)):
            snippet = parse_json(match.group(1))
            if "openapi" not in snippet:
                continue
            count += 1
            header = {key: value for key, value in snippet.items() if key not in {"paths", "components"}}
            merge_unique(document, header, "document field")
            if "paths" in snippet:
                for key in operations(snippet):
                    identity = " ".join(key)
                    if identity in locations:
                        raise ValueError(f"GitBook operation is published twice: {identity}")
                    locations[identity] = url
                for path, path_item in snippet["paths"].items():
                    merge_unique(document["paths"].setdefault(path, {}), path_item, f"path field at {path}")
            for group, models in snippet.get("components", {}).items():
                merge_unique(document["components"].setdefault(group, {}), models, group)
            if url == MODELS:
                model_inventory.update(schema_map(snippet))
            for ref in set(references(snippet)):
                pointer(snippet, ref)
        if not count:
            raise ValueError(f"Published API page has no OpenAPI JSON snippets: {url}")
    if not locations or not model_inventory or not model_inventory <= schema_map(document).keys():
        raise ValueError("GitBook operation or model inventory is incomplete")
    if len(operations(document)) != len(locations):
        raise ValueError("GitBook operation inventory disagrees with assembled document")
    if not document["openapi"].startswith("3.1."):
        raise ValueError("Review normalization and validation for the new OpenAPI version")
    return document, locations


def overview_entries(markdown, structured):
    section = ""
    advertised = {}
    for line in markdown.splitlines():
        if line.startswith("#### "):
            section = line[5:].strip()
        match = OVERVIEW_ENTRY.match(line)
        if match:
            title, method, path = match.groups()
            advertised[method, path] = (title, section, None)
    if not advertised:
        raise ValueError("Could not extract the API overview inventory")
    explicit = len(advertised)
    alias_claim = re.search(
        r"Every endpoint below is also available under `(?P<prefix>/v1/agents)`", markdown
    )
    if alias_claim:
        prefix = alias_claim["prefix"]
        for (method, path), (title, group, _) in list(advertised.items()):
            if group == "Collectors" and re.match(r"/v1/collectors(?:/|$)", path):
                advertised[method, prefix + path[len("/v1/collectors"):]] = (title, group, path)
    entries = []
    for key, (title, group, alias_of) in sorted(advertised.items()):
        if key in structured:
            continue
        entry = {
            "method": key[0], "path": key[1], "tags": [group], "summary": title,
            "source": OVERVIEW, "overviewOnly": True,
            "contract": "Request, response, and deployment details are undocumented in the structured contracts.",
        }
        if alias_of:
            entry["overviewAliasOf"] = alias_of
        entries.append(entry)
    return entries, explicit


def build(sources, retrieved_on):
    html = sources.read(UI)
    match = re.search(r'SwaggerUIBundle\s*\(\s*\{\s*url\s*:\s*["\']([^"\']+)["\']', html)
    if not match:
        raise ValueError("Swagger UI configuration changed; locate its documented definition before refreshing")
    swagger_url = urljoin(UI, match[1])
    if urlsplit(swagger_url).netloc != urlsplit(UI).netloc or urlsplit(swagger_url).scheme != "https":
        raise ValueError(f"Review the new Swagger specification origin: {swagger_url}")
    cloud = parse_json(sources.read(swagger_url))
    if cloud.get("swagger") != "2.0" or not operations(cloud) or not schema_map(cloud):
        raise ValueError("Expected a non-empty Swagger 2.0 contract and schema inventory")
    children = sorted(set(CHILD.findall(sources.read(INDEX))))
    if MODELS not in children:
        raise ValueError("Models page missing from the public GitBook documentation index")
    gitbook, locations = gitbook_contract(sources, children)
    cloud_keys = operations(cloud).keys()
    gitbook_keys = operations(gitbook).keys()
    extras, explicit = overview_entries(sources.read(OVERVIEW), cloud_keys | gitbook_keys)
    for url in AUTH + SUPPLEMENTAL:
        sources.read(url)
    contracts = {}
    for edition, raw, source, schema_source in (
        ("cloud", cloud, swagger_url, swagger_url),
        ("gitbook", gitbook, OVERVIEW, MODELS),
    ):
        document = project(raw)
        if operations(raw).keys() != operations(document).keys() or schema_map(raw).keys() != schema_map(document).keys():
            raise ValueError(f"Projection lost {edition} operations or models")
        if set(references(raw)) != set(references(document)):
            raise ValueError(f"Projection changed {edition} reference inventory")
        for ref in set(references(document)):
            pointer(document, ref)
        contracts[edition] = {
            "specification": raw.get("swagger") or raw["openapi"], "source": source,
            "schemaSource": schema_source, "document": document,
        }
    contracts["gitbook"]["operations"] = locations
    return {
        "format": 1, "retrievedOn": retrieved_on, "swaggerUI": UI,
        "generation": "scripts/update_references.py",
        "projection": "Structural fields and functional labels; see references/maintenance.md.",
        "sources": {url: hashlib.sha256(data).hexdigest() for url, data in sources.content.items()},
        "overviewExplicitCount": explicit, "overviewOnly": extras, "contracts": contracts,
    }


def changes(old, new):
    for edition, contract in new["contracts"].items():
        fresh = contract["document"]
        previous = old["contracts"][edition]["document"] if old else {"paths": {}, **{
            key: fresh[key] for key in ("basePath", "servers") if key in fresh
        }, "swagger" if edition == "cloud" else "openapi": contract["specification"]}
        old_ops, new_ops = operations(previous), operations(fresh)
        old_schemas, new_schemas = schema_map(previous), schema_map(fresh)
        print(f"{edition} {contract['specification']}: {len(new_ops)} operations, {len(new_schemas)} named schemas")
        for label, before, after in (("operation", old_ops, new_ops), ("schema", old_schemas, new_schemas)):
            for kind, keys in (
                ("added", after.keys() - before.keys()),
                ("removed", before.keys() - after.keys()),
                ("modified", {key for key in before.keys() & after.keys() if before[key] != after[key]}),
            ):
                if keys and old:
                    print(f"  {kind} {label}: {', '.join(' '.join(k) if isinstance(k, tuple) else k for k in sorted(keys))}")
        for key in sorted(new_ops.keys() & old_ops.keys()):
            if bool(new_ops[key][1].get("deprecated")) != bool(old_ops[key][1].get("deprecated")):
                print(f"  deprecation changed: {' '.join(key)} -> {bool(new_ops[key][1].get('deprecated'))}")
    for object_name, indexer in (("operations", operations), ("schemas", schema_map)):
        cloud, docs = (indexer(new["contracts"][edition]["document"]).keys() for edition in ("cloud", "gitbook"))
        print(f"{object_name} exclusive to Cloud/GitBook: {len(cloud - docs)}/{len(docs - cloud)}")
        for edition, keys in (("Cloud", cloud - docs), ("GitBook", docs - cloud)):
            if keys:
                print(f"  {edition}: {', '.join(' '.join(k) if isinstance(k, tuple) else k for k in sorted(keys))}")
    print(f"Overview-only entries: {len(new['overviewOnly'])}")
    if old:
        different = sorted({*old["sources"], *new["sources"]} - {
            url for url, digest in old["sources"].items() if new["sources"].get(url) == digest
        })
        for url in different:
            print(f"  upstream content changed: {url}")
        if old["overviewOnly"] != new["overviewOnly"]:
            print("  overview-only inventory changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the reviewed snapshot atomically")
    parser.add_argument("--from-directory", type=Path, help="read all upstream files from a previous archive")
    parser.add_argument("--archive", type=Path, help="save raw sources outside the skill for local inspection")
    parser.add_argument("--retrieved-on", type=date.fromisoformat, help="original UTC date for offline replay")
    args = parser.parse_args()
    temporary_path = None
    try:
        if args.retrieved_on and not args.from_directory:
            parser.error("--retrieved-on applies only to --from-directory")
        previous = parse_json(SNAPSHOT.read_bytes()) if SNAPSHOT.is_file() else None
        if args.from_directory and not args.retrieved_on and not previous:
            parser.error("--retrieved-on is required when replaying without a prior snapshot")
        retrieved_on = (args.retrieved_on.isoformat() if args.retrieved_on else
                        previous["retrievedOn"] if args.from_directory else datetime.now(timezone.utc).date().isoformat())
        sources = Sources(args.from_directory)
        updated = build(sources, retrieved_on)
        changes(previous, updated)
        if args.archive:
            sources.archive(args.archive)
        if args.write:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SNAPSHOT.parent,
                                             delete=False) as handle:
                temporary_path = Path(handle.name)
                json.dump(updated, handle, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                handle.write("\n")
            temporary_path.chmod(0o644)
            temporary_path.replace(SNAPSHOT)
        elif previous != {**updated, "retrievedOn": previous["retrievedOn"] if previous else retrieved_on}:
            sys.exit("Snapshot differs. Review the report and use --write to refresh.")
        else:
            print("Snapshot is current.")
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        sys.exit(f"Refresh failed: {error}")
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
