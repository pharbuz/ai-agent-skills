#!/usr/bin/env python3
"""Validate the structure of the skill: metadata, links, orphans, Markdown, and coverage inventory.

Usage: python3 scripts/validate_skill.py
Standard library only. Exits 1 when an error is found; warnings do not fail the run.
"""
from __future__ import annotations

import csv
import pathlib
import re
import sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
REFERENCES = SKILL / "references"
GENERATED = (REFERENCES / "strato-api", REFERENCES / "sdk-api")
STATUSES = {"full", "partial", "missing", "excluded", "unverified"}
errors: list[str] = []
warnings: list[str] = []


def relative(path: pathlib.Path) -> str:
    return str(path.relative_to(SKILL))


def is_generated(path: pathlib.Path) -> bool:
    return any(folder in path.parents for folder in GENERATED)


def without_code(text: str) -> str:
    text = re.sub(r"^( *)(`{3,}).*?^\1\2`*\s*$", "", text, flags=re.M | re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def slug(heading: str) -> str:
    heading = re.sub(r"[`*]|\[([^\]]*)\]\([^)]*\)", r"\1", heading).strip().lower()
    return re.sub(r"[^\w\- ]", "", heading).replace(" ", "-")


def anchors(path: pathlib.Path) -> set[str]:
    text = re.sub(r"^( *)(`{3,}).*?^\1\2`*\s*$", "", path.read_text(), flags=re.M | re.S)
    found: set[str] = set()
    for heading in re.findall(r"^#{1,6} (.+)$", text, flags=re.M):
        base = candidate = slug(heading)
        count = 0
        while candidate in found:
            count += 1
            candidate = f"{base}-{count}"
        found.add(candidate)
    return found


def check_frontmatter() -> None:
    text = (SKILL / "SKILL.md").read_text()
    match = re.match(r"---\n(.*?)\n---\n", text, flags=re.S)
    if not match:
        errors.append("SKILL.md: missing YAML frontmatter")
        return
    block = match.group(1)
    name = re.search(r"^name: *(.+)$", block, flags=re.M)
    description = re.search(r"^description: *(?:>-?\s*\n)?((?:.+\n?)+?)(?=^\w+:|\Z)", block + "\n", flags=re.M)
    if not name or name.group(1).strip() != SKILL.name:
        errors.append("SKILL.md: `name` must equal the folder name")
    value = re.sub(r"\s+", " ", description.group(1)).strip() if description else ""
    if not value or len(value) > 1024:
        errors.append(f"SKILL.md: description must have 1-1024 characters, has {len(value)}")
    lines = text.count("\n")
    if lines >= 500:
        errors.append(f"SKILL.md: {lines} lines, must stay below 500")
    print(f"SKILL.md: {lines} lines, description {len(value)} characters")


def check_markdown(files: list[pathlib.Path]) -> set[pathlib.Path]:
    linked: set[pathlib.Path] = set()
    known_anchors: dict[pathlib.Path, set[str]] = {}
    for path in files:
        text = path.read_text()
        name = relative(path)
        fences = re.findall(r"^ *(`{3,})(.*)$", text, flags=re.M)
        if len(fences) % 2:
            errors.append(f"{name}: unbalanced code fences")
        elif not all(info.strip() for _, info in fences[::2]):
            errors.append(f"{name}: code block without a language")
        prose = without_code(text)
        if len(re.findall(r"^# ", prose, flags=re.M)) != 1:
            errors.append(f"{name}: expected exactly one H1")
        if not is_generated(path) and path.name != "README.md" and text.count("\n") > 100 and path.parent == REFERENCES \
                and not re.search(r"^## Contents", text, flags=re.M):
            errors.append(f"{name}: over 100 lines without a Contents section")
        if not is_generated(path) and text.count("\n") > 600:
            warnings.append(f"{name}: {text.count(chr(10))} lines, consider splitting")
        for target in re.findall(r"\]\(([^)\s]+)\)", prose if is_generated(path) else re.sub(r"^( *)(`{3,}).*?^\1\2`*\s*$", "", text, flags=re.M | re.S)):
            if re.match(r"[a-z]+:", target):
                continue
            file_part, _, anchor = target.partition("#")
            resolved = (path.parent / file_part).resolve() if file_part else path
            if not resolved.exists():
                errors.append(f"{name}: broken link {target}")
                continue
            linked.add(resolved)
            if anchor and resolved.suffix == ".md":
                if resolved not in known_anchors:
                    known_anchors[resolved] = anchors(resolved)
                if anchor not in known_anchors[resolved]:
                    errors.append(f"{name}: broken anchor {target}")
    return linked


def check_orphans(linked: set[pathlib.Path]) -> None:
    skill_text = (SKILL / "SKILL.md").read_text()
    for path in sorted(REFERENCES.rglob("*.md")):
        if path.parent == REFERENCES and f"references/{path.name}" not in skill_text:
            errors.append(f"{relative(path)}: not listed in SKILL.md")
        elif path.parent != REFERENCES and path.name != "README.md" and path not in linked:
            errors.append(f"{relative(path)}: orphaned, no link points to it")


def check_duplicates(files: list[pathlib.Path]) -> None:
    seen: dict[str, pathlib.Path] = {}
    for path in files:
        content = path.read_text()
        if content in seen:
            errors.append(f"{relative(path)}: duplicate of {relative(seen[content])}")
        seen[content] = path


def check_coverage() -> None:
    inventory = SKILL / "maintenance" / "coverage.csv"
    with inventory.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    totals: dict[str, int] = {}
    urls: set[str] = set()
    for row in rows:
        url, status = row["url"], row["status"]
        totals[status] = totals.get(status, 0) + 1
        if url in urls:
            errors.append(f"coverage.csv: duplicate {url}")
        urls.add(url)
        if status not in STATUSES:
            errors.append(f"coverage.csv: unknown status {status!r} for {url}")
        if status in ("full", "partial"):
            for destination in row["destination"].split(";"):
                if not (SKILL / destination.strip().partition("#")[0]).is_file():
                    errors.append(f"coverage.csv: {url} -> missing file {destination}")
        if status != "full" and not row["note"].strip():
            errors.append(f"coverage.csv: {status} without a reason for {url}")
    print(f"coverage: {len(rows)} pages, " + ", ".join(f"{count} {status}" for status, count in sorted(totals.items())))


def main() -> int:
    files = sorted(p for p in SKILL.rglob("*.md") if "node_modules" not in p.parts)
    check_frontmatter()
    linked = check_markdown(files)
    check_orphans(linked)
    check_duplicates(files)
    check_coverage()
    for message in warnings:
        print(f"warning  {message}")
    for message in errors:
        print(f"ERROR    {message}")
    print(f"{len(files)} Markdown files, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
