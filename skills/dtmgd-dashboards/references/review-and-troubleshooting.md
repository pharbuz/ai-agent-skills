# Review and troubleshooting

- [Review procedure](#review-procedure)
- [Checklist](#checklist)
- [Report format](#report-format)
- [Mistakes and corrections](#mistakes-and-corrections)
- [Symptoms](#symptoms)

## Review procedure

1. Run `python3 scripts/validate_dashboard.py export.json`.
2. Reconstruct the layout: sort tiles by `top`, then `left`; group by header.
   Read it as the audience would.
3. For each data tile, compare title, query, unit, and thresholds.
4. Check scope: dashboard zone, tile overrides, selectors, IDs.
5. Treat script output as a start. It cannot judge titles, grouping, or intent.
   Compare titles with queries yourself, for example "Max CPU" with `:avg`.
6. Separate **defects** (wrong or broken) from **preferences**. Do not present
   advice as a product rule.
7. Do not claim a tile is empty, slow, or wrong at runtime from JSON alone.

## Checklist

**Technical**

- Tiles with missing `queries` or `visualConfig`, `configured: false`, or null bounds
- `metricExpressions` that no longer match `queries`
- Axis, rule, or threshold that references a missing query ID
- Unsupported aggregation, wrong unit, or a percentage scaled twice
- Overlapping tiles; off-grid bounds

**Usability**

- No clear question, or diagnostics before status
- Too wide or too long; no sections; inconsistent sizes
- Missing or misleading titles; unnamed units
- Thresholds in the wrong direction, on a pie, or never reachable
- Overloaded charts; averages that hide outliers

**Maintainability**

- Hard-coded entity IDs, absolute links, absolute timeframes
- The same tile copied per entity instead of a split
- Long selectors repeated in many tiles
- Legacy Custom Charting tiles
- No default management zone or other scope
- No purpose, owner, or tags
- Secrets, personal data, or customer names in Markdown

## Report format

| Severity | Use for |
|---|---|
| High | Wrong numbers, tiles that cannot work, false green status |
| Medium | Misleading or hard to read, not portable, stale range |
| Low | Consistency, naming, style |

Rate a suspected defect by its effect if true, and mark it **to verify** with the
check that would settle it.

Per finding: tile title and index, evidence from the JSON, effect, fix. Close
with what was not verified, typically live data, permissions, and existence of
metrics and entities.

## Mistakes and corrections

**SaaS structure in a Managed dashboard.** `tiles` as an object, `layouts`, a
`content` wrapper, or `query: "fetch logs"` is a different product. Rebuild with
a `tiles` array, `bounds`, and metric selectors.

**Both query forms set.** Wrong: `"metric": "builtin:host.cpu.usage"` together
with a `metricSelector`. Keep one and set the other to `null`.

**Thresholds in the wrong unit.** Response time is stored in microseconds.
With `unitTransform: "auto"`, a limit of 500 ms is `500000`. With
`"MilliSecond"` it is `500`.

**Averaged percentages.**

```text
Wrong:  builtin:service.errors.server.rate:splitBy():avg
Right:  ((builtin:service.errors.server.count:splitBy():value:default(0))/(builtin:service.requestCount.server:splitBy():value))*(100)
```

**Limit on operands.** `(a:limit(10))/(b:limit(10))` pairs different top tens and
loses results. Use `(a/b):sort(value(avg,descending)):limit(10)`.

**Unescaped quotes.** `entitySelector("type(HOST),tag("prod")")` breaks. Inner
quotes need a tilde: `tag(~"prod~")`.

**Undocumented problem criterion.** `entityId("SERVICE-…")` in
`problemSelector`; use `affectedEntities("SERVICE-…")`.

**False green.** An `OPEN_PROBLEMS` tile whose selector matches nothing, for
example a misspelled tag, is always green. Verify the selector once without
the status filter.

## Symptoms

| Symptom | Check |
|---|---|
| Whole dashboard empty | Management zone ID from another environment; viewer lacks permission for the zone; default timeframe |
| One tile empty | Metric key, unsupported aggregation, filter with no match, wrong escape, ratio with unmatched dimensions |
| Tile ignores the management zone | Metric without a matching entity dimension; tile override |
| Tile ignores a dynamic filter | Custom dimension and generic tag filters work only on Data Explorer tiles |
| Values off by 1,000 or 1,000,000 | Microseconds; `unitTransform` |
| Drop at the right edge | Latest interval is incomplete; end the timeframe slightly earlier |
| Total differs from the chart | Different resolution or fold aggregation |
| Colours never change | `linkTileColorToThreshold` off, null values, wrong order or unit |
| Tile shows an old query | Stale `metricExpressions`; open the tile in Data Explorer, run, save |
| Upload rejected with 400 | Read `error.constraintViolations[].path` and `.message`; check for `id` in a POST, missing `owner`, wrong enum |
| Upload rejected with 403 | Token scope or, for remote environment tiles, admin rights |
| Dashboard invisible to others | It is private; set sharing |
