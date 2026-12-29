# Dashboard JSON

- [Document](#document)
- [dashboardMetadata](#dashboardmetadata)
- [Filters and precedence](#filters-and-precedence)
- [Dynamic filters](#dynamic-filters)
- [Properties shared by all tiles](#properties-shared-by-all-tiles)
- [Bounds and grid](#bounds-and-grid)
- [Editing an export safely](#editing-an-export-safely)

The machine-readable model is
[dashboard-model.json](../assets/dashboard-model.json), condensed from the
Configuration API v1 document. `scripts/validate_dashboard.py` applies it.

## Document

| Property | Required | Notes |
|---|---|---|
| `dashboardMetadata` | yes | See below |
| `tiles` | yes | Array. Order does not set position; `bounds` does |
| `id` | no | Must be absent when creating with POST, and must match the path when updating with PUT **[Doc]** |
| `metadata` | no | Cluster and configuration version, written by the server |

Monaco downloads contain no `id` **[Observed]**.

## dashboardMetadata

| Property | Required | Values and notes |
|---|---|---|
| `name` | yes | Dashboard title |
| `owner` | yes | User name. Must not be null |
| `shared` | no | `false` = private to the owner |
| `preset` | no | Needs the *Change monitoring settings* permission |
| `tags` | no | Array of strings, used to group and find dashboards |
| `dashboardFilter` | no | `{ "timeframe": "-2h", "managementZone": { "id", "name" } }` |
| `dynamicFilters` | no | See below |
| `tilesNameSize` | no | `small`, `medium` (default), `large` |
| `hasConsistentColors` | no | Same series keeps its colour across tiles |

`popularity` occurs in exports but not in the input model **[Observed]**. Keep
it when editing an export; do not add it to new dashboards. `sharingDetails`
in old examples no longer exists **[Doc]**; use the share settings endpoint.

## Filters and precedence

**[Doc]** Tile setting, then dashboard default, then the global selector in the
UI. The first one that is set wins, for timeframe and management zone alike.

```json
{
  "dashboardFilter": {
    "timeframe": "-2h",
    "managementZone": { "id": "REPLACE_MANAGEMENT_ZONE_ID", "name": "REPLACE_MANAGEMENT_ZONE_NAME" }
  }
}
```

- `managementZone.id` is required when the object is present. The server treats
  `name` as read-only, so a wrong name does not cause an error.
- Set the object to `null` to follow the user's global selection.
- A tile override with `"id": "all"` ignores the dashboard's zone **[Observed]**.
- Users without permission for the zone see empty tiles **[Doc]**.
- Some metrics ignore management zones: those whose entity dimension covers
  several entity types, such as `dt.entity.monitored_entity` **[Doc]**.

Timeframe is a string. Forms seen in official examples or exports: `-30m`,
`-2h`, `-7d to now`, `-3h to now`, `-1w`. The API model does not define a
grammar **[Varies]**, so prefer the short relative form. Absolute ranges
(`2024-01-01 00:00 to …`) go stale; use them only for a fixed incident report.

Refresh interval follows the timeframe **[Doc]**: up to 2 h every minute, 2–6 h
every 5 min, 6–24 h every 15 min, 24–72 h every 30 min, longer every hour.

## Dynamic filters

Dynamic filters add filter fields that viewers can use without editing.

```json
{
  "dynamicFilters": {
    "filters": ["KUBERNETES_CLUSTER", "SERVICE_TAG_KEY:environment"],
    "genericTagFilters": []
  }
}
```

Both arrays are required when `dynamicFilters` is present. Allowed values
**[Doc]**:

- Fixed: `OS_TYPE`, `SERVICE_TYPE`, `DEPLOYMENT_TYPE`,
  `APPLICATION_INJECTION_TYPE`, `PAAS_VENDOR_TYPE`, `DATABASE_VENDOR`,
  `HOST_VIRTUALIZATION_TYPE`, `HOST_MONITORING_MODE`, `KUBERNETES_CLUSTER`,
  `RELATED_CLOUD_APPLICATION`, `RELATED_NAMESPACE`
- With a suffix: `SERVICE_TAG_KEY:<key>`, `HOST_TAG_KEY:<key>`,
  `APPLICATION_TAG_KEY:<key>`, `PROCESS_GROUP_TAG_KEY:<key>`,
  `PROCESS_GROUP_INSTANCE_TAG_KEY:<key>`, `CUSTOM_DIMENSION:<key>`

`genericTagFilters` entries take `entityTypes` (required), `displayName`,
`tagKey`, and `suggestionsFromEntityType`.

Different filters combine with AND, values of one filter with OR.
`CUSTOM_DIMENSION` and generic tag filters affect only Data Explorer tiles
**[Doc]**. Dynamic filters cannot switch a metric, threshold, or visualization.
No filter selects a service by name. The closest is `SERVICE_TAG_KEY:<key>`, which
needs a tag whose values tell the services apart.

## Properties shared by all tiles

| Property | Required | Notes |
|---|---|---|
| `name` | yes | Title. Static tiles usually hold the type name, such as `Markdown` |
| `tileType` | yes | See [tiles.md](tiles.md) |
| `bounds` | yes | Integers `top`, `left`, `width`, `height` |
| `configured` | no | `true` when the tile is ready to use |
| `nameSize` | no | `small`, `medium`, `large`, or `null` for the dashboard default |
| `tileFilter` | no | Same shape as `dashboardFilter` |
| `isAutoRefreshDisabled` | no | Normally `false` |

## Bounds and grid

Coordinates are pixels from the top left. In every export examined, all bounds
were multiples of **38** and no tiles overlapped **[Observed]**. The docs say
only that tiles snap to a grid. Use multiples of 38.

| Purpose | Width x height | Grid units |
|---|---|---|
| Section header | full width x 38 | n x 1 |
| Compact status (open problems) | 152 x 152 | 4 x 4 |
| Problems, SLO, or database status | 304 x 152 | 8 x 4 |
| Health tile or single value | 304 x 304 | 8 x 8 |
| Chart, half of a 1216 px layout | 608 x 304 | 16 x 8 |

Next free row: the largest `top + height` over all tiles. Sizes are common
choices, not limits. Some tiles need a minimum size to render their content;
check in the UI.

## Editing an export safely

1. Load the file with a JSON parser. Change the object, not the text.
2. Keep unknown properties, `null` values, and tile order.
3. Write with the original indentation and without escaping non-ASCII text.
4. Compare with `--baseline`.

```python
import json
from pathlib import Path

text = Path("original.json").read_text(encoding="utf-8")
dashboard = json.loads(text)
tiles = dashboard["tiles"]
next_row = max((t["bounds"]["top"] + t["bounds"]["height"]
                for t in tiles if t["bounds"].get("top") is not None), default=0)
# append new tiles at next_row here
indent = 2  # match the original; None if it is a single line
out = json.dumps(dashboard, indent=indent, ensure_ascii=False)
Path("new.json").write_text(out + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
```

This does not work on Monaco templates with unquoted `{{ .value }}`. Edit those
as text, or render them first.
