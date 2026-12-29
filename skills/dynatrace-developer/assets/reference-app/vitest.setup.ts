// vitest.setup.ts
import '@testing-library/jest-dom/vitest';
import { beforeAll } from 'vitest';
import { clearPointerEventMock, registerCssExternalizationHook } from '@dynatrace/strato-components-testing/vitest';

await registerCssExternalizationHook();

(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;

beforeAll(() => {
  // Strato's setup replaces PointerEvent with a class that jsdom does not treat as a click, so forms would never submit.
  clearPointerEventMock();
  // Strato's `window.screen` mock has no event methods, which forms loaded through React.lazy() need.
  Object.assign(window.screen.orientation, {
    addEventListener: () => undefined,
    removeEventListener: () => undefined,
  });
});
