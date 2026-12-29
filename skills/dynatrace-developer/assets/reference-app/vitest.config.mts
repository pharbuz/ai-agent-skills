// vitest.config.mts
import react from '@vitejs/plugin-react';
import { stratoVitestPreset } from '@dynatrace/strato-components-testing/vitest/preset';
import { defineConfig, mergeConfig } from 'vitest/config';

export default mergeConfig(
  stratoVitestPreset,
  defineConfig({
    plugins: [react()],
    test: {
      globals: true,
      environment: 'jsdom',
      // Without inlining, Node loads the SDKs as CommonJS and named imports fail.
      server: { deps: { inline: [/@dynatrace-sdk\//, /@dynatrace\/strato/] } },
      include: ['ui/**/*.test.{ts,tsx}'],
      setupFiles: [
        '@dynatrace/strato-components-testing/vitest/setup',
        '@dynatrace-sdk/app-environment/testing',
        '@dynatrace-sdk/navigation/testing',
        '@dynatrace-sdk/user-preferences/testing',
        './vitest.setup.ts',
      ],
    },
  }),
);
