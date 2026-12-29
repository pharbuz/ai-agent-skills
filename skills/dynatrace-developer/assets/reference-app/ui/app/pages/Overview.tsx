// ui/app/pages/Overview.tsx
import React, { useMemo } from 'react';
import { useDql } from '@dynatrace-sdk/react-hooks';
import {
  CategoricalBarChart,
  SingleValue,
  TimeseriesChart,
  convertToTimeseries,
} from '@dynatrace/strato-components/charts';
import { TimeframeSelector } from '@dynatrace/strato-components/filters';
import { Flex, Surface, TitleBar } from '@dynatrace/strato-components/layouts';
import { Heading } from '@dynatrace/strato-components/typography';
import { QueryBoundary } from '../components/QueryBoundary';
import { RequirePermissions } from '../components/RequirePermissions';
import { errorsBySourceQuery, errorsOverTimeQuery, toNumber } from '../data/queries';
import { type QueryTimeframe, useTimeframe } from '../data/useTimeframe';

const PERMISSIONS = ['storage:logs:read', 'storage:buckets:read'];

const Charts = ({ query }: { query: QueryTimeframe }) => {
  const overTime = useDql({ query: errorsOverTimeQuery, ...query });
  const bySource = useDql<{ source: string; errors: string }>({ query: errorsBySourceQuery, ...query });

  const series = useMemo(
    () => (overTime.data ? convertToTimeseries(overTime.data.records, overTime.data.types) : []),
    [overTime.data],
  );
  const total = useMemo(
    () => series.flatMap((s) => s.datapoints).reduce((sum, point) => sum + toNumber(point.value), 0),
    [series],
  );
  const bars = useMemo(
    () => (bySource.data?.records ?? []).map((r) => ({ category: r.source, value: toNumber(r.errors) })),
    [bySource.data],
  );

  return (
    <Flex flexDirection="column" gap={16}>
      <Surface>
        <QueryBoundary
          isLoading={overTime.isLoading}
          error={overTime.error}
          hasResult={overTime.data !== undefined}
          isEmpty={series.length === 0}
          onRetry={() => void overTime.refetch()}
        >
          <SingleValue data={total} label="Errors" height={100} />
          <Heading level={3}>Errors over time</Heading>
          <TimeseriesChart data={series} variant="bar" height={260} />
        </QueryBoundary>
      </Surface>
      <Surface>
        <Heading level={3}>Top 10 log sources</Heading>
        <QueryBoundary
          isLoading={bySource.isLoading}
          error={bySource.error}
          hasResult={bySource.data !== undefined}
          isEmpty={bars.length === 0}
          onRetry={() => void bySource.refetch()}
        >
          <CategoricalBarChart data={bars} layout="horizontal" height={320} />
        </QueryBoundary>
      </Surface>
    </Flex>
  );
};

export const Overview = () => {
  const { value, query, setTimeframe } = useTimeframe();
  return (
    <>
      <TitleBar>
        <TitleBar.Title as="h1">Errors</TitleBar.Title>
        <TitleBar.Suffix>
          <TimeframeSelector
            aria-label="Timeframe"
            value={value}
            onChange={(next) => next && setTimeframe({ from: next.from.value, to: next.to.value })}
          />
        </TitleBar.Suffix>
      </TitleBar>
      <RequirePermissions permissions={PERMISSIONS}>
        <Charts query={query} />
      </RequirePermissions>
    </>
  );
};
