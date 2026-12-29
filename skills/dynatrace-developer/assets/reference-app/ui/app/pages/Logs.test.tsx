// ui/app/pages/Logs.test.tsx
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useDql } from '@dynatrace-sdk/react-hooks';
import { usePermissions } from '@dynatrace/strato-components/core';
import { render } from '@dynatrace/strato-components-testing/vitest';
import { Logs } from './Logs';

vi.mock('@dynatrace-sdk/react-hooks', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@dynatrace-sdk/react-hooks')>()),
  useDql: vi.fn(),
}));
vi.mock('@dynatrace/strato-components/core', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@dynatrace/strato-components/core')>()),
  usePermissions: vi.fn(),
}));

const refetch = vi.fn();
const mockQuery = (result: object) =>
  vi.mocked(useDql).mockReturnValue({ isLoading: false, error: null, refetch, ...result } as never);

const renderPage = (url = '/logs') =>
  render(
    <MemoryRouter initialEntries={[url]}>
      <Logs />
    </MemoryRouter>,
  );

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(usePermissions).mockReturnValue({ isAllowed: true, isLoading: false, details: [] });
});

describe('Logs', () => {
  it('shows a loading indicator', () => {
    mockQuery({ isLoading: true });
    renderPage();
    expect(screen.getByLabelText('Loading data')).toBeInTheDocument();
  });

  it('shows the error and retries', async () => {
    mockQuery({ error: new Error('Query timed out') });
    renderPage();
    expect(screen.getByText('Check your connection and try again.')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(refetch).toHaveBeenCalledOnce();
  });

  it('does not report a cancelled query as empty', () => {
    mockQuery({});
    renderPage();
    expect(screen.getByText('The query was stopped before it finished.')).toBeInTheDocument();
  });

  it('shows the empty state', () => {
    mockQuery({ data: { records: [] } });
    renderPage();
    expect(screen.getByText('No errors found')).toBeInTheDocument();
  });

  it('names the missing permission and does not query', () => {
    vi.mocked(usePermissions).mockReturnValue({
      isAllowed: false,
      isLoading: false,
      details: [{ permission: 'storage:logs:read', granted: 'false' }],
    });
    renderPage();
    expect(screen.getByText(/storage:logs:read/)).toBeInTheDocument();
    expect(useDql).not.toHaveBeenCalled();
  });

  it('queries for the search term only after it is submitted', async () => {
    mockQuery({ data: { records: [] } });
    renderPage();
    await userEvent.type(screen.getByRole('searchbox'), 'timeout');
    expect(JSON.stringify(vi.mocked(useDql).mock.lastCall)).not.toContain('timeout');
    await userEvent.click(screen.getByRole('button', { name: 'Search' }));
    expect(JSON.stringify(vi.mocked(useDql).mock.lastCall)).toContain('timeout');
  });

  it('keeps the query stable between renders', () => {
    mockQuery({ data: { records: [] } });
    const view = renderPage('/logs?from=now()-30m&to=now()');
    const first = vi.mocked(useDql).mock.lastCall?.[0];
    view.rerender(
      <MemoryRouter initialEntries={['/logs?from=now()-30m&to=now()']}>
        <Logs />
      </MemoryRouter>,
    );
    expect(vi.mocked(useDql).mock.lastCall?.[0]).toEqual(first);
  });
});
