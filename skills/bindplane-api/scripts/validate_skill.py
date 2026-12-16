#!/usr/bin/env python3
"""Verify offline coverage and run the usage examples against local fixtures."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from lookup_api import ROOT, SNAPSHOT, archive_path, pointer, references


METHODS = {"GET", "PUT", "POST", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE"}
SCRIPT = ROOT / "scripts" / "lookup_api.py"


def lookup(*args):
    return subprocess.check_output([sys.executable, str(SCRIPT), *args], text=True)


def inventory(document, prefix):
    return {
        (method.upper(), prefix + path): operation
        for path, path_item in document.get("paths", {}).items()
        for method, operation in path_item.items() if method.upper() in METHODS
    }


def models(document, edition):
    if edition == "cloud":
        return document["definitions"]
    return document.get("components", {}).get("schemas", {})


def archived_inventory(directory, snapshot, edition):
    contract = snapshot["contracts"][edition]
    if edition == "cloud":
        source = json.loads(archive_path(directory, contract["source"]).read_bytes())
        return inventory(source, source["basePath"]), source["definitions"]
    found = {}
    definitions = {}
    for url in sorted(snapshot["sources"]):
        if "/cli-and-api/api/" not in url:
            continue
        page = archive_path(directory, url).read_text(encoding="utf-8")
        for block in re.findall(r"(?ms)^\x60{3}json\n(.*?)^\x60{3}\s*$", page):
            document = json.loads(block)
            if "openapi" not in document:
                continue
            if document.get("paths"):
                pairs = inventory(document, document["servers"][0]["url"])
                assert not found.keys() & pairs.keys(), f"Duplicate routes in {url}"
                found.update(pairs)
            for name, schema in models(document, edition).items():
                assert name not in definitions or definitions[name] == schema, (url, name)
                definitions[name] = schema
    return found, definitions


def difference(upstream, actual):
    return upstream.keys() - actual.keys(), actual.keys() - upstream.keys()


def verify_structure(raw, stored, location=(), named_map=False):
    """Independently verify that every upstream structural node survives unchanged."""
    if isinstance(stored, dict):
        assert isinstance(raw, dict), location
        ignored = {"description", "example", "examples", "externalDocs"}
        map_fields = {
            "$defs", "content", "definitions", "dependentSchemas", "encoding", "headers",
            "links", "parameters", "paths", "patternProperties", "properties", "requestBodies",
            "responses", "schemas", "securitySchemes", "securityDefinitions", "callbacks",
            "webhooks", "variables",
        }
        structural_keys = set(raw) if named_map else raw.keys() - ignored
        assert set(stored) == structural_keys, (location, sorted(set(stored) ^ structural_keys))
        for key in stored:
            literal = key in {"const", "default", "enum", "required", "security", "dependentRequired"}
            if not named_map and (literal or key.startswith("x-")):
                assert raw[key] == stored[key], (*location, key)
            else:
                verify_structure(raw[key], stored[key], (*location, key), not named_map and key in map_fields)
    elif isinstance(stored, list):
        assert isinstance(raw, list) and len(stored) == len(raw), location
        for index, (original, retained) in enumerate(zip(raw, stored)):
            verify_structure(original, retained, (*location, index))
    else:
        assert type(raw) is type(stored) and raw == stored, location


def verify_contracts(snapshot, archive):
    if archive:
        for url, checksum in snapshot["sources"].items():
            data = archive_path(archive, url).read_bytes()
            assert hashlib.sha256(data).hexdigest() == checksum, url
    else:
        print("Source comparison skipped. Supply --upstream-dir to reconcile the independent upstream inventory.")

    all_overview = {(row["method"], row["path"]) for row in snapshot["overviewOnly"]}
    assert len(all_overview) == len(snapshot["overviewOnly"])
    combined = set()
    for edition, contract in snapshot["contracts"].items():
        document = contract["document"]
        prefix = document["basePath"] if edition == "cloud" else document["servers"][0]["url"]
        expected = inventory(document, prefix)
        combined.update(expected)
        cli_args = ("--contract", edition)
        listing = json.loads(lookup(*cli_args, "endpoints", "--json"))
        structured = {(row["method"], row["path"]): row for row in listing if not row.get("overviewOnly")}
        assert len(listing) == len(structured) + len(all_overview)
        assert not any(difference(expected, structured)), edition
        assert {(r["method"], r["path"]) for r in listing if r.get("overviewOnly")} == all_overview
        schemas = models(document, edition)
        assert schemas.keys() == set(lookup(*cli_args, "schemas").splitlines()), edition
        tags = {tag for operation in expected.values() for tag in operation.get("tags", [])}
        groups = json.loads(lookup(*cli_args, "groups", "--json"))
        assert tags == groups.keys() - {"(untagged)"}, edition
        unresolved = []
        for ref in set(references(document)):
            try:
                pointer(document, ref)
            except (KeyError, ValueError, IndexError, TypeError):
                unresolved.append(ref)
        assert not unresolved, (edition, unresolved)
        if archive:
            upstream_ops, upstream_schemas = archived_inventory(archive, snapshot, edition)
            missing, unexpected = difference(upstream_ops, structured)
            missing_schemas, unexpected_schemas = difference(upstream_schemas, schemas)
            print(f"{edition} {contract['specification']} | operations {len(structured)}/{len(upstream_ops)} "
                  f"(missing {len(missing)}, unexpected {len(unexpected)}) | "
                  f"schemas {len(schemas)}/{len(upstream_schemas)} "
                  f"(missing {len(missing_schemas)}, unexpected {len(unexpected_schemas)}) | "
                  f"{len(tags)} tags | unresolved refs {len(unresolved)}")
            assert not (missing or unexpected or missing_schemas or unexpected_schemas)
            for key, operation in expected.items():
                verify_structure(upstream_ops[key], operation, key)
            for name, schema in schemas.items():
                verify_structure(upstream_schemas[name], schema, (name,))
        else:
            print(f"{edition} | {len(structured)} operations | {len(schemas)} schemas | "
                  f"{len(tags)} tags | unresolved refs {len(unresolved)}")

    assert lookup("endpoint", "GET", "/v1/agents").find('"overviewOnly": true') >= 0
    assert "model.AgentsResponse" in lookup("endpoint", "GET", "/v1/collectors", "--resolve", "2")
    assert "model.Rollout" in lookup("schema", "model.Configuration", "--resolve", "4")
    missing = subprocess.run(
        [sys.executable, str(SCRIPT), "endpoint", "GET", "/v1/nonexistent"],
        text=True, capture_output=True, check=False,
    )
    assert missing.returncode == 1 and "No documented operation" in missing.stderr
    if archive:
        output = json.loads(lookup("--contract", "gitbook", "endpoint", "GET", "/v1/collectors",
                                  "--section", "request", "--upstream-dir", str(archive)))
        assert any(p.get("description") for p in output["operation"]["parameters"])
        overview = archive / "docs.bindplane.com/cli-and-api/api.md"
        markdown = overview.read_text(encoding="utf-8")
        documented = set(re.findall(r"(?m)^\* .*? - `([A-Z]+) (/v1/[^\x60]+)`", markdown))
        assert len(documented) == snapshot["overviewExplicitCount"]
        aliases = {
            (method, path.replace("/v1/collectors", "/v1/agents", 1))
            for method, path in documented if re.match(r"/v1/collectors(?:/|$)", path)
        } if "also available under `/v1/agents`" in markdown else set()
        assert all_overview == (documented | aliases) - combined
        print(f"Overview: {len(documented & combined)} structured matches, "
              f"{len(documented - combined)} explicit overview-only, "
              f"{len(aliases - combined)} published legacy aliases, "
              f"{len(combined - documented)} structured-only")
    print(f"{len(all_overview)} additional overview-only entries")


def verify_examples(snapshot):
    try:
        from jsonschema import Draft202012Validator
    except ImportError as error:
        raise RuntimeError("Example validation requires the test dependency jsonschema.") from error

    path = ROOT / "references" / "usage.md"
    text = path.read_text(encoding="utf-8")
    code = re.findall(r"(?ms)^\x60{3}(bash|json|python)\n(.*?)^\x60{3}", text)
    bash, label_request, label_response, python = [snippet for _, snippet in code]
    spec = snapshot["contracts"]["gitbook"]["document"]
    operations = inventory(spec, spec["servers"][0]["url"])
    patch_labels = operations["PATCH", "/v1/collectors/{id}/labels"]
    status = operations["GET", "/v1/rollouts/{name}/status"]
    list_collectors = operations["GET", "/v1/collectors"]
    label_body = patch_labels["requestBody"]["content"]["application/json"]["schema"]
    label_success = patch_labels["responses"]["200"]["content"]["application/json"]["schema"]
    rollout_success = status["responses"]["202"]["content"]["application/json"]["schema"]

    def validate(schema, instance):
        Draft202012Validator({**schema, "components": spec["components"]}).validate(instance)

    validate(label_body, json.loads(label_request))
    validate(label_success, json.loads(label_response))
    response_body = {"configuration": {"status": {"rollout": {"status": 4}}}}
    validate(rollout_success, response_body)

    # Serve exactly one loopback request. Keep credentials and outbound traffic simulated.
    expected_query = {"selector": ["configuration=my-config"], "limit": ["20"]}
    query_definitions = {
        parameter["name"]: parameter["schema"]
        for parameter in list_collectors["parameters"] if parameter["in"] == "query"
    }
    for key, value in expected_query.items():
        validate(query_definitions[key], value[0])
    captured = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            captured.append((self.path, self.headers["X-Bindplane-Api-Key"], self.headers["X-Bindplane-Account-ID"]))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"agents":[]}')

        def log_message(self, *_):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 6
        origin = f"http://127.0.0.1:{server.server_port}"
        environment = dict(os.environ, BINDPLANE_BASE_URL=origin, BINDPLANE_API_KEY="bps_fixture",
                           BINDPLANE_PROJECT_ID="test-project", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
        thread = threading.Thread(target=server.handle_request, daemon=True)
        thread.start()
        result = subprocess.run(["bash", "-c", bash], env=environment, timeout=6,
                                text=True, capture_output=True, check=True)
        thread.join(timeout=6)
    assert len(captured) == 1
    request, key, project_id = captured[0]
    assert urlsplit(request).path == "/v1/collectors" and (key, project_id) == ("bps_fixture", "test-project")
    assert parse_qs(urlsplit(request).query) == expected_query
    validate(list_collectors["responses"]["200"]["content"]["application/json"]["schema"], json.loads(result.stdout))

    response = Mock(status_code=202)
    response.json.return_value = response_body
    requests = SimpleNamespace(get=Mock(return_value=response))
    with patch.dict(sys.modules, {"requests": requests}), patch.dict(os.environ, {
        **environment, "BINDPLANE_CONFIGURATION_NAME": "config/test one",
    }):
        scope = {}
        exec(compile(python, str(path), "exec"), scope)
    requests.get.assert_called_once_with(
        f"{origin}/v1/rollouts/config%2Ftest%20one/status",
        headers={"X-Bindplane-Api-Key": "bps_fixture", "X-Bindplane-Account-ID": "test-project"},
        timeout=15, allow_redirects=False,
    )
    response.raise_for_status.assert_called_once()
    assert scope["rollout"] == response_body["configuration"]["status"]["rollout"]
    print("Usage examples passed: cURL collectors request, label request and response, and Python rollout status.")


def verify_links():
    for path in ROOT.rglob("*.md"):
        content = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^ )]+)\)", content):
            if target.startswith(("https://", "#")):
                continue
            local = path.parent / target.split("#", 1)[0]
            assert local.exists(), (str(path.relative_to(ROOT)), target)
    frontmatter = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    assert re.search(rf"(?m)^name: {ROOT.name}$", frontmatter)
    assert re.search(r"(?m)^description: \S", frontmatter)
    assert len((ROOT / "SKILL.md").read_text(encoding="utf-8").splitlines()) <= 150


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-dir", type=Path, help="optionally compare with the raw retrieval archive")
    args = parser.parse_args()
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    verify_contracts(snapshot, args.upstream_dir)
    verify_examples(snapshot)
    verify_links()
    print("Internal links and entrypoint checks passed.")


if __name__ == "__main__":
    main()
