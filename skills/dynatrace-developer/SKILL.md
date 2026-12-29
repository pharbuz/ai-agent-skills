---
name: dynatrace-developer
description: >-
  Build, review, debug, test, migrate, and deploy Dynatrace Apps (AppEngine) end
  to end: dt-app CLI, app.config, React frontend with the Strato design system,
  Grail/DQL data access, app functions, external REST integrations, scopes and
  permissions, intents, workflow actions, app settings and state. Use this
  WHENEVER the user works on a Dynatrace app, mentions "Dynatrace app",
  "AppEngine", "App Toolkit", "dt-app", "Strato", `app.config.json`, or
  `*.apps.dynatrace.com`, imports from `@dynatrace/*` or `@dynatrace-sdk/*`,
  names a Strato component (DataTable, TimeseriesChart, FilterField, PageLayout,
  Select, Modal), design token, icon, or hook (useDql, useAppFunction), asks how
  to show DQL results in a UI, or hits a dt-app, SDK, or missing-scope error -
  even if they only paste the code or the error. Also covers the Dynatrace VS
  Code extension for Extensions 2.0. Not for standalone DQL questions, Python
  extensions, or calling Dynatrace APIs from outside an app.
---

# Dynatrace app development

A Dynatrace app is a React and TypeScript frontend plus optional serverless
TypeScript functions, deployed with the `dt-app` CLI to a Dynatrace environment
and running there with the signed-in user's permissions. This skill holds what is
needed to build one without opening the documentation: decisions, limits,
signatures, and a tested example app.

## Start here

1. **Look at the project first.** Read `app.config.json` (or `.ts`), `package.json`,
   and `ui/app/App.tsx`. The installed versions decide which APIs exist.
2. **Pick the references** from the index below. Read only those that match the
   task, usually two to four. Do not load the whole folder.
3. **Look up exact names** in `references/strato-api/` (props of every component)
   and `references/sdk-api/` (methods and scopes of every SDK package) instead of
   recalling them. Strato 3 and dt-app 1 differ a lot from older examples online.
