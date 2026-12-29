// ui/app/components/QueryBoundary.tsx
import React, { type ReactNode } from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { EmptyState, ProgressCircle } from '@dynatrace/strato-components/content';
import { Flex } from '@dynatrace/strato-components/layouts';
import { describeError, getMissingPermissions } from '../data/errors';

interface QueryBoundaryProps {
  isLoading: boolean;
  error: Error | null | undefined;
  /** False while there is no result, for example after the hidden browser tab cancelled the query. */
  hasResult: boolean;
  isEmpty: boolean;
  onRetry: () => void;
  children: ReactNode;
}

/** One place for the loading, error, and empty state of a query-backed section. */
export const QueryBoundary = ({ isLoading, error, hasResult, isEmpty, onRetry, children }: QueryBoundaryProps) => {
  if (isLoading) {
    return (
      <Flex justifyContent="center" padding={32}>
        <ProgressCircle aria-label="Loading data" />
      </Flex>
    );
  }
  const missingPermissions = getMissingPermissions(error);
  if (missingPermissions.length > 0) {
    return <EmptyState preset={{ reason: 'no-permission', missingPermissions }} />;
  }
  if (error || !hasResult) {
    return (
      <EmptyState preset={{ reason: 'something-wrong', context: 'query' }}>
        <EmptyState.Title>The data couldn’t be loaded</EmptyState.Title>
        <EmptyState.Details>{error ? describeError(error) : 'The query was stopped before it finished.'}</EmptyState.Details>
        <EmptyState.Actions>
          <Button variant="emphasized" onClick={onRetry}>
            Try again
          </Button>
        </EmptyState.Actions>
      </EmptyState>
    );
  }
  if (isEmpty) {
    return (
      <EmptyState preset={{ reason: 'no-result', context: 'query' }}>
        <EmptyState.Title>No errors found</EmptyState.Title>
        <EmptyState.Details>Select a longer timeframe or change the search term.</EmptyState.Details>
      </EmptyState>
    );
  }
  return <>{children}</>;
};
