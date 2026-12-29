// ui/app/pages/Status.test.tsx
import React from 'react';
import { fireEvent, screen } from '@testing-library/react';
import { useAppFunction } from '@dynatrace-sdk/react-hooks';
import { render } from '@dynatrace/strato-components-testing/vitest';
import { Status } from './Status';

vi.mock('@dynatrace-sdk/react-hooks', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@dynatrace-sdk/react-hooks')>()),
  useAppFunction: vi.fn(),
}));

const refetch = vi.fn(() => Promise.resolve());
const mockFunction = (result: object) =>
  vi.mocked(useAppFunction).mockReturnValue({ isLoading: false, error: undefined, refetch, ...result } as never);

describe('Status', () => {
  it('calls the function only on submit', () => {
    mockFunction({});
    render(<Status />);
    expect(vi.mocked(useAppFunction).mock.lastCall?.[1]).toMatchObject({ autoFetch: false });
    fireEvent.click(screen.getByRole('button', { name: 'Check status' }));
    expect(refetch).toHaveBeenCalledOnce();
  });

  it('shows a returned failure', () => {
    mockFunction({ data: { ok: false, code: 'not-configured', message: 'Not configured.' } });
    render(<Status />);
    expect(screen.getByText('Not configured.')).toBeInTheDocument();
  });

  it('shows a transport failure', () => {
    mockFunction({ error: new Error('Too many requests') });
    render(<Status />);
    expect(screen.getByText('Too many requests')).toBeInTheDocument();
  });
});
