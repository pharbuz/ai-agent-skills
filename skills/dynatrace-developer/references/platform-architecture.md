# Platform architecture

What a Dynatrace app is made of, where each part of its code runs, and which platform limits should shape your design before you write anything.

## Contents

- [Mental model](#mental-model)
- [Building blocks](#building-blocks)
- [Execution contexts](#execution-contexts)
- [Choosing where code runs](#choosing-where-code-runs)
- [AppShell](#appshell)
- [App entry point and routing](#app-entry-point-and-routing)
- [App functions: runtime limits](#app-functions-runtime-limits)
- [Permissions model](#permissions-model)
- [What an app can contain](#what-an-app-can-contain)
- [App shapes](#app-shapes)
- [App lifecycle](#app-lifecycle)
- [Where to keep data](#where-to-keep-data)
- [Design checklist](#design-checklist)
- [Sources](#sources)

## Mental model

A Dynatrace app is a static React/TypeScript single-page app plus optional serverless TypeScript functions, described by a manifest generated from `app.config.json`. You run no servers, containers or databases of your own. Storage, identity, query and automation come from platform services.

```text
Browser
  AppShell (Dock, intents, routing sync, error view)
    iframe: your UI (React + Strato)
      |  relative fetch / @dynatrace-sdk/* -> platform services (Grail, documents, state, settings, ...)
      |  /api/<name>                        -> your app functions
Dynatrace platform
  AppEngine registry (stores and installs app bundles)
  Dynatrace JavaScript runtime (runs app functions and workflow actions)
      |  relative fetch / SDKs -> platform services
      |  absolute fetch        -> external hosts (allowlisted) or private hosts through EdgeConnect
```

## Building blocks

| Part | Role | What it means for you |
| --- | --- | --- |
| AppEngine | Hosts, installs and runs apps | You upload one bundle; there is nothing else to operate |
| App registry | Validates and installs bundles | Installation is asynchronous and can take a few minutes |
| AppShell | Wraps every app in an iframe | Owns navigation between apps, the Dock and the browser URL |
| Dynatrace JavaScript runtime | Serverless execution of app functions and actions | Not Node.js; see the limits below |
| Function executor | Runs ad hoc code from Notebooks and Workflows | Not callable from your app functions |
| Grail | Data lakehouse queried with DQL | Read telemetry here; see `dql-in-apps.md` |
| Platform services | Documents, state, settings, automation and more | Call through `@dynatrace-sdk/*`; see `platform-services.md` |
| EdgeConnect | Bridge to private networks | Required for hosts the platform cannot reach; see `external-integrations.md` |
| Strato | Design system | Components, tokens, icons; see `strato-foundations.md` |
| App Toolkit (`dt-app`) | CLI for scaffold, dev, build and deploy | See `app-toolkit.md` |

## Execution contexts

| | UI code (`ui/`) | App function (`api/*.function.ts`) | Workflow action (`actions/*.action.ts`) | Widget (`*.widget.tsx`) |
| --- | --- | --- | --- | --- |
| Runs in | User's browser, inside an iframe | Dynatrace JavaScript runtime | Dynatrace JavaScript runtime | Browser, inside the Workflows or Settings app |
| Triggered by | User opens the app | UI call or authenticated HTTP request | Workflow execution | User edits a task or a setting |
| React and Strato | Yes | No | No | Yes |
| Platform services | Yes, as the current user | Yes, as the calling user | Yes, as the workflow's actor | Yes, as the current user |
| External HTTP hosts | Avoid: CORS and CSP apply, and secrets would be exposed | Yes, if allowlisted | Yes, if allowlisted | Avoid |
| Secrets | Never | Read at run time from Credential Vault or secret settings | Same as functions | Never |
| `window`, DOM, `localStorage` | Yes | No | No | Yes |

Share plain TypeScript modules between contexts, but keep them free of DOM, React and Node.js imports. A module that imports Strato breaks when an app function pulls it in. A function file may export helpers for other functions, but a separate module (for example `shared/validation.ts`) keeps bundles smaller and dependencies obvious.

## Choosing where code runs

| Need | Use |
| --- | --- |
| Query Grail and show the result | UI with `useDql`; no function required |
| Read or write documents, state or settings | UI with SDK hooks or clients |
| Call a third-party API | App function |
| Use a credential | App function that reads Credential Vault or a secret app setting |
| Heavy aggregation of telemetry | DQL first; Grail does this better than your code |
| Work that takes longer than 120 seconds | A workflow, or split the work; one function call cannot do it |
| Scheduled or event-driven work | Workflow with a custom action; apps have no scheduler of their own |
| Persistent connection such as WebSocket | Not supported in functions; redesign around polling |

Proxying Dynatrace queries through an app function adds latency and consumes function capacity without improving security: the function runs with the same user permissions as the UI.

## AppShell

AppShell loads your app in an iframe and mediates everything outside it:

- cross-app navigation with intents and page tokens, and the "Open with" dialog
- synchronisation of your in-app route with the browser URL
- the Dock and other shared UI
- user settings and environment information passed into your app
- the standard error view for unhandled errors
- the platform security protocol

Rules that follow from the iframe:

1. Do not navigate to other apps by setting `window.location` or by building URLs by hand. Use intents or page tokens (`intents.md`).
2. Do not reach for `window.parent` or `window.top`. Use `@dynatrace-sdk/app-environment`, `@dynatrace-sdk/navigation` and `@dynatrace-sdk/user-preferences`.
3. Set `document.title` for pages with their own URL. AppShell appends the app name, the environment ID and "Dynatrace".
4. Handle expected errors yourself. An unhandled error replaces your UI with the AppShell error view.

During local development:

- AppShell serves your local app inside the real environment, and the dev server proxies platform requests to `environmentUrl`. Data is real, and so are writes.
- **Detach** (bottom-left) runs the app outside the iframe. React Developer Tools needs this. AppShell features such as intents do not work while detached, so re-test attached.
- In the error view, **Reload application and ignore all app errors in the current session** disables the error overlay temporarily.
- An app that was never deployed is unregistered. Features that depend on registration, such as settings schemas, are not found until you deploy once.

## App entry point and routing

Every UI needs `AppRoot` at the top (theme, i18n and overlay context) and a router whose base name is `ui`, because apps are served under `/ui/`.

```tsx
// ui/main.tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { AppRoot } from "@dynatrace/strato-components/core";
import { BrowserRouter } from "react-router-dom";
import { App } from "./app/App";

const root = ReactDOM.createRoot(document.getElementById("root")!);
root.render(
  <AppRoot>
    <BrowserRouter basename="ui">
      <App />
    </BrowserRouter>
  </AppRoot>
);
```

Deployed apps open at `https://<environment>.apps.dynatrace.com/ui/apps/<app-id>`. Page structure and routes are covered in `layout-and-navigation.md`.

## App functions: runtime limits

These are hard limits of the platform runtime. Design for them up front.

| Limit | Value |
| --- | --- |
| Execution time | 120 seconds |
| Memory | 256 MB |
| Request payload | 5 MB |
| Response payload | 5 MB |
| Concurrency | Limited; excess calls get HTTP 429 |
| Response type | Text or JSON; no binary responses |

Not available in functions:

- file system, raw TCP or UDP sockets, WebSockets (`fs` and `process` exist only as stubs that throw)
- calling functions of another app, or the function executor
- `eval` and `new Function`, unless declared in `app.functionSandbox`; treat them as deprecated and avoid them
- `globalThis.window` (deprecated)
- outbound hosts that are not on the environment's allowlist when outbound connections are limited

Available: web standard APIs (`fetch`, `URL`, `crypto`, streams, `TextEncoder`) and a set of Node.js compatibility modules: `assert`, `buffer`, `console`, `crypto`, `events`, `http` and `https` (client only), `path`, `perf_hooks`, `querystring`, `stream`, `string_decoder`, `timers`, `url`, `util`, `zlib`. An npm package works only if everything it touches is on that list. `CompressionStream` works only once deployed, not in local development.

Authoring, calling and error handling are in `app-functions.md`.

## Permissions model

Effective permission is the intersection of two sets:

```text
what the app may do = scopes declared in app.config.json  AND  permissions of the current user
```

- Declaring a scope never grants a user anything. A user without the matching IAM policy gets HTTP 403.
- A user with broad permissions still cannot use the app for something whose scope is not declared.
- In local development the app runs with your permissions. Test with a restricted user before release.
- Changing `scopes` requires a dev server restart and a new sign-in.
- Every scope needs a `comment` that justifies it. Administrators read it before installing.

Scope names, IAM policies and secrets are covered in `permissions-and-security.md`.

## What an app can contain

| Content | Location under the source root | Created with | Details |
| --- | --- | --- | --- |
| UI | `ui/` | `dt-app create` | `layout-and-navigation.md` |
| App functions | `api/<name>.function.ts` | `dt-app function create` | `app-functions.md` |
| Workflow actions | `actions/<name>.action.ts` and `actions/<name>.widget.tsx` | `dt-app action create` | `workflow-actions.md` |
| Settings schemas and widgets | `settings/schemas/*.schema.json`, `settings/<name>.widget.tsx` | `dt-app setting create` | `storage-and-state.md` |
| Ready-made documents | `documents/<name>.<type>.<ext>` | `dt-app document create` | `app-toolkit.md` |
| AI skills | `dynatrace-intelligence/skills/<name>/SKILL.md` | `dt-app skill create` | `app-toolkit.md` |
| Intents the app can receive | `app.intents` in the config | Edit the config | `intents.md` |
| Page tokens | `app.pageTokens` in the config | Edit the config | `intents.md` |
| UI commands and shortcuts | `app.uiCommands` in the config (Experimental) | Edit the config | `app-toolkit.md` |

**Ready-made documents** are dashboards, notebooks or other documents that ship with the app. They become available to all users of the environment when the app is installed or updated. Their document ID is `<app-id>.<name>`, and `originAppId` identifies the owning app.

**Skills** package instructions and reference files for Dynatrace Intelligence, the platform's AI assistant. They describe how to work with your app's domain and contain no executable UI.

**Extensions** (metric and log ingestion from a technology) are a separate artifact, not part of an app. See `extensions.md`.

## App shapes

| Shape | Contains | Configuration notes |
| --- | --- | --- |
| Full app | UI, often functions | Default template |
| Action-only app | `actions/` | Set `app.hidden: true` so no empty tile appears in the launcher |
| Settings or widget app | `settings/` | Set `app.hidden: true` |
| API-only app | `api/` | Set `app.hidden: true`; the build fails if there is no UI and `hidden` is not set |
| Content app | `documents/`, skills | Set `app.hidden: true` if there is no UI |

External systems can call the functions of an installed app over HTTP:

```text
https://<environment>.apps.dynatrace.com/platform/app-engine/app-functions/v1/apps/<app-id>/api/<function-name>
```

The caller needs a bearer token with `app-engine:apps:run`, plus every scope the function itself uses.

## App lifecycle

1. **Create**: `dt-app create` scaffolds the project and sets the app ID. Treat the ID as permanent. Changing it later produces a different app with its own settings, state and documents.
2. **Develop**: `dt-app dev` serves the UI and runs functions locally on port 30000, against the real environment.
3. **Build**: `dt-app build` type-checks, bundles into `dist/` and generates the manifest.
4. **Deploy**: `dt-app deploy` compresses the bundle, validates the manifest against the environment, uploads it and waits up to 5 minutes for the installation status.
5. **Update**: raise `app.version` and deploy again. Users get the new version on their next load.
6. **Uninstall**: `dt-app uninstall` removes the app asynchronously.

One version of an app ID is installed per environment. Use separate environments, or separate app IDs, for development and production. See `deploy-and-release.md`.

## Where to keep data

| Data | Store |
| --- | --- |
| Telemetry and business events | Grail |
| User-created content, shareable | Document service |
| Per-user preferences, drafts, caches | User app state |
| Small values shared by all users of the app | App state |
| Administrator configuration, connections | App settings |
| Secrets | Credential Vault, or a settings property of type `secret` |
| Filters and selection the user may share as a link | URL search parameters |

There is no database for apps. If a requirement needs relational queries over your own records, ingest them as business events into Grail or keep them in an external service behind an app function. APIs and limits are in `storage-and-state.md`.

## Design checklist

- [ ] Each feature maps to one execution context from the tables above.
- [ ] No secret and no third-party call lives in UI code.
- [ ] No function call needs more than 120 s, 256 MB, or 5 MB in or out.
- [ ] Every external host is known, so administrators can allowlist it or set up EdgeConnect.
- [ ] Scopes are minimal, each with a comment, and the UI handles HTTP 403.
- [ ] Links to other apps use intents or page tokens.
- [ ] Apps without a UI set `app.hidden`.
- [ ] The app ID is final before the first production deployment.

## Sources

- https://developer.dynatrace.com/plan/
- https://developer.dynatrace.com/plan/about-appengine/
- https://developer.dynatrace.com/plan/appshell/
- https://developer.dynatrace.com/develop/
- https://developer.dynatrace.com/develop/guides/reuse-code/
- https://developer.dynatrace.com/develop/sdks/client-document/
- Verified 2026-12-28 against dt-app 1.24.0, @dynatrace/strato-components 3.20.1, js-runtime 1.166.0. Runtime limits come from the documentation and were not measured.
