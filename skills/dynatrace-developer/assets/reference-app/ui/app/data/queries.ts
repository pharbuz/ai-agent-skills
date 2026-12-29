// ui/app/data/queries.ts
import { escapeDqlStringLiteral } from '@dynatrace/strato-components/filters';

/** Upper bound for table rows; `useDql` receives the same value as `maxResultRecords`. */
export const MAX_LOG_ROWS = 1000;

const ERRORS = 'fetch logs\n| filter loglevel == "ERROR"';

export const errorsOverTimeQuery = `${ERRORS}
| makeTimeseries errors = count(default: 0), by: { loglevel }`;

export const errorsBySourceQuery = `${ERRORS}
| summarize errors = count(), by: { source = coalesce(log.source, "unknown") }
| sort errors desc
| limit 10`;

/** User input only ever enters a query as an escaped string literal. */
export function errorLogsQuery(search: string): string {
  const term = search.trim();
  const filter = term
    ? `\n| filter contains(content, ${escapeDqlStringLiteral(term)}, caseSensitive: false)`
    : '';
  return `${ERRORS}${filter}
| fields timestamp, loglevel, source = log.source, content
| sort timestamp desc
| limit ${MAX_LOG_ROWS}`;
}

/** DQL `long` values arrive as strings; everything else that is countable arrives as a number. */
export function toNumber(value: unknown): number {
  const number = Number(value);
  return Number.isFinite(number) ? number : 0;
}
