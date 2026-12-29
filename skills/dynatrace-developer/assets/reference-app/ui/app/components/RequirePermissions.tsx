// ui/app/components/RequirePermissions.tsx
import React, { type ReactNode } from 'react';
import { EmptyState, SkeletonText } from '@dynatrace/strato-components/content';
import { usePermissions } from '@dynatrace/strato-components/core';

interface RequirePermissionsProps {
  /** Pass a constant defined outside the component. */
  permissions: string[];
  children: ReactNode;
}

/**
 * Explains missing user permissions instead of letting requests fail with 403.
 * This is a UX aid, not a security boundary: the platform enforces permissions.
 */
export const RequirePermissions = ({ permissions, children }: RequirePermissionsProps) => {
  const { isLoading, details } = usePermissions(permissions);
  if (isLoading) return <SkeletonText lines={3} />;
  // Block only on a definite "false". If the check fails or depends on a condition, the request decides.
  const missingPermissions = details.filter((d) => d.granted === 'false').map((d) => d.permission);
  if (missingPermissions.length === 0) return <>{children}</>;
  return <EmptyState preset={{ reason: 'no-permission', missingPermissions }} />;
};
