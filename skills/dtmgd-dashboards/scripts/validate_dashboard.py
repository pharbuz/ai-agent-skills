#!/usr/bin/env python3
"""Offline checks for Dynatrace Managed (Dashboards Classic) dashboard JSON.

Standard library only; never contacts Dynatrace. A clean run means the file
matches the documented model and the consistency rules below. It does NOT mean
that metrics, entities, or management zones exist, or that the server accepts it.

  validate_dashboard.py dash.json                      check an export / PUT body
  validate_dashboard.py dash.json --mode create        also reject a body "id"
  validate_dashboard.py new.json --baseline old.json   also report what changed
  validate_dashboard.py dash.json --print-expressions  derive metricExpressions
  validate_dashboard.py dash.json --fill-expressions   write them where missing or []
  validate_dashboard.py tpl.json --allow-placeholders  accept REPLACE_* markers

Exit code: 0 no errors, 1 errors found, 2 file unreadable or not JSON.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / "assets" / "dashboard-model.json"
METRICS = MODEL.with_name("builtin-metrics.tsv")
GRID = 38
SINGLE_METRIC = {"SINGLE_VALUE", "TOP_LIST", "PIE_CHART", "HEATMAP", "HONEYCOMB", "HISTOGRAM"}
INF_VIZ = {"SINGLE_VALUE", "TOP_LIST", "PIE_CHART", "HONEYCOMB", "TABLE"}
OBSERVED_EXTRA = {
    # Seen in real exports, absent from the documented model.
    ("DashboardMetadata", "popularity"),
}
OBSERVED_TILE_TYPES = {"LOG_QUERY"}
AGG = {
    "AVG": "avg", "SUM": "sum", "MIN": "min", "MAX": "max", "COUNT": "count",
    "MEDIAN": "median", "VALUE": "value", "PERCENTILE_10": "percentile(10)",
    "PERCENTILE_75": "percentile(75)", "PERCENTILE_90": "percentile(90)",
}
AGGREGATIONS = {"avg", "count", "max", "median", "min", "percentile", "sum", "value"}
TRANSFORMATIONS = AGGREGATIONS | {
    "auto", "histogram", "default", "delta", "filter", "fold", "last", "lastReal", "limit", "merge", "names",
    "parents", "partition", "rate", "rollup", "setUnit", "smooth", "sort", "splitBy", "timeshift", "toUnit",
}
FIXED_FILTERS = {
    "OS_TYPE", "SERVICE_TYPE", "DEPLOYMENT_TYPE", "APPLICATION_INJECTION_TYPE", "PAAS_VENDOR_TYPE",
    "DATABASE_VENDOR", "HOST_VIRTUALIZATION_TYPE", "HOST_MONITORING_MODE", "KUBERNETES_CLUSTER",
    "RELATED_CLOUD_APPLICATION", "RELATED_NAMESPACE",
}
KEYED_FILTERS = re.compile(
    r"(SERVICE_TAG_KEY|HOST_TAG_KEY|APPLICATION_TAG_KEY|PROCESS_GROUP_TAG_KEY|"
    r"PROCESS_GROUP_INSTANCE_TAG_KEY|CUSTOM_DIMENSION):.+")
RELATIVE = r"-\d+(m|h|d|w|M|y)(@\w+)?( to (now|-\d+(m|h|d|w|M|y)(@\w+)?))?"
TIMEFRAME = re.compile(rf"{RELATIVE}|[Ll]ast \d+ \w+|l_\d+_\w+|\d{{4}}-\d{{2}}-\d{{2}}.*")
ENTITY_ID = re.compile(r"\b[A-Z][A-Z_]{2,}-[0-9A-F]{16}\b")
PLACEHOLDER = re.compile(r"REPLACE_[A-Z0-9_]+")
MONACO = re.compile(r"\{\{.*?\}\}")


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, where, text):
        self.items.append((level, where, text))

    def error(self, where, text):
        self.add("ERROR", where, text)

    def warn(self, where, text):
        self.add("WARN", where, text)

    def info(self, where, text):
        self.add("INFO", where, text)


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        return json.loads(text), text
    except json.JSONDecodeError:
        # Monaco templates may hold unquoted values such as: "limit": {{ .limit }}
        patched = re.sub(r"([:\[,]\s*)\{\{.*?\}\}", r"\1null", text)
        if patched == text:
            raise
        return json.loads(patched), text


def check_model(value, spec, where, model, rep, schema=""):
    """Validate value against the condensed OpenAPI model."""
    if value is None:
        return
    if "ref" in spec:
        name = spec["ref"]
        if not isinstance(value, dict):
            rep.error(where, f"expected an object ({name}), got {type(value).__name__}")
            return
        if name == "Tile":
            tile_type = value.get("tileType")
            if tile_type in model["tileModels"]:
                name = model["tileModels"][tile_type]
            elif tile_type in OBSERVED_TILE_TYPES:
                rep.warn(where, f"tileType {tile_type} is observed in exports but not in the documented enum; "
                                "preserve it, do not author it")
                return
            elif tile_type is not None:
                rep.error(where, f"unknown tileType {tile_type!r}")
                return
        node = model["schemas"][name]
        for key in node["required"]:
            if key not in value:
                rep.error(where, f"missing required property {key!r} ({name})")
            elif value[key] is None and name != "DataExplorerQuery":
                # Exports hold null for unused fields of a Data Explorer query.
                rep.error(where, f"required property {key!r} is null ({name})")
        for key, child in value.items():
            if key in node["properties"]:
                check_model(child, node["properties"][key], f"{where}.{key}", model, rep, name)
            elif (name, key) in OBSERVED_EXTRA:
                rep.info(where, f"{key!r} is export metadata, not a documented input property")
            else:
                rep.warn(where, f"undocumented property {key!r} ({name})")
    elif "array" in spec:
        if not isinstance(value, list):
            rep.error(where, "expected an array")
            return
        for i, child in enumerate(value):
            if child is None:
                rep.error(f"{where}[{i}]", "null array item")
            check_model(child, spec["array"], f"{where}[{i}]", model, rep, schema)
    elif "map" in spec:
        if not isinstance(value, dict):
            rep.error(where, "expected an object")
            return
        for key, child in value.items():
            check_model(child, spec["map"], f"{where}.{key}", model, rep, schema)
    else:
        if isinstance(value, str) and MONACO.fullmatch(value.strip()):
            return
        kind = spec["type"]
        good = {
            "string": isinstance(value, str),
            "boolean": isinstance(value, bool),
            "integer": isinstance(value, int) and not isinstance(value, bool),
            "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        }.get(kind, True)
        if not good:
            rep.error(where, f"expected {kind}, got {type(value).__name__}")
        elif "enum" in spec and value not in spec["enum"]:
            if where.endswith(".nameSize") and value == "":
                rep.info(where, 'nameSize "" is observed in exports; use null in new tiles')
            else:
                rep.error(where, f"{value!r} is not one of {', '.join(spec['enum'])}")
        elif "maxLength" in spec and len(value) > spec["maxLength"]:
            rep.error(where, f"length {len(value)} exceeds {spec['maxLength']}")


# --- Data Explorer: derive metricExpressions from queries -------------------

def quote_dimension(dim):
    if re.fullmatch(r"[A-Za-z_]\w*", dim):
        return dim
    return '"' + dim.replace("~", "~~").replace('"', '~"') + '"'


def filter_clause(node):
    """One nested filter as Data Explorer writes it; None if the form is not verified."""
    dim = node.get("filter") or ""
    kind = node.get("filterType")
    if not dim.startswith("dt.entity.") or node.get("relationship") or node.get("nestedFilters"):
        return None
    if node.get("filterOperator") not in (None, "OR"):
        return None
    parts = []
    for crit in node.get("criteria") or []:
        if crit.get("evaluator") not in (None, "IN"):
            return None
        value = str(crit.get("value", ""))
        if '"' in value or "~" in value:
            return None
        if kind == "TAG":
            inner = f'tag(~"{value}~")'
        elif kind == "ID":
            inner = f'entityId(~"{value}~")'
        elif kind == "NAME":
            inner = f'entityName.equals(~"{value}~")' if crit.get("matchExactly") else f'entityName(~"{value}~")'
        elif kind == "ENTITY_ATTRIBUTE" and node.get("entityAttribute"):
            inner = f'{node["entityAttribute"]}(~"{value}~")'
        else:
            return None
        entity = dim[len("dt.entity."):]
        parts.append(f'in("{dim}",entitySelector("type({entity}),{inner}"))')
    return f"or({','.join(parts)})" if parts else None


def query_selector(query):
    """Selector for one query, or None when it cannot be derived reliably."""
    if not query.get("metric"):
        return query.get("metricSelector") or None
    unsupported = (
        query.get("defaultValue") is not None or query.get("timeShift")
        or query.get("rate") not in (None, "NONE")
        or query.get("timeAggregation") not in (None, "DEFAULT")
        or query.get("histogram") or query.get("foldTransformation")
    )
    if unsupported:
        return None
    out = query["metric"]
    nested = (query.get("filterBy") or {}).get("nestedFilters") or []
    if nested:
        clauses = [filter_clause(n) for n in nested]
        if None in clauses or (query["filterBy"].get("filterOperator") not in (None, "AND")):
            return None
        out += f":filter(and({','.join(clauses)}))"
    out += f":splitBy({','.join(quote_dimension(d) for d in query.get('splitBy') or [])})"
    agg = AGG.get(query.get("spaceAggregation"))
    if agg:
        out += f":{agg}"
    direction = "ascending" if query.get("sortBy") == "ASC" else "descending"
    if query.get("sortByDimension"):
        out += f":names:sort(dimension({quote_dimension(query['sortByDimension'])},{direction}))"
    else:
        out += f":sort(value({agg or 'auto'},{direction}))"
    limit = 20 if query.get("limit") is None else query["limit"]
    if isinstance(limit, int) and limit > 0:
        out += f":limit({limit})"
    return out


def derive_expressions(tile):
    """metricExpressions in the form Data Explorer stores them, or None."""
    viz = (tile.get("visualConfig") or {}).get("type")
    queries = [q for q in tile.get("queries") or [] if q.get("enabled")]
    selectors = [query_selector(q) for q in queries]
    settings = tile.get("queriesSettings") or {}
    if not selectors or None in selectors or settings.get("foldTransformation"):
        return None
    if viz in ("HEATMAP", "HISTOGRAM"):
        return None  # no verified sample of the stored form
    suffix = ":names" if viz in ("TABLE", "HONEYCOMB") else ":limit(100):names"
    resolution = "Inf" if viz in INF_VIZ else (settings.get("resolution") or "null")
    out = [f"resolution={resolution}&" + ",".join(f"({s}){suffix}" for s in selectors)]
    single = (tile["visualConfig"].get("singleValueSettings") or {})
    if viz == "SINGLE_VALUE" and (single.get("showSparkLine") or single.get("showTrend")):
        out.append("resolution=null&" + ",".join(f"({s})" for s in selectors))
    return out


def normalise(text):
    text = re.sub(r"\s+", "", text)
    return re.sub(r"percentile\((\d+)\.0\)", r"percentile(\1)", text)


# --- Selector analysis -------------------------------------------------------

def load_units():
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    chart = model["schemas"]["CustomFilterChartConfig"]["properties"]
    # "%", "TB" and "none" occur in exports; the ids come from the chart unit enum.
    return set(chart["leftAxisCustomUnit"]["enum"]) | {"auto", "none", "%", "TB"}


UNITS = load_units()


def load_metrics():
    rows = (line.rstrip("\n").split("\t") for line in METRICS.read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#"))
    return {key: (unit, set(aggs.split(","))) for key, unit, aggs in rows}


CATALOGUE = load_metrics()


def chain(text):
    """Names of the top-level transformations that follow a metric key."""
    names, i = [], 0
    while True:
        found = re.match(r"\s*:\s*([A-Za-z]+)\s*", text[i:])
        if not found:
            return names
        names.append(found.group(1))
        i += found.end()
        if text[i:i + 1] == "(":
            depth, quoted = 0, False
            while i < len(text):
                ch = text[i]
                if ch == "~":
                    i += 1
                elif ch == '"':
                    quoted = not quoted
                elif not quoted:
                    depth += (ch == "(") - (ch == ")")
                    if depth == 0:
                        i += 1
                        break
                i += 1


def builtin_uses(selector):
    """(key, transformations) for every builtin metric in a selector."""
    for found in re.finditer(r'builtin:[A-Za-z](?:[\w.\-]|"[^"]*")*(?:\w|"[^"]*")', selector):
        yield found.group(), chain(selector[found.end():])


def check_semantics(query, rule, threshold, viz, where, rep):
    """Compare a query with the metric catalogue and its unit and thresholds."""
    selector = query.get("metricSelector") or query.get("metric") or ""
    uses = list(builtin_uses(selector))
    for name in re.findall(r"\)\s*:\s*([A-Za-z]+)", re.sub(r'"(?:~.|[^"~])*"', '""', selector)):
        if name not in TRANSFORMATIONS:
            rep.error(where, f"unknown transformation :{name}")
    for key, names in uses:
        for name in names:
            if name not in TRANSFORMATIONS:
                rep.error(where, f"unknown transformation :{name}")
        if key not in CATALOGUE:
            rep.warn(where, f"{key} is not in the bundled metric catalogue; verify it with GET /metrics/{{key}}")
            continue
        supported = CATALOGUE[key][1]
        first = next((n for n in names if n in AGGREGATIONS or n == "auto"), None)
        if query.get("metric"):
            first = AGG.get(query.get("spaceAggregation"), "auto").split("(")[0]
        if first and first != "auto" and first not in supported:
            # Exports use sum and avg on metrics that list only other aggregations.
            report = rep.info if first in ("sum", "avg") else rep.warn
            report(where, f"{key} does not list aggregation {first}; documented: {', '.join(sorted(supported))}")
    known = {CATALOGUE[k][0] for k, _ in uses if k in CATALOGUE}
    keys = " ".join(k for k, _ in uses)
    if known == {"Percent"} and "/" not in selector and re.search(r"(^|[^\d])100\s*\*|\*\s*\(?100(?!\d)", selector):
        rep.warn(where, "metric is already a percentage, yet it is multiplied by 100")
    if len(uses) == 1 and re.search(r"(errors|successes)\.[\w.]*rate$", keys) and (
            ":splitBy()" in selector or (query.get("metric") and not query.get("splitBy"))):
        rep.info(where, "average of a rate over all entities; idle and busy ones count the same")
    values = [r.get("value") for r in (threshold or {}).get("rules") or [] if r.get("value") is not None]
    unit = (rule or {}).get("unitTransform")
    if unit and unit not in UNITS and not MONACO.search(unit):
        rep.warn(where, f"unitTransform {unit!r} is not a known unit id")
    if len(values) < 2 or viz == "PIE_CHART" or len(uses) != 1:
        return
    if known == {"Microsecond"} and unit in (None, "auto") and 0 < max(values) < 10000:
        rep.warn(where, f"thresholds {values} apply to microseconds because the unit is auto; milliseconds meant?")
    ascending = values[0] < values[-1]
    if re.search(r"errors|usage|usedPct|response\.", keys) and not ascending:
        rep.warn(where, f"thresholds {values} treat a high value of {keys} as good")
    if re.search(r"successes|availability$|disk\.(avail|free)", keys) and ascending:
        rep.warn(where, f"thresholds {values} treat a low value of {keys} as good")


# --- Rule checks ------------------------------------------------------------

def balanced(selector):
    """Parentheses balance outside quotes, honouring the ~ escape."""
    depth, quoted, i = 0, False, 0
    while i < len(selector):
        ch = selector[i]
        if ch == "~":
            i += 2
            continue
        if ch == '"':
            quoted = not quoted
        elif not quoted:
            depth += (ch == "(") - (ch == ")")
            if depth < 0:
                return False
        i += 1
    return depth == 0 and not quoted


def check_selector(selector, where, rep):
    if not balanced(selector):
        rep.error(where, "unbalanced parentheses or quotes in metric selector")
    if re.match(r"\s*(fetch|timeseries|data)\s", selector) or re.search(r"\|\s*(filter|summarize|fields|sort|limit)\b", selector):
        rep.error(where, "looks like DQL; Data Explorer tiles take metric selectors")
    if re.search(r"(?:^|[(,+*/\s-])dt\.(?!entity)[a-z]+\.", selector):
        rep.warn(where, "metric key starts with 'dt.', the Grail naming style; confirm it exists in this environment")


def check_data_explorer(tile, where, rep):
    queries = tile.get("queries")
    config = tile.get("visualConfig")
    if not queries or not config:
        rep.error(where, "DATA_EXPLORER tile is incomplete: no queries or no visualConfig")
        return
    ids = [q.get("id") for q in queries]
    enabled = [q for q in queries if q.get("enabled")]
    viz = config.get("type")
    if len(set(ids)) != len(ids):
        rep.error(where, "duplicate query ids")
    if len(queries) > 10:
        rep.error(where, f"{len(queries)} queries; the documented maximum is 10")
    if not enabled:
        rep.warn(where, "every query is disabled")
    if viz in SINGLE_METRIC and len(enabled) > 1:
        rep.warn(where, f"{viz} shows one metric but {len(enabled)} queries are enabled")
    for query in queries:
        spot = f"{where}.queries[{query.get('id')}]"
        if bool(query.get("metric")) == bool(query.get("metricSelector")):
            rep.error(spot, "set exactly one of metric (builder) or metricSelector (advanced mode)")
        if query.get("metricSelector"):
            check_selector(query["metricSelector"], spot, rep)
        rule = next((r for r in config.get("rules") or [] if r.get("matcher") == f"{query.get('id')}:"), None)
        limits = [t for t in config.get("thresholds") or [] if t.get("queryId") in (None, query.get("id"))]
        check_semantics(query, rule, limits[0] if limits else None, viz, spot, rep)
        if query.get("metric") and ":" in query["metric"].split(":", 1)[-1]:
            rep.warn(spot, "'metric' takes a bare metric key; move transformations to metricSelector")
    for rule in config.get("rules") or []:
        matcher = rule.get("matcher") or ""
        if matcher.split(":", 1)[0] not in ids:
            rep.warn(where, f"visualConfig rule matcher {matcher!r} matches no query id")
    for axis in ((config.get("axes") or {}).get("yAxes")) or []:
        for ref in axis.get("queryIds") or []:
            if ref not in ids:
                rep.error(where, f"y axis references unknown query id {ref!r}")
    for threshold in config.get("thresholds") or []:
        ref = threshold.get("queryId")
        if ref and ref not in ids:
            rep.warn(where, f"threshold references unknown query id {ref!r}")
        values = [r.get("value") for r in threshold.get("rules") or [] if r.get("value") is not None]
        if values:
            if viz == "PIE_CHART":
                rep.warn(where, "thresholds do not apply to pie charts")
            if values != sorted(values) and values != sorted(values, reverse=True):
                rep.warn(where, f"threshold values are not monotonic: {values}")
            if len(set(values)) != len(values):
                rep.warn(where, f"duplicate threshold values make one colour unreachable: {values}")
    stored = tile.get("metricExpressions") or []
    if not stored:
        rep.warn(where, "metricExpressions is missing; derive it with --print-expressions")
    derived = derive_expressions(tile)
    stale = False
    for query in enabled:
        selector = query_selector(query)
        if selector and stored and not any(normalise(selector) in normalise(e) for e in stored):
            stale = True
            rep.warn(where, f"metricExpressions does not contain query {query.get('id')}; "
                            "stale expression, or only a different filter order")
    if stored and derived and not stale and [normalise(e) for e in stored] != [normalise(e) for e in derived]:
        rep.info(where, "metricExpressions uses a different resolution or suffix than the usual stored form")
    if not tile.get("name"):
        rep.warn(where, "Data Explorer tile has no title")


def label(index, tile):
    name = tile.get("name") or tile.get("tileType") or "?"
    return f"tiles[{index}] {tile.get('tileType')} {name[:40]!r}"


def has_bounds(tile):
    b = tile.get("bounds")
    return isinstance(b, dict) and all(
        isinstance(b.get(k), int) and not isinstance(b.get(k), bool) for k in ("top", "left", "width", "height"))


def check_timeframe(frame, where, rep):
    if re.search(r"\d{4}-\d{2}-\d{2}", frame):
        rep.warn(where, f"absolute timeframe {frame!r} will go stale")
    elif frame and not TIMEFRAME.fullmatch(frame) and not MONACO.search(frame):
        rep.warn(where, f"timeframe {frame!r} has no known form; use for example '-2h'")


def check_tiles(tiles, rep, max_width):
    placed = []
    for i, tile in enumerate(tiles):
        if not isinstance(tile, dict):
            continue
        where = label(i, tile)
        kind = tile.get("tileType")
        if has_bounds(tile):
            b = tile["bounds"]
            placed.append((where, b))
            if b["width"] <= 0 or b["height"] <= 0 or b["left"] < 0 or b["top"] < 0:
                rep.error(where, f"invalid bounds {b}")
            elif any(b[k] % GRID for k in ("top", "left", "width", "height")):
                rep.warn(where, f"bounds are not multiples of {GRID} px (observed editor grid)")
        elif isinstance(tile.get("bounds"), dict):
            rep.error(where, "bounds need integer top, left, width, and height")
        if tile.get("configured") is False:
            rep.warn(where, "configured is false: placed but not ready to use")
        if kind == "DATA_EXPLORER":
            try:
                check_data_explorer(tile, where, rep)
            except (AttributeError, TypeError):
                rep.error(where, "malformed queries or visualConfig; fix the structural errors first")
        elif kind == "MARKDOWN":
            body = str(tile.get("markdown") or "")
            if len(body) > 1000:
                rep.warn(where, f"markdown has {len(body)} characters; documented tile limit is 1,000")
            if re.search(r"https?://[^\s)]+/e/[0-9a-f-]{36}", body):
                rep.warn(where, "absolute link contains a host and environment ID; use a relative link")
        elif kind == "OPEN_PROBLEMS":
            selector = tile.get("problemSelector") or ""
            if re.search(r"\bentityId\(", selector):
                rep.warn(where, "entityId() is not a documented problemSelector criterion; use affectedEntities()")
            for text in re.findall(r'text\("(.*?)"\)', selector):
                if len(text) > 30:
                    rep.error(where, "problemSelector text() is limited to 30 characters")
        elif kind == "CUSTOM_CHARTING":
            rep.warn(where, "Custom Charting is legacy; the API offers migration to DATA_EXPLORER")
        elif "assignedEntities" in tile:
            if not tile["assignedEntities"]:
                rep.warn(where, "no assignedEntities")
            for item in tile["assignedEntities"] or [] if kind != "SLO" else []:
                text = str(item)
                if kind != "APPLICATION_WORLDMAP" and not (ENTITY_ID.fullmatch(text) or PLACEHOLDER.search(text) or MONACO.search(text)):
                    rep.warn(where, f"assigned entity {text!r} does not look like an entity ID")
        frame = (tile.get("tileFilter") or {}).get("timeframe") or ""
        check_timeframe(frame, where, rep)
    for i, (name_a, a) in enumerate(placed):
        for name_b, b in placed[i + 1:]:
            if (a["left"] < b["left"] + b["width"] and b["left"] < a["left"] + a["width"]
                    and a["top"] < b["top"] + b["height"] and b["top"] < a["top"] + a["height"]):
                rep.error(name_a, f"overlaps {name_b}")
    right = max((b["left"] + b["width"] for _, b in placed), default=0)
    if right > max_width:
        rep.warn("tiles", f"layout is {right} px wide; viewers narrower than that must scroll (--max-width {max_width})")
    copies = {}
    for i, tile in enumerate(tiles):
        if isinstance(tile, dict) and tile.get("tileType") == "DATA_EXPLORER" and tile.get("queries"):
            body = {k: v for k, v in tile.items() if k not in ("bounds", "tileFilter", "metricExpressions")}
            copies.setdefault(json.dumps(body, sort_keys=True), []).append(i)
    for same in copies.values():
        if len(same) > 1:
            rep.warn("tiles", f"tiles {same} have the same title and query (tile filters may differ)")
    if len(tiles) > 40:
        rep.info("tiles", f"{len(tiles)} tiles; consider splitting the dashboard (design advice, not a limit)")


def diff_baseline(old, new, rep):
    """Report every tile that was removed, edited, moved, reordered, or added."""
    before = [t for t in old.get("tiles") or [] if isinstance(t, dict)]
    after = [t for t in new.get("tiles") or [] if isinstance(t, dict)]

    def body(tile):
        return {k: v for k, v in tile.items() if k != "bounds"}

    def identity(tile):
        return tile.get("tileType"), tile.get("name")

    # Pair tiles from the strictest rule to the loosest; each is used once.
    pairs = {}
    for same in (lambda a, b: a == b, lambda a, b: body(a) == body(b), lambda a, b: identity(a) == identity(b)):
        for i, tile in enumerate(before):
            if i not in pairs:
                j = next((j for j, t in enumerate(after) if j not in pairs.values() and same(tile, t)), None)
                if j is not None:
                    pairs[i] = j
    kept = 0
    for i, tile in enumerate(before):
        if i not in pairs:
            rep.info("baseline", f"removed: {label(i, tile)}")
            continue
        other = after[pairs[i]]
        changed = sorted(k for k in set(tile) | set(other)
                         if k != "bounds" and (k not in tile or k not in other or tile[k] != other[k]))
        if changed:
            rep.info("baseline", f"edited: {label(i, tile)}: {', '.join(changed)}")
        if tile.get("bounds") != other.get("bounds"):
            rep.info("baseline", f"moved or resized: {label(i, tile)}: {tile.get('bounds')} -> {other.get('bounds')}")
        kept += not changed and tile.get("bounds") == other.get("bounds")
    for j, tile in enumerate(after):
        if j not in pairs.values():
            rep.info("baseline", f"added: {label(j, tile)}")
    order = [pairs[i] for i in sorted(pairs)]
    if order != sorted(order):
        rep.warn("baseline", "original tiles are in a different order")
    rep.info("baseline", f"{kept} of {len(before)} original tiles unchanged")
    for part in sorted((set(old) | set(new)) - {"tiles"}):
        if old.get(part) != new.get(part):
            rep.info("baseline", f"top-level {part!r} changed")


def fill_expressions(path, dash, text):
    """Write derived expressions into tiles where they are missing or empty."""
    if json.loads(text) != dash:
        raise ValueError("not plain JSON")
    filled, open_tiles = 0, []
    for i, tile in enumerate(dash.get("tiles") or []):
        if tile.get("tileType") == "DATA_EXPLORER" and not tile.get("metricExpressions"):
            derived = derive_expressions(tile)
            if derived:
                tile["metricExpressions"] = derived
                filled += 1
            else:
                open_tiles.append(label(i, tile))
    if filled:
        indent = re.search(r"^\{\r?\n([ \t]+)", text)
        out = json.dumps(dash, indent=indent.group(1) if indent else None, ensure_ascii=False)
        Path(path).write_text(out + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
    print(f"filled metricExpressions in {filled} tile(s)")
    for name in open_tiles:
        print(f"not derivable offline: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--mode", choices=("update", "create"), default="update")
    parser.add_argument("--baseline", help="original dashboard to compare with")
    parser.add_argument("--allow-placeholders", action="store_true")
    parser.add_argument("--print-expressions", action="store_true")
    parser.add_argument("--fill-expressions", action="store_true",
                        help="edit the file: add metricExpressions where missing or []")
    parser.add_argument("--max-width", type=int, default=1900, help="warn beyond this right edge in px")
    parser.add_argument("--quiet", action="store_true", help="hide INFO lines")
    args = parser.parse_args()

    try:
        dash, text = load(args.file)
        baseline = load(args.baseline)[0] if args.baseline else None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"ERROR cannot read JSON: {exc}")
        return 2
    model = json.loads(MODEL.read_text(encoding="utf-8"))
    rep = Report()

    if not isinstance(dash, dict):
        print("ERROR top level must be a JSON object")
        return 1
    content = dash.get("content") if isinstance(dash.get("content"), dict) else dash
    if "layouts" in content or isinstance(content.get("tiles"), dict):
        print("ERROR this is a Dashboards document for the latest Dynatrace (SaaS/Grail), "
              "not a Dashboards Classic payload")
        return 1

    if args.print_expressions:
        for i, tile in enumerate(dash.get("tiles") or []):
            if tile.get("tileType") == "DATA_EXPLORER":
                print(f"# {label(i, tile)}")
                derived = derive_expressions(tile)
                print(json.dumps(derived, indent=2, ensure_ascii=False) if derived
                      else "not derivable offline: build the tile in Data Explorer and export it")
        return 0

    if args.fill_expressions:
        try:
            fill_expressions(args.file, dash, text)
        except (json.JSONDecodeError, ValueError):
            print("ERROR --fill-expressions needs plain JSON, not a Monaco template with unquoted values")
            return 1

    check_model(dash, {"ref": "Dashboard"}, "$", model, rep)
    if args.mode == "create" and "id" in dash:
        rep.error("$", "POST body must not contain an id")
    owner = (dash.get("dashboardMetadata") or {}).get("owner")
    if not owner:
        rep.error("$.dashboardMetadata", "owner must be a non-empty string")
    meta = dash.get("dashboardMetadata") or {}
    check_timeframe(str((meta.get("dashboardFilter") or {}).get("timeframe") or ""), "$.dashboardMetadata", rep)
    for item in (meta.get("dynamicFilters") or {}).get("filters") or []:
        if item not in FIXED_FILTERS and not KEYED_FILTERS.fullmatch(str(item)) and not MONACO.search(str(item)):
            rep.error("$.dashboardMetadata.dynamicFilters", f"{item!r} is not a supported dynamic filter")
    if isinstance(dash.get("tiles"), list):
        check_tiles(dash["tiles"], rep, args.max_width)

    markers = sorted(set(PLACEHOLDER.findall(text)))
    if markers:
        report = rep.info if args.allow_placeholders else rep.error
        report("$", "unresolved placeholders: " + ", ".join(markers))
    if MONACO.search(text):
        rep.info("$", "contains Monaco {{ }} template values; not a native API payload until rendered")
    ids = sorted(set(ENTITY_ID.findall(text)))
    if ids:
        rep.info("$", f"{len(ids)} hard-coded entity id(s), environment-specific: {', '.join(ids[:5])}")
    if baseline is not None:
        diff_baseline(baseline, dash, rep)

    for level, where, message in rep.items:
        if not (args.quiet and level == "INFO"):
            print(f"{level:5} {where}: {message}")
    count = Counter(level for level, *_ in rep.items)
    print(f"{count['ERROR']} error(s), {count['WARN']} warning(s) - offline checks only, not server-validated")
    return 1 if count["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