4. **Verify** with the [completion checklist](#completion-checklist) before
   reporting that the work is done.

When sources disagree, trust them in this order: type declarations in the project's
`node_modules`, this skill, then memory. The skill describes the versions in
[Versions](#versions); an older project can lack newer APIs, and `grep` in the
`.d.ts` file settles it.

## Essential model

| Part | Location | Runs | Use for |
| --- | --- | --- | --- |
| Frontend | `ui/` | Browser, sandboxed iframe in AppShell | UI, DQL queries, platform SDK calls |
| App functions | `api/*.function.ts` | Dynatrace JavaScript runtime (not Node.js) | External APIs, secrets, heavier logic |
| Workflow actions | `actions/` | Widget in browser, function in runtime | Steps in Dynatrace Workflows |
| Settings | `settings/schemas/` | Platform | Admin configuration and secrets |
| Configuration | `app.config.json` | Build and deploy | ID, version, scopes, intents, CSP |

Facts that shape almost every design:

- **Permissions intersect.** A call works only if the scope is in `app.config` **and**
  the current user has the permission. The app never has more rights than the user.
- **The browser cannot call external hosts** in the normal setup. Go through an app
  function, and an admin must add the host to the environment's outbound allowlist.
- **App functions are small and short:** 120 s, 256 MB memory, 5 MB request and
  response. No WebSockets, no binary responses, no calls to another app's functions,
  only a subset of Node.js modules.
- **A thrown error in a function reaches the UI as a generic HTTP 540.** Return
  expected failures as typed data.
- **Reading Grail needs two kinds of scope:** the table (`storage:logs:read`) and the
  buckets (`storage:buckets:read`).
- **Query results can be incomplete** without an error, because of record, byte, and
  scan limits. Set limits on purpose and tell the user when data is cut off.

## Decision guide

| Question | Answer |
| --- | --- |
| Query Grail from the UI | `useDql` from `@dynatrace-sdk/react-hooks`. Not `useDqlQuery` (deprecated), not an app function |
| Query Grail in a function | `queryExecutionClient` from `@dynatrace-sdk/client-query`; poll until finished |
| Call an external API | App function with a timeout; secret in an app setting or the credential vault |
| Call your own function | `useAppFunction` for loads, `functions.call` for actions, both typed |
| Store per-user UI state | User app state; shared small state in app state |
| Store user-created content | Document service |
| Store admin configuration | App settings schema; `secret` type for tokens |
| Keep filters and timeframe | URL search parameters, so views can be shared and reloaded |
| Open another app with context | Intent (`IntentButton`, `sendIntent`), not a hand-built URL |
| Run on a schedule | Dynatrace Workflow that calls the function; apps have no scheduler |
| Interactive table / static small table | `DataTable` / `SimpleTable` |
| Values over time / by category / one number | `TimeseriesChart` / `CategoricalBarChart` / `SingleValue` |
| Import path for Strato | Category subpath, such as `@dynatrace/strato-components/tables` |
| `@dynatrace/strato-components-preview` | Deprecated; it only re-exports the stable package. Drop `-preview` from imports |

## Reference index

### Plan and set up

| Read | When |
| --- | --- |
| [platform-architecture](references/platform-architecture.md) | Designing an app; deciding where code runs and which limits apply |
| [app-toolkit](references/app-toolkit.md) | Creating a project, `dt-app` commands, dev server, every `app.config` key |
| [ai-assisted-development](references/ai-assisted-development.md) | Setting up the Dynatrace MCP servers and project instruction files (optional) |

### Frontend

| Read | When |
| --- | --- |
| [strato-foundations](references/strato-foundations.md) | Packages, `AppRoot`, tokens, theming, typography, icons, accessibility |
| [layout-and-navigation](references/layout-and-navigation.md) | `PageLayout`, header, routing, tabs, URL state, shortcuts, mobile |
| [tables](references/tables.md) | `DataTable`, `SimpleTable`, column types, selection, row actions |
| [charts](references/charts.md) | Choosing and configuring charts, units, thresholds, colors |
| [filters](references/filters.md) | `FilterField`, `FilterBar`, timeframe and segment selectors, filter to DQL |
| [forms](references/forms.md) | Input controls, validation, complete form, server errors |
| [content-and-overlays](references/content-and-overlays.md) | Buttons, empty states, messages, toasts, modals, sheets, menus, editors |
| [geo-maps](references/geo-maps.md) | Maps with `@dynatrace/strato-geo` |
| [ux-standards](references/ux-standards.md) | Reviewing an app against the Dynatrace Experience Standards; UI text |

### Data, backend, and platform

| Read | When |
| --- | --- |
| [dql-in-apps](references/dql-in-apps.md) | `useDql`, query client, result shapes, limits, errors, common queries |
| [app-functions](references/app-functions.md) | Writing, calling, limiting, and debugging functions |
| [external-integrations](references/external-integrations.md) | External REST APIs, allowlist, credentials, retries, EdgeConnect |
| [permissions-and-security](references/permissions-and-security.md) | Scopes, permission checks, CSP, secrets, untrusted input, privacy |
| [storage-and-state](references/storage-and-state.md) | App state, documents, settings, lookup tables, ingest |
| [platform-services](references/platform-services.md) | Choosing an SDK package; auth, paging, locking, notifications, units |
| [intents](references/intents.md) | Data exchange between apps |
| [workflow-actions](references/workflow-actions.md) | Custom workflow actions and the automation client |
| [extensions](references/extensions.md) | Extensions 2.0 with the Dynatrace VS Code extension |

### Quality and delivery

| Read | When |
| --- | --- |
| [testing](references/testing.md) | Unit, function, action, and end-to-end tests with mocks |
| [troubleshooting](references/troubleshooting.md) | Any error, failed build or deploy, missing data, blank app |
| [performance](references/performance.md) | Slow start, slow queries, large bundles, unnecessary renders |
| [deploy-and-release](references/deploy-and-release.md) | Build, dry run, versions, signing, CI/CD, release checklist |
| [migration](references/migration.md) | Upgrades, deprecated and removed APIs with replacements |

### Generated API lookup

| Read | When |
| --- | --- |
| `references/strato-api/<Component>.md` | Props of one component, for example [DataTable](references/strato-api/DataTable.md) |
| `references/strato-api/<category>-functions.md` | Hooks and helpers of a category, for example [filters](references/strato-api/filters-functions.md) |
| [strato-api/README](references/strato-api/README.md) | Finding which component or helper exists, and its import path |
| [strato-api/icons](references/strato-api/icons.md), [design-tokens](references/strato-api/design-tokens.md) | Exact icon and token names; `grep` them |
| `references/sdk-api/<package>.md` | Methods, parameters, and scopes, for example [client-query](references/sdk-api/client-query.md) |
| [sdk-api/README](references/sdk-api/README.md) | List of SDK packages |

Files in `sdk-api/` can be long. `grep -n "^#" <file>` first, then read one section.

## Workflows

### Create an app

1. Clarify which data the app shows, what users do with it, and which external
   systems it needs. Derive pages, functions, and scopes from that.
2. Scaffold it (works offline from any environment, no login):

   ```bash
   npx dt-app@latest create my-app --non-interactive --environment-url https://abc12345.apps.dynatrace.com
   ```

   Replace the URL with the user's environment. If it is unknown, keep the
   placeholder and say so.
3. Set `app.id`, `name`, `description`, and only the scopes the code uses. The ID
   cannot be changed after the first deployment without creating a second app.
4. Build the smallest vertical slice first: one page, one query, one component, with
   loading, error, and empty states. Then repeat for each page.
5. Verify, then hand over the commands that need the user's login (`npm run start`,
   `npm run deploy`).

### Change or debug an existing app

1. Reproduce the problem with `npx tsc --noEmit -p ui`, `npm run lint`,
   `npm run build`, or the tests before changing code.
2. Search the exact message in [troubleshooting](references/troubleshooting.md).
3. For a missing export, prop, or type error after an update, check
   [migration](references/migration.md), then the generated API file.
4. For missing data, check in this order: scope in `app.config`, permission of the
   user, timeframe, bucket and segment filters, result limits.
5. Fix the cause, and add a test when the project has tests.

### Work that needs a live environment

These need a real environment and the user's browser login, so they cannot be
verified offline: `dt-app dev`, `dt-app deploy` (also with `--dry-run`), running DQL,
calling a deployed function, and checking a user's permissions. Do not deploy,
uninstall, or change settings in an environment unless the user asked for exactly
that. State clearly which of these steps remain untested.

## Rules that prevent the most common mistakes

- **Import Strato from category subpaths**, never from the package root. The template's
  lint rules reject root imports, which also inflate the bundle.
- **Do not use the preview package.** Older examples import forms, tables, or charts from
  `strato-components-preview`; all of them now live in `@dynatrace/strato-components`.
- **Keep object identity stable.** Define table columns at module level or with
  `useMemo`, and memoize `data`. Otherwise tables reset and re-render constantly.
- **Do not compute timestamps during render** for a query. `new Date()` in the query
  changes the cache key on every render and causes endless requests.
- **Never concatenate raw user input into DQL.** Use the escape helpers in
  [dql-in-apps](references/dql-in-apps.md) or `convertFilterFieldTreeToDql`.
- **Never put secrets** in `app.config`, frontend code, app state, environment variables
  of the bundle, or logs.
- **Validate function input.** Any user who can open the app can call its functions with
  any payload. Do not accept a full URL from the caller.
- **Handle four states** for each data view: loading, error, empty, and no permission.
  Offer a retry, and name the missing permission.
- **Use design tokens**, not hex colors or pixel literals, so dark mode works.
- **Give every control an accessible name**, with a visible label or `aria-label`.
- **Pin nothing to memory.** If a scope name, prop, or limit is not in this skill or the
  type declarations, say that it is unverified instead of guessing.

## Complete examples

`assets/reference-app/` is one coherent app, "Error Explorer", that type-checks, lints,
builds, and passes its tests. Read its [README](assets/reference-app/README.md), then
copy the parts that fit. Replace the example names and the placeholder service.

| Task | Example |
| --- | --- |
| Create an app from scratch | README of the reference app, [app-toolkit](references/app-toolkit.md) |
| Several pages with navigation | `ui/app/App.tsx`, `ui/app/components/Header.tsx` |
| DQL results in a table | `ui/app/pages/Logs.tsx`, `ui/app/data/queries.ts` |
| Dashboard with charts and timeframe | `ui/app/pages/Overview.tsx`; more filters in [filters](references/filters.md) |
| Call an app function from the UI | `ui/app/pages/Status.tsx` |
| External REST API with a secret | `api/service-status.function.ts`, `settings/schemas/` |
| Scopes and permission checks | `app.config.json`, `ui/app/components/RequirePermissions.tsx` |
| Loading, empty, error, unauthorized | `ui/app/components/QueryBoundary.tsx`, `RequirePermissions.tsx` |
| Tests with mocks | `ui/app/pages/*.test.tsx`, `api/service-status.function.test.ts` |
| Build and prepare deployment | [deploy-and-release](references/deploy-and-release.md) |
| Diagnose configuration and runtime errors | [troubleshooting](references/troubleshooting.md) |
| Replace outdated patterns | [migration](references/migration.md) |

Code blocks in the references are complete unless the text marks them as a fragment.

## Completion checklist

Run what applies and report the real results:

```bash
npx tsc --noEmit -p ui     # also: -p api, if the project has api/tsconfig.json
npm run lint
npm run build
npx vitest run             # UI tests, if the project has them
npm run test:api           # function tests, if `dt-app function create` added them
```

- [ ] Every scope in `app.config` is used, and every SDK call and DQL table has its scope.
- [ ] No deprecated API, no root import of Strato, no unused dependency.
- [ ] Each data view handles loading, error, empty, and missing permission.
- [ ] Result limits are set, and truncated results are visible to the user.
- [ ] Function input is validated; external calls have a timeout; no secret is logged or returned.
- [ ] Timeframe, filters, and selected items survive a reload.
- [ ] The UI works with the keyboard, in dark mode, and at small widths.
- [ ] The report names what needs a live environment: outbound allowlist entry, settings
      values, user permissions, deployment.

## Local knowledge, dependencies, and online resources

- **In this skill:** all guidance, signatures, limits, and examples. No network needed.
- **Needed to build:** Node.js, npm, and access to an npm registry.
- **Needed to run or deploy:** a Dynatrace environment and login.
- **Optional:** `npx dt-app mcp` (documentation search in the project), the Dynatrace MCP
  server for live data, and <https://developer.dynatrace.com/>. Append `.md` to a page
  URL there to get Markdown. Use them for anything newer than this skill.
- **Optional sibling skills,** if installed: `dynatrace-dql` for complex queries,
  `dynatrace-dpl` for parsing patterns, `dt-extensions` for Python extensions.

## Versions

Verified on 2026-12-28 against dt-app 1.24.0, strato-components 3.20.1,
strato-design-tokens 1.8.2, strato-icons 2.8.0, strato-geo 4.3.1, react-hooks 1.15.4, client-query 1.29.0, React 19, and TypeScript 6.
To update the skill itself, follow [maintenance](maintenance/README.md); it is not
needed for app work.
