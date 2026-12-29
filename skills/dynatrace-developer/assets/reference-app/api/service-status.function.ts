// api/service-status.function.ts
import { appSettingsObjectsClient } from '@dynatrace-sdk/client-app-settings-v2';
import type {
  ServiceStatus,
  ServiceStatusErrorCode,
  ServiceStatusResult,
} from '../ui/app/data/service-status.types';

const SCHEMA_ID = 'service-connection';
/** Well below the 120 s limit for function execution. */
const TIMEOUT_MS = 10_000;
const SERVICE_NAME = /^[a-z0-9][a-z0-9-]{0,62}$/;

const fail = (code: ServiceStatusErrorCode, message: string): ServiceStatusResult => ({
  ok: false,
  code,
  message,
});

function parseInput(payload: unknown): string | undefined {
  const service = (payload as { service?: unknown } | undefined)?.service;
  return typeof service === 'string' && SERVICE_NAME.test(service) ? service : undefined;
}

async function readConnection(): Promise<{ url: string; token: string } | undefined> {
  const { items } = await appSettingsObjectsClient.getEffectiveAppSettingsValues({
    schemaId: SCHEMA_ID,
    addFields: 'value',
  });
  const value = items[0]?.value as { url?: string; token?: string } | undefined;
  return value?.url && value.token ? { url: value.url, token: value.token } : undefined;
}

function isServiceStatus(body: unknown): body is ServiceStatus {
  const candidate = body as Partial<ServiceStatus> | null;
  return (
    typeof candidate?.service === 'string' &&
    typeof candidate.updatedAt === 'string' &&
    ['operational', 'degraded', 'down'].includes(candidate.status ?? '')
  );
}

export default async function serviceStatus(payload: unknown): Promise<ServiceStatusResult> {
  const service = parseInput(payload);
  if (!service) return fail('invalid-input', 'Enter a service name such as "checkout".');

  const connection = await readConnection();
  if (!connection) return fail('not-configured', 'The status service connection is not configured.');

  try {
    const response = await fetch(`${connection.url}/v1/status/${encodeURIComponent(service)}`, {
      headers: { Accept: 'application/json', Authorization: `Bearer ${connection.token}` },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (response.status === 401 || response.status === 403) {
      return fail('unauthorized', 'The status service rejected the configured token.');
    }
    if (response.status === 429) return fail('rate-limited', 'The status service is rate limiting requests.');
    if (!response.ok) return fail('upstream-error', `The status service answered with HTTP ${response.status}.`);

    const body: unknown = await response.json();
    return isServiceStatus(body)
      ? { ok: true, data: { service: body.service, status: body.status, updatedAt: body.updatedAt } }
      : fail('upstream-error', 'The status service returned an unexpected response.');
  } catch (error) {
    // Log the kind of failure only: messages and URLs can contain sensitive values.
    console.error('service-status request failed', error instanceof Error ? error.name : 'unknown');
    return error instanceof Error && error.name === 'TimeoutError'
      ? fail('timeout', 'The status service did not answer in time.')
      : fail('upstream-error', 'The status service cannot be reached. Check the External requests allowlist.');
  }
}
