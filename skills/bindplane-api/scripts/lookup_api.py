#!/usr/bin/env python3
"""Read Bindplane's documented API contracts without network access."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "assets" / "contract.json"
METHODS = frozenset({"get", "put", "post", "delete", "patch", "head", "options", "trace"})
FENCED_JSON = re.compile(r"^\x60{3}json[ \t]*\r?\n(.*?)^\x60{3}[ \t]*\r?$", re.MULTILINE | re.DOTALL)


def load_snapshot():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def archive_path(directory, url):
    parts = urlsplit(url)
    return directory / parts.netloc / parts.path.lstrip("/")


def original_documents(directory, url, snapshot, edition):
    data = archive_path(directory, url).read_bytes()
    if hashlib.sha256(data).hexdigest() != snapshot["sources"][url]:
        raise ValueError(f"Archived source does not match the snapshot checksum: {url}")
    if edition == "cloud":
        yield json.loads(data)
    else:
        for match in FENCED_JSON.finditer(data.decode("utf-8")):
            snippet = json.loads(match[1])
            if "openapi" in snippet:
                yield snippet


def schema_map(document):
    if "swagger" in document:
        return document.get("definitions", {})
    return document.get("components", {}).get("schemas", {})


def api_prefix(document):
    if "swagger" in document:
        return document.get("basePath", "").rstrip("/")
    servers = document.get("servers", [])
    if len(servers) != 1 or not re.fullmatch(r"/[\w/.-]*", servers[0]["url"]):
        raise ValueError("Expected one documented relative GitBook server URL")
    return servers[0]["url"].rstrip("/")


def operations(document):
    prefix = api_prefix(document)
    return {
        (method.upper(), prefix + path): (path, operation)
        for path, path_item in document["paths"].items()
        for method, operation in path_item.items()
        if method in METHODS
    }


def pointer(document, ref):
    if not ref.startswith("#/"):
        raise ValueError(f"Unresolved external reference {ref}")
    value = document
    for part in unquote(ref[2:]).split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def references(value):
    if isinstance(value, dict):
        if isinstance(value.get("$ref"), str):
            yield value["$ref"]
        for item in value.values():
            yield from references(item)
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


def reachable(document, node, depth):
    found = {}
    unresolved = set()
    pending = set(references(node))
    for _ in range(depth):
        following = set()
        for ref in sorted(pending - found.keys() - unresolved):
            try:
                target = pointer(document, ref)
            except (KeyError, ValueError, IndexError, TypeError):
                unresolved.add(ref)
                continue
            found[ref] = target
            following.update(references(target))
        pending = following
        if not pending:
            break
    return {"references": found, "unresolved": sorted(unresolved)}


def operation_rows(snapshot, edition, document):
    source = snapshot["contracts"][edition]
    pages = snapshot["contracts"]["gitbook"].get("operations", {})
    for (method, path), (_, operation) in sorted(operations(document).items()):
        identity = f"{method} {path}"
        entry = {
            "method": method,
            "path": path,
            "tags": operation.get("tags", []),
            "summary": operation.get("summary"),
            "operationId": operation.get("operationId"),
            "deprecated": operation.get("deprecated"),
            "source": source.get("operations", {}).get(identity, source["source"]),
        }
        if identity in pages:
            entry["documentationSource"] = pages[identity]
        yield entry
    yield from snapshot["overviewOnly"]


def print_rows(rows, as_json):
    if as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return
    for row in rows:
        tags = ", ".join(row["tags"]) or "(untagged)"
        note = " [overview only]" if row.get("overviewOnly") else ""
        name = f" ({row['operationId']})" if row.get("operationId") else ""
        summary = f" | {row['summary']}" if row.get("summary") else ""
        print(f"{row['method']:6} {row['path']} | {tags}{summary}{name}{note}")


def select_operation(document, raw_path, operation, section):
    path_item = document["paths"][raw_path]
    defaults = {
        key: document[key]
        for key in ("consumes", "produces", "security", "schemes", "servers")
        if key in document
    }
    inherited = dict(path_item)
    for verb in METHODS:
        inherited.pop(verb, None)
    if section == "request":
        selected = {
            key: operation[key]
            for key in ("parameters", "requestBody", "consumes", "security", "schemes", "servers")
            if key in operation
        }
        inherited.pop("summary", None)
        inherited.pop("description", None)
        defaults.pop("produces", None)
    elif section == "responses":
        selected = {key: operation[key] for key in ("responses", "produces") if key in operation}
        inherited = {}
        defaults = {key: val for key, val in defaults.items() if key == "produces"}
    else:
        selected = operation
    return {"defaults": defaults, "pathItem": inherited, "operation": selected}


def nonnegative(value):
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("resolution depth must be nonnegative")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", choices=("cloud", "gitbook"), default="cloud",
                        help="specification to query (default: cloud)")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("endpoints", "search", "groups"):
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true", help="emit structured JSON")
    commands.choices["search"].add_argument("terms", nargs="+", help="all terms must match")
    schemas = commands.add_parser("schemas")
    schemas.add_argument("filter", nargs="?", default="")
    endpoint = commands.add_parser("endpoint")
    endpoint.add_argument("method")
    endpoint.add_argument("path", help="exact path template, including /v1")
    endpoint.add_argument("--section", choices=("operation", "request", "responses"), default="operation")
    commands.add_parser("schema").add_argument("name")
    commands.add_parser("component").add_argument("pointer", help="local JSON Pointer such as #/definitions")
    for name in ("endpoint", "schema", "component"):
        commands.choices[name].add_argument("--resolve", type=nonnegative, nargs="?", const=1, default=0,
                                             metavar="DEPTH", help="include referenced nodes without inlining")
    for name in ("endpoint", "schema"):
        commands.choices[name].add_argument("--upstream-dir", type=Path,
                                             help="read original annotations from a matching local archive")
    args = parser.parse_args()
    try:
        snapshot = load_snapshot()
        contract = snapshot["contracts"][args.contract]
        document = contract["document"]
        rows = list(operation_rows(snapshot, args.contract, document))
        if args.command in {"endpoints", "search"}:
            if args.command == "search":
                rows = [
                    row for row in rows if all(
                        term.casefold() in " ".join(
                            [row["method"], row["path"], row.get("operationId") or "",
                             row.get("summary") or "", *row["tags"]]
                        ).casefold()
                        for term in args.terms
                    )
                ]
                if not rows:
                    parser.exit(1, "No documented operations match the search.\n")
            print_rows(rows, args.json)
            return
        if args.command == "groups":
            groups = Counter(tag for row in rows if not row.get("overviewOnly")
                             for tag in (row["tags"] or ["(untagged)"]))
            if args.json:
                print(json.dumps(dict(sorted(groups.items())), indent=2))
            else:
                print("\n".join(f"{tag}: {count}" for tag, count in sorted(groups.items())))
            return
        if args.command == "schemas":
            print("\n".join(name for name in sorted(schema_map(document)) if args.filter.casefold() in name.casefold()))
            return
        if args.command == "endpoint":
            key = args.method.upper(), args.path
            row = next((row for row in rows if (row["method"], row["path"]) == key), None)
            if row is None:
                parser.exit(1, f"No documented operation matches {key[0]} {key[1]}. Use search or endpoints.\n")
            if row.get("overviewOnly"):
                print(json.dumps(row, indent=2, ensure_ascii=False))
                return
            raw_path, operation = operations(document)[key]
            if args.upstream_dir:
                document = next(doc for doc in original_documents(
                    args.upstream_dir, row["source"], snapshot, args.contract
                ) if key in operations(doc))
                raw_path, operation = operations(document)[key]
            result = select_operation(document, raw_path, operation, args.section)
            output = {**row, "specification": contract["specification"], **result}
        elif args.command == "schema":
            if args.upstream_dir:
                document = next(doc for doc in original_documents(
                    args.upstream_dir, contract["schemaSource"], snapshot, args.contract
                ) if args.name in schema_map(doc))
            result = schema_map(document)[args.name]
            output = {"name": args.name, "source": contract["schemaSource"], "schema": result,
                      "specification": contract["specification"]}
        else:
            result = pointer(document, args.pointer)
            output = {"pointer": args.pointer, "source": contract["source"], "value": result}
        if args.resolve:
            output.update(reachable(document, result, args.resolve))
        print(json.dumps(output, indent=2, ensure_ascii=False))
    except StopIteration:
        parser.exit(1, "The requested entry was not found in the matching upstream document.\n")
    except (OSError, KeyError, ValueError, IndexError, TypeError) as error:
        parser.exit(1, f"Bindplane lookup failed: {error}\n")


if __name__ == "__main__":
    main()
