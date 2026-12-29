// ui/app/pages/Logs.tsx
import React, { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { TimeframeSelector } from '@dynatrace/strato-components/filters';
import { SearchInput } from '@dynatrace/strato-components/forms';
import { Flex, TitleBar } from '@dynatrace/strato-components/layouts';
import { DataTable, type DataTableColumnDef } from '@dynatrace/strato-components/tables';
import { Paragraph } from '@dynatrace/strato-components/typography';
import { QueryBoundary } from '../components/QueryBoundary';
import { RequirePermissions } from '../components/RequirePermissions';
import { MAX_LOG_ROWS, errorLogsQuery } from '../data/queries';
import { type QueryTimeframe, useTimeframe } from '../data/useTimeframe';

const PERMISSIONS = ['storage:logs:read', 'storage:buckets:read'];

interface LogRow {
  timestamp: string;
  loglevel: string;
  source: string | null;
  content: string;
}

// Defined at module level: columns must keep their identity between renders.
const COLUMNS: DataTableColumnDef<LogRow>[] = [
  { id: 'timestamp', header: 'Timestamp', accessor: 'timestamp', columnType: 'datetime', width: 200 },
  { id: 'loglevel', header: 'Level', accessor: 'loglevel', width: 100 },
  { id: 'source', header: 'Source', accessor: 'source', width: 240 },
  { id: 'content', header: 'Content', accessor: 'content', columnType: 'log-content', width: '1fr' },
];

const LogTable = ({ search, query }: { search: string; query: QueryTimeframe }) => {
  const { data, error, isLoading, refetch } = useDql<LogRow>({
    query: errorLogsQuery(search),
    maxResultRecords: MAX_LOG_ROWS,
    ...query,
  });
  const rows = useMemo(() => data?.records ?? [], [data]);

  return (
    <QueryBoundary
      isLoading={isLoading}
      error={error}
      hasResult={data !== undefined}
      isEmpty={rows.length === 0}
      onRetry={() => void refetch()}
    >
      {rows.length === MAX_LOG_ROWS && (
        <Paragraph>Showing the latest {MAX_LOG_ROWS} errors. Narrow the timeframe or search to see the rest.</Paragraph>
      )}
      <DataTable data={rows} columns={COLUMNS} sortable resizable fullWidth>
        <DataTable.Pagination defaultPageSize={20} />
      </DataTable>
    </QueryBoundary>
  );
};

export const Logs = () => {
  const { value, query, setTimeframe } = useTimeframe();
  const [params, setParams] = useSearchParams();
  const applied = params.get('search') ?? '';
  // Edited separately from the applied value, so typing does not start a query per keystroke.
  const [draft, setDraft] = useState(applied);

  const apply = (event: React.SyntheticEvent) => {
    event.preventDefault();
    setParams((previous) => {
      const next = new URLSearchParams(previous);
      if (draft.trim()) next.set('search', draft.trim());
      else next.delete('search');
      return next;
    });
  };

  return (
    <>
      <TitleBar>
        <TitleBar.Title as="h1">Error logs</TitleBar.Title>
        <TitleBar.Suffix>
          <TimeframeSelector
            aria-label="Timeframe"
            value={value}
            onChange={(next) => next && setTimeframe({ from: next.from.value, to: next.to.value })}
          />
        </TitleBar.Suffix>
      </TitleBar>
      <RequirePermissions permissions={PERMISSIONS}>
        <Flex flexDirection="column" gap={16}>
          <form onSubmit={apply}>
            <Flex gap={8}>
              <SearchInput aria-label="Search log content" value={draft} onChange={(next) => setDraft(next ?? '')} />
              <Button type="submit" variant="emphasized">
                Search
              </Button>
            </Flex>
          </form>
          <LogTable search={applied} query={query} />
        </Flex>
      </RequirePermissions>
    </>
  );
};
