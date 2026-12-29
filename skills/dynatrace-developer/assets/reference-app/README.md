# Reference app: Error Explorer

Overlay for a freshly scaffolded app. It adds only what differs from the `dt-app create` template.

| File | Shows |
| --- | --- |
| `app.config.json` | App metadata and least-privilege scopes, each with a reason |
| `ui/app/App.tsx`, `components/Header.tsx` | `PageLayout`, routing, lazy routes, navigation that keeps the timeframe |
| `ui/app/data/useTimeframe.ts` | Timeframe in the URL, converted to stable absolute timestamps |
| `ui/app/data/queries.ts` | DQL constants and safe embedding of user input |
| `ui/app/pages/Overview.tsx` | Dashboard: `useDql`, `SingleValue`, `TimeseriesChart`, `CategoricalBarChart` |
| `ui/app/pages/Logs.tsx` | Search form and paginated `DataTable` |
| `ui/app/pages/Status.tsx` | Calling an app function on demand |
| `ui/app/components/QueryBoundary.tsx`, `data/errors.ts` | Loading, error, missing-permission, cancelled, and empty states |
| `ui/app/components/RequirePermissions.tsx` | Missing-permission state |
| `api/service-status.function.ts` | Validated input, secret from app settings, timeout, error mapping |
| `settings/schemas/service-connection.schema.json` | Admin-editable connection with a `secret` property |
| `*.test.ts(x)`, `vitest.config.mts`, `api/jest.config.js` | UI tests (Vitest) and function tests (Jest in the Dynatrace runtime environment) |

## Set up

```bash
npx dt-app create error-explorer --non-interactive --environment-url https://abc12345.apps.dynatrace.com
cd error-explorer
cp -R <skill>/assets/reference-app/. .
rm README.md ui/app/pages/Home.tsx ui/app/pages/Data.tsx ui/app/components/Card.tsx
npm install @dynatrace-sdk/client-app-settings-v2 @dynatrace-sdk/units
npm install --save-dev vitest jsdom @vitejs/plugin-react@5 @dynatrace/strato-components-testing \
  @testing-library/dom @testing-library/jest-dom @testing-library/react @testing-library/user-event \
  jest@29 ts-jest@29 @types/jest@29
```

In `eslint.config.mjs`, add `"**/vitest.*config.*ts"` and `"**/vitest.setup.ts"` to `globalIgnores`.

## Verify

```bash
npx tsc --noEmit -p ui && npx tsc --noEmit -p api
npm run lint
npx vitest run
npx jest --config=api/jest.config.js
npm run build
```

All five succeed without a Dynatrace environment. `npm run start` and `npm run deploy` need one, plus a login.

## Before the Service status page works

1. Deploy the app. In the Settings app, open the generated form of the "Service connection" schema and enter the base URL and token of your service. This needs `app-settings:objects:write`.
2. Add the host to Settings > General > Environment management > External requests.

The status service (`GET /v1/status/{service}`) is a placeholder; adapt the path and `isServiceStatus` to your API.
