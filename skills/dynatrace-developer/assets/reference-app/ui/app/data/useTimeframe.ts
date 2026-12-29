// ui/app/data/useTimeframe.ts
import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { parseTimeAsTimeValue } from '@dynatrace-sdk/units';

const DEFAULTS = { from: 'now()-2h', to: 'now()' };

export type QueryTimeframe = ReturnType<typeof useTimeframe>['query'];

/**
 * Call this once per page and pass `query` down: every call resolves `now()` for itself.
 *
 * Timeframe stored in the URL, so views can be shared and survive navigation.
 * `query` holds absolute ISO timestamps for `useDql`. They are computed once per
 * selection: recomputing `now()` on every render would start a new query each time.
 * For a live view, recompute them on an interval or with a Refresh button.
 */
export function useTimeframe() {
  const [params, setParams] = useSearchParams();
  const from = params.get('from') ?? DEFAULTS.from;
  const to = params.get('to') ?? DEFAULTS.to;

  return useMemo(() => {
    const parsed = { from: parseTimeAsTimeValue(from), to: parseTimeAsTimeValue(to) };
    // ISO timestamps in UTC compare correctly as strings.
    const valid =
      parsed.from && parsed.to && parsed.from.absoluteDate < parsed.to.absoluteDate ? parsed : undefined;
    const start = valid?.from ?? parseTimeAsTimeValue(DEFAULTS.from);
    const end = valid?.to ?? parseTimeAsTimeValue(DEFAULTS.to);
    return {
      value: valid ? { from, to } : DEFAULTS,
      query: {
        defaultTimeframeStart: start?.absoluteDate,
        defaultTimeframeEnd: end?.absoluteDate,
      },
      setTimeframe: (next: { from: string; to: string }) =>
        setParams((previous) => {
          const updated = new URLSearchParams(previous);
          updated.set('from', next.from);
          updated.set('to', next.to);
          return updated;
        }),
    };
  }, [from, to, setParams]);
}
