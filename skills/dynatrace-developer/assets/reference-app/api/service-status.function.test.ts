// api/service-status.function.test.ts
import { appSettingsObjectsClient } from '@dynatrace-sdk/client-app-settings-v2';
import serviceStatus from './service-status.function';

const fetchMock = jest.fn();
globalThis.fetch = fetchMock;

const settings = jest.spyOn(appSettingsObjectsClient, 'getEffectiveAppSettingsValues');
const configure = (value?: object) =>
  settings.mockResolvedValue({ totalCount: 1, pageSize: 1, items: value ? [{ value }] : [] } as never);
const respond = (status: number, body: unknown = {}) =>
  fetchMock.mockResolvedValue({ ok: status < 400, status, json: () => Promise.resolve(body) });

const TOKEN = 'test-token';
const valid = { service: 'checkout', status: 'operational', updatedAt: '2026-01-01T00:00:00Z' };

beforeEach(() => {
  jest.resetAllMocks();
  jest.spyOn(console, 'error').mockImplementation(() => undefined);
  configure({ url: 'https://status.example.com', token: TOKEN });
});

describe('service-status', () => {
  it('returns only the validated fields', async () => {
    respond(200, { ...valid, internal: 'dropped' });
    await expect(serviceStatus({ service: 'checkout' })).resolves.toEqual({ ok: true, data: valid });
    expect(fetchMock.mock.calls[0][0]).toBe('https://status.example.com/v1/status/checkout');
  });

  it.each([undefined, {}, { service: '../admin' }, { service: 'A'.repeat(100) }])('rejects input %j', async (input) => {
    await expect(serviceStatus(input)).resolves.toMatchObject({ ok: false, code: 'invalid-input' });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('reports a missing connection', async () => {
    configure();
    await expect(serviceStatus({ service: 'checkout' })).resolves.toMatchObject({ code: 'not-configured' });
  });

  it.each([
    [401, 'unauthorized'],
    [429, 'rate-limited'],
    [500, 'upstream-error'],
  ])('maps HTTP %i to %s', async (status, code) => {
    respond(status);
    await expect(serviceStatus({ service: 'checkout' })).resolves.toMatchObject({ ok: false, code });
  });

  it('never returns the token', async () => {
    fetchMock.mockRejectedValue(new Error(`connect failed with ${TOKEN}`));
    const result = await serviceStatus({ service: 'checkout' });
    expect(result).toMatchObject({ code: 'upstream-error' });
    expect(JSON.stringify(result)).not.toContain(TOKEN);
  });
});
