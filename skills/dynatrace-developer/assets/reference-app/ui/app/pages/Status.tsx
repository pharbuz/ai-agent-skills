// ui/app/pages/Status.tsx
import React, { useState } from 'react';
import { useAppFunction } from '@dynatrace-sdk/react-hooks';
import { Button } from '@dynatrace/strato-components/buttons';
import { HealthIndicator, MessageContainer } from '@dynatrace/strato-components/content';
import { FormField, Label, TextInput } from '@dynatrace/strato-components/forms';
import { Flex, TitleBar } from '@dynatrace/strato-components/layouts';
import type { ServiceStatus, ServiceStatusResult } from '../data/service-status.types';

const HEALTH = { operational: 'ideal', degraded: 'warning', down: 'critical' } as const satisfies Record<
  ServiceStatus['status'],
  string
>;

export const Status = () => {
  const [service, setService] = useState('checkout');
  const { data, error, isLoading, refetch } = useAppFunction<ServiceStatusResult>(
    { name: 'service-status', data: { service: service.trim() } },
    { autoFetch: false, autoFetchOnUpdate: false },
  );
  // Transport failures (crash, 403, 429) arrive in `error`, expected ones in the result.
  const problem = error?.message ?? (data?.ok === false ? data.message : undefined);

  return (
    <>
      <TitleBar>
        <TitleBar.Title as="h1">Service status</TitleBar.Title>
      </TitleBar>
      <Flex flexDirection="column" gap={16}>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            refetch().catch(() => undefined); // rejects on failure; the hook also exposes it as `error`
          }}
        >
          <Flex gap={8} alignItems="flex-end">
            <FormField>
              <Label>Service name</Label>
              <TextInput value={service} onChange={(next) => setService(next ?? '')} required />
            </FormField>
            <Button type="submit" variant="emphasized" loading={isLoading}>
              Check status
            </Button>
          </Flex>
        </form>
        {!isLoading && problem && (
          <MessageContainer variant="critical">
            <MessageContainer.Title>The status couldn’t be loaded</MessageContainer.Title>
            <MessageContainer.Description>{problem}</MessageContainer.Description>
          </MessageContainer>
        )}
        {!isLoading && !problem && data?.ok && (
          <HealthIndicator status={HEALTH[data.data.status]}>
            {`${data.data.service}: ${data.data.status}`}
          </HealthIndicator>
        )}
      </Flex>
    </>
  );
};
