#!/usr/bin/env python3
"""Discover, download, and diff the Dynatrace Developer documentation.

The portal publishes a sitemap and serves official Markdown for every page at
`<page-url>.md`. This script snapshots those pages into a cache directory that
must stay OUTSIDE the skill, and reports what changed since the inventory in
`maintenance/coverage.csv` was last verified.

Usage:
  python3 scripts/sync_docs.py fetch  --cache DIR          # download the snapshot
  python3 scripts/sync_docs.py diff   --cache DIR          # compare with the inventory
  python3 scripts/sync_docs.py accept --cache DIR [URL...] # record hashes as verified

Standard library only.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import csv
import datetime
import hashlib
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

SITEMAP = "https://developer.dynatrace.com/sitemap.xml"
ORIGIN = "https://developer.dynatrace.com"
SKILL = pathlib.Path(__file__).resolve().parent.parent
INVENTORY = SKILL / "maintenance" / "coverage.csv"
WORKERS = 10  # stay polite: small static files behind a CDN


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "docs-snapshot/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def page_path(url: str) -> str:
    return url.removeprefix(ORIGIN).strip("/")


def cache_file(cache: pathlib.Path, url: str) -> pathlib.Path:
    return cache / ((page_path(url) or "index") + ".md")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def fetch_page(cache: pathlib.Path, url: str) -> tuple[str, str]:
    """Return (url, status): ok, no-markdown, or an error string."""
    for attempt in range(3):
        try:
            data = get(f"{ORIGIN}/{page_path(url) or 'index'}.md")
            if data.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
                return url, "no-markdown"
            target = cache_file(cache, url)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return url, "ok"
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return url, "no-markdown"
            status = f"HTTP {error.code}"
        except OSError as error:
            status = str(error)
        time.sleep(1 + attempt)
    return url, status


def fetch(cache: pathlib.Path) -> int:
    if SKILL == cache or SKILL in cache.parents:
        sys.exit("--cache must be outside the skill: raw docs are not distributed with it")
    cache.mkdir(parents=True, exist_ok=True)
    sitemap = get(SITEMAP).decode()
    urls = sorted(set(re.findall(r"<loc>(.*?)</loc>", sitemap)))
    if not urls:
        sys.exit("sitemap contains no URLs")
    with futures.ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda url: fetch_page(cache, url), urls))
    (cache / "_urls.csv").write_text("".join(f"{url},{status}\n" for url, status in results))
    failed = [result for result in results if result[1] not in ("ok", "no-markdown")]
    print(f"{len(urls)} URLs, {sum(s == 'ok' for _, s in results)} downloaded, "
          f"{sum(s == 'no-markdown' for _, s in results)} without Markdown, {len(failed)} failed")
    for url, status in failed:
        print(f"  FAILED {url}: {status}")
    return 1 if failed else 0


def read_snapshot(cache: pathlib.Path) -> dict[str, str]:
    listing = cache / "_urls.csv"
    if not listing.exists():
        sys.exit(f"{listing} is missing; run `fetch` first")
    snapshot = {}
    for line in listing.read_text().splitlines():
        url, status = line.split(",", 1)
        snapshot[url] = digest(cache_file(cache, url).read_bytes()) if status == "ok" else ""
    return snapshot


def read_inventory() -> list[dict[str, str]]:
    with INVENTORY.open(newline="") as handle:
        return list(csv.DictReader(handle))


def diff(cache: pathlib.Path) -> int:
    snapshot = read_snapshot(cache)
    rows = {row["url"]: row for row in read_inventory()}
    added = sorted(snapshot.keys() - rows.keys())
    removed = sorted(rows.keys() - snapshot.keys())
    changed = sorted(u for u in snapshot.keys() & rows.keys() if snapshot[u] != rows[u]["content_hash"])
    for title, urls in (("NEW", added), ("REMOVED", removed), ("CHANGED", changed)):
        for url in urls:
            print(f"{title:8} {url}  ->  {rows.get(url, {}).get('destination', '(unmapped)')}")
    print(f"{len(added)} new, {len(removed)} removed, {len(changed)} changed, {len(snapshot)} total")
    return 1 if added or removed or changed else 0


def accept(cache: pathlib.Path, only: list[str]) -> int:
    snapshot = read_snapshot(cache)
    rows = read_inventory()
    today = datetime.date.today().isoformat()
    unknown = set(only) - {row["url"] for row in rows}
    if unknown:
        sys.exit(f"not in the inventory (add a row first): {sorted(unknown)}")
    count = 0
    for row in rows:
        if row["url"] in snapshot and (not only or row["url"] in only):
            row["content_hash"], row["verified"] = snapshot[row["url"]], today
            count += 1
    with INVENTORY.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"recorded {count} pages as verified on {today}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("fetch", "diff", "accept"))
    parser.add_argument("--cache", type=pathlib.Path, required=True, help="snapshot directory outside the skill")
    parser.add_argument("urls", nargs="*", help="accept only: limit to these page URLs")
    args = parser.parse_args()
    cache = args.cache.resolve()
    if args.command == "fetch":
        return fetch(cache)
    return diff(cache) if args.command == "diff" else accept(cache, args.urls)


if __name__ == "__main__":
    sys.exit(main())
