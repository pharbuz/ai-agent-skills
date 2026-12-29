// ui/app/data/service-status.types.ts
// Shared by the function and the UI, so both sides agree on the wire format.

export interface ServiceStatusInput {
  service: string;
}

export interface ServiceStatus {
  service: string;
  status: 'operational' | 'degraded' | 'down';
  updatedAt: string;
}

export type ServiceStatusErrorCode =
  | 'invalid-input'
  | 'not-configured'
  | 'unauthorized'
  | 'rate-limited'
  | 'timeout'
  | 'upstream-error';

/** Failures are returned, not thrown: a thrown error reaches the caller only as a generic HTTP 540. */
export type ServiceStatusResult =
  | { ok: true; data: ServiceStatus }
  | { ok: false; code: ServiceStatusErrorCode; message: string };
