# Dashboard design

Everything here is **[Advice]** unless labelled.

- [From goal to tiles](#from-goal-to-tiles)
- [Visualization by question](#visualization-by-question)
- [Layout](#layout)
- [Titles, units, thresholds](#titles-units-thresholds)
- [Patterns](#patterns)
- [Portability](#portability)

## From goal to tiles

1. **Audience and decision.** What will the reader do after looking? If
   nothing, drop the tile.
2. **Questions.** Two to five, most urgent first.
3. **Indicator.** For services: response time, throughput, failure rate,
   saturation. For infrastructure: utilization, saturation, errors, availability.
4. **Dimension.** Merge for status (`splitBy()`), split for diagnosis.
5. **Visualization.** From the table below.

Example: "Is checkout healthy?" becomes failure rate, p90 response time, and
throughput as merged values; "who is responsible?" becomes the same three
split by service in top lists.

## Visualization by question

| Question | Type | Avoid |
|---|---|---|
| How is it now, one number? | `SINGLE_VALUE` with trend | Without a unit or reference |
| How did it change? | `GRAPH_CHART`, line | More than about 10 series |
| How many events per interval? | `GRAPH_CHART`, column | Lines, which suggest values between buckets |
| How is a total composed over time? | `STACKED_AREA`, `STACKED_COLUMN` | Percentages or averages; stacking them is meaningless |
| Which are worst? | `TOP_LIST` | Unsorted or unlimited lists |
| Which of many are unhealthy? | `HONEYCOMB` with thresholds | Fewer than about 10 entities |
| Several measures per entity? | `TABLE` | As the first thing on the page |
| Share of a whole, few parts? | `PIE_CHART` | More than 5 slices, or comparison over time |
| How is latency distributed? | `HISTOGRAM`, `HEATMAP` | Metrics without histogram data **[Varies]** |

Product rules that affect the choice **[Doc]**: stacked charts need one unit;
pie charts take one metric and ignore thresholds; a single value merges all
dimensions.

**Averages hide outliers.** Show median and p90 together for response time.
Use max, not average, for disk fullness.

**Two units, one chart** only when their relationship is the message, such as
requests and errors. Put them on separate axes and name both.

## Layout

- Status at the top left, trends below, breakdown last. The order follows the
  reader: is it broken, since when, where.
- Use a `HEADER` per section, phrased as a question or a plain noun.
- Align edges: equal heights in a row, equal widths in a column.
- Aim for a width of about 1200–1900 px. Wider dashboards scroll sideways on
  common screens. Wallboards may differ; ask for the resolution.
- Aim for at most 20–30 tiles. This is not a product limit. Split by audience
  or level (overview, then detail) and connect with Markdown links.
- Use one tile split by entity instead of the same tile copied per entity.

Standard 1216 px frame (32 grid units): four 304 px tiles, or two 608 px charts.

## Titles, units, thresholds

- Title = measure, qualifier, scope if it differs: `Response time (p90)`. The
  title must be true: a chart of averages must not say "max".
- Set `unitTransform` deliberately. Microseconds are hard to read.
- Green, yellow, red mean status only. Do not use them for ordinary series.
- Do not rely on colour alone; show the value or label too.
- Use thresholds only where someone would act. Derive them from an SLO, a
  capacity limit, or a baseline. Otherwise leave `thresholds` empty.
- Label invented values as examples and ask the owner to confirm.
- A colour is not an alert. If the user says "warn me", mention that notification
  needs a metric event, configured outside the dashboard.
- With no thresholds, set `linkTileColorToThreshold` to `false`.

| Case | Order | Example |
|---|---|---|
| High is bad: failure rate, CPU, disk | ascending | 0, 80, 95 |
| Low is bad: availability, success rate, free disk space | descending | 99.9, 99, 0 |
| One limit only, high is bad | omit the third `value` | 0, 100, none |

**Missing data** can mean healthy, idle, or broken monitoring. Fill error
counts with `default(0)`. Never fill availability, CPU, or response time.

## Patterns

**Service health** ([template](../assets/service-health-dashboard.json)).
Problems and service health, then failure rate, p90, throughput; trends; top
lists by service. Failure rate is a ratio of totals.

**Infrastructure** ([template](../assets/infrastructure-dashboard.json)).
Host health and problems; honeycombs for CPU and memory; trends for the ten
busiest hosts; fullest disks by host and disk; summary table.

**SLO or executive.** One SLO tile per objective, a short Markdown legend, a
trend per objective, links to detail dashboards. No diagnostics.

**Kubernetes workloads.** Restarts and OOM kills first, then CPU and memory
usage against limits, then pod counts. Offer a `KUBERNETES_CLUSTER` dynamic
filter.

**Root cause support.** Place related signals next to each other with the same
timeframe, order top lists by impact, and link to entity pages, the problem
list, and runbooks. A dashboard shows correlation; leave the cause to the
problem analysis.

## Portability

- Scope by management zone or tag, not by entity ID.
- Keep environment-specific values few and at the top: owner, zone, SLO IDs.
- Use relative links in Markdown.
- State purpose, scope, and owner in one short Markdown tile.
- Tag the dashboard so it can be found.
