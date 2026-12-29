// ui/app/data/errors.ts
import { isClientRequestError, isErrorEnvelopeError, isInsufficientPermission } from '@dynatrace-sdk/client-query';

/** Scopes and permissions that a 403 response names. Empty for other errors. */
export function getMissingPermissions(error: unknown): string[] {
  if (!isInsufficientPermission(error)) return [];
  const details = error.body.error.details;
  return [...new Set([...(details?.missingScopes ?? []), ...(details?.missingPermissions ?? [])])];
}

/** `error.message` of the SDK is generic. The useful text is in the error envelope. */
export function describeError(error: unknown): string {
  if (isErrorEnvelopeError(error)) return error.body.error.message;
  if (isClientRequestError(error)) return 'The service reported a problem. Try again later.';
  return 'Check your connection and try again.';
}
