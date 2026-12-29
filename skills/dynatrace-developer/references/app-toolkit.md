# App Toolkit (dt-app)

How to set up a machine, scaffold a project, configure `app.config`, run the dev server, and use every `dt-app` command. Deployment and CI/CD are in `deploy-and-release.md`.

## Contents

- [Prerequisites](#prerequisites)
- [Which Node.js version](#which-nodejs-version)
- [Create a project](#create-a-project)
- [Project structure](#project-structure)
- [Command reference](#command-reference)
- [Dev server](#dev-server)
- [app.config reference](#appconfig-reference)
- [Dynamic configuration in TypeScript](#dynamic-configuration-in-typescript)
- [Environment variables](#environment-variables)
- [Assets](#assets)
- [Ready-made documents](#ready-made-documents)
- [AI skills](#ai-skills)
- [Linting and type checking](#linting-and-type-checking)
- [Problems and fixes](#problems-and-fixes)
- [Sources](#sources)

## Prerequisites

- A Dynatrace environment with AppEngine: `https://<environment>.apps.dynatrace.com`. The `.live.` URL is the classic one and does not work here.
- Node.js (next section) and npm. Yarn has no native support; use `--skip-install` and install yourself if you must.
- Git, optional.
- Network access to `registry.npmjs.org`, `github.com` (templates), `dt-cdn.net`, `sso.dynatrace.com` and your environment.
- Free local ports: 3000-3005 for the dev server (configurable), 30000 for function execution (not configurable), 5343 for the sign-in callback (the next free port is used if taken).
- In Chrome 142 or later, allow local network access when the browser asks. Blocking it produces a misleading 404, "This application doesn't exist". Third-party cookies must also be allowed during development.

Run the CLI through `npx dt-app` inside a project, so that the pinned dev dependency is used. Use `npx dt-app@latest` only for `create`.

## Which Node.js version

The sources disagree:

| Source | Says |
| --- | --- |
| Documentation | Node.js 24 |
| `dt-app` 1.24.0 `engines` | `>=20` |
| Template `package.json` `engines` | `>=20.19.0` |
| CLI start-up check | Warns on every version except 26 |
| Template toolchain | vitest 5: `^22.12 \|\| ^24 \|\| >=26`; jsdom 31: `^22.22.2 \|\| ^24.15.0 \|\| >=26`; eslint 10: `^20.19 \|\| ^22.13 \|\| >=24` |

What to do:

- **New projects and CI: Node.js 26.** It satisfies every constraint and the CLI does not warn.
- **Node.js 24.15 or later is fine** and matches the documentation. The warning is harmless; silence it with `DT_APP_SUPPRESS_NODE_WARNING=1`.
- Node.js 22.22.2 or later also builds and tests (used to verify this reference, with the warning).
- Avoid Node.js 20, because the template's test tools reject it, and avoid odd-numbered releases.
- Pin the version in `.nvmrc` and in CI so that local and pipeline builds match.

The local Node.js version does not change what app functions can do. They always run in the Dynatrace JavaScript runtime.

## Create a project

```bash
npx dt-app@latest create host-explorer \
  --environment-url https://abc12345.apps.dynatrace.com \
  --non-interactive
cd host-explorer
npm run start
```

| Option | Effect |
| --- | --- |
| `--environment-url <url>` | Sets `environmentUrl` |
| `--template [name]` | Only `default` exists; `empty` was removed in 1.18 |
| `--template-dir <dir>` | Use a local copy of a template, for machines without GitHub access |
| `--skip-install` | Do not run npm install |
| `--no-git` | Do not initialise a Git repository |
| `--dry-run` | Show what would be created |

Right after creating the project, open `app.config.json` and choose a final `app.id`. Changing it later creates a separate app. The template ships example pages and the scopes `storage:logs:read` and `storage:buckets:read`; remove what you do not use.

## Project structure

```text
app.config.json            manifest source and CLI configuration
package.json               scripts and dependencies; dt-app is a pinned dev dependency
eslint.config.mjs          Dynatrace lint rules
AGENTS.md, CLAUDE.md       instructions for coding agents
.mcp.json                  registers dt-app-mcp
.dt-app/                   generated: config schema, logs, tokens, build metadata (Git-ignored)
dist/                      build output (Git-ignored)
out/artifact.zip           result of deploy --dry-run (Git-ignored)
ui/
  main.tsx                 entry point, fixed location
  index.html               optional, has a built-in default
  tsconfig.json
  app/App.tsx              routes
  app/pages/, app/components/
  assets/                  static files
api/
  <name>.function.ts       app functions; subfolders become part of the name
  tsconfig.json
actions/                   <name>.action.ts and <name>.widget.tsx
settings/
  schemas/<name>.schema.json
  <name>.widget.tsx
documents/                 <name>.<type>.<ext>
document-types/            <type>.icon.svg
dynatrace-intelligence/skills/<name>/SKILL.md
```

File suffixes are significant. A function without `.function.ts` is not deployed. Set `build.sourceRoot` (for example to `src`) if these folders live in a subdirectory.

App functions can import `.js`, `.ts`, `.json` and `.txt` files.

## Command reference

Most commands accept `--cwd <dir>`, `--verbose [context]`, `--no-color`, `--non-interactive` and `--payload <value>`. In scripts and agent sessions always pass `--non-interactive`, so that a missing value fails instead of prompting.

| Command (alias) | Purpose | Useful options |
| --- | --- | --- |
| `create` (`c`) | Scaffold an app | See above |
| `dev` (`d`) | Start the dev server | `--hmr`, `--port`, `--host`, `--open`, `--no-open`, `--no-live-reload`, `--no-type-check`, `--show-warnings`, `--optimize --prod-preview`, `--enable-react-compiler`, `--environment-url` |
| `build` (`b`) | Build to `dist/` | `--optimize`, `--enable-code-splitting`, `--named-chunks`, `--enable-react-compiler`, `--no-type-check` |
| `analyze` (`an`) | Write bundle metafiles to `dist/` | `--optimize`, `--enable-code-splitting`, `--named-chunks` |
| `deploy` (`de`) | Build and install in an environment | `--dry-run`, `--skip-build`, `--sign-archive`, `--no-open`, `--environment-url`, and the build flags |
| `uninstall` (`un`) | Remove the app from the environment | `--dry-run`, `--no-open`, `--environment-url` |
| `update [packages...]` (`u`) | Update Dynatrace packages and run migrations | `--interactive`, `--skip-install`, `--non-interactive` (`--yes` is Deprecated) |
| `migration execute` (`m e`) | Run code migrations only | `--package`, `--from`, `--to` |
| `function create [name]` (`f c`) | Add an app function | `--generate-tests`, `--skip-tests`, `--dry-run` |
| `action create [name]` (`a c`) | Add a workflow action and its widget | `--skip-tests`, `--dry-run` |
| `setting create [name]` (`st c`) | Add a settings schema and widget | `--skip-tests`, `--dry-run` |
| `document create` (`doc c`) | Add a ready-made document | `--name`, `--type`, `--ext`, `--file-path`, `--dry-run` |
| `skill create` (`s c`) | Add an AI skill | `--name`, `--description` |
| `skill add-reference` (`s ar`) | Add a reference file to a skill | `--name`, `--skill` |
| `mcp add` | Register `dt-app-mcp` in `.mcp.json` | |
| `info` (`i`) | Print versions and environment details | |
| `version` (`v`), `help` | | |

Constraints:

- `--enable-code-splitting` and `--named-chunks` require `--optimize`.
- `--prod-preview` requires `--optimize` and cannot be combined with `--hmr`.
- `--enable-react-compiler` needs React 19.
- `--optimize` switches the UI build from esbuild to Vite. The CLI help labels it experimental, but the project template uses it by default.

There is no `test`, `widget` or `document pull` command. Run tests with Vitest (`testing.md`).

Template scripts:

| Script | Runs |
| --- | --- |
| `npm run start` | `dt-app dev --hmr` |
| `npm run build` | `dt-app build --optimize --enable-code-splitting` |
| `npm run deploy` | `dt-app deploy --optimize --enable-code-splitting` |
| `npm run lint` | `eslint .` |
| `npm run update` | `dt-app update` |

Prefer the npm scripts over bare commands so that the build flags stay consistent.

## Dev server

```bash
npm run start -- --port 3001 --no-open
```

- The first start opens a browser sign-in. Tokens are cached in `.dt-app/.tokens.json`; never commit or print that file.
- The app opens inside AppShell of the configured environment, and platform requests are proxied there. **Writes affect real data.**
- `--hmr` keeps React state on save and also covers action and settings widgets. Without it, the page reloads.
- Changes to `app.config.*` need a restart. After a scope change you also sign in again.
- If the port is taken, the server uses another port in 3000-3005.
- `--optimize --prod-preview` serves the production bundle locally. Use it to check code splitting and minification problems before deploying.
- App function output goes to the terminal. CLI logs are in `.dt-app/logs`.
- The dev server applies the Content Security Policy and prints violations. Do not turn `enableCSP` off to hide them; the deployed app would still be blocked.

## app.config reference

The authoritative schema is `.dt-app/app.config.schema.json`, regenerated by the CLI. Reference it through `$schema` for editor support. Accepted file names: `app.config.json`, `.ts`, `.cts` and `.js`.

```json
{
  "$schema": "./.dt-app/app.config.schema.json",
  "environmentUrl": "https://abc12345.apps.dynatrace.com/",
  "app": {
    "id": "my.host.explorer",
    "name": "Host Explorer",
    "version": "1.0.0",
    "description": "Find hosts with rising error rates",
    "icon": "./ui/assets/icon.svg",
    "scopes": [
      { "name": "storage:logs:read", "comment": "Show error logs per host" },
      { "name": "storage:buckets:read", "comment": "Required to query Grail" }
    ],
    "csp": {
      "img-src": [
        { "value": "https://images.example.com", "comment": "Vendor logos" }
      ]
    },
    "intents": {
      "view-host": {
        "name": "View host",
        "description": "Open a host in Host Explorer",
        "properties": {
          "dt.entity.host": { "required": true, "schema": { "type": "string" } }
        }
      }
    }
  }
}
```

### Top level

| Key | Meaning |
| --- | --- |
| `environmentUrl` | Target environment. Required, but may come from `DT_APP_ENVIRONMENT_URL` or `--environment-url` instead |
| `app` | Required. Manifest content |
| `build` | Build options |
| `server` | Dev server options |
| `injectSdk` | Default `true`; leave it |
| `plugins` | Package names of dt-app plugins as strings, which also works in JSON. Plugin objects (esbuild) need a TypeScript or JavaScript config file |

### app

| Key | Meaning |
| --- | --- |
| `id` | Required. Pattern `^[a-z0-9]+(\.[a-z0-9]+)+$`: lowercase, digits, at least one dot, no hyphens |
| `name`, `version`, `description` | Required. `version` must be semver `MAJOR.MINOR.PATCH` |
| `scopes[]` | Required. Each has `name` and `comment` |
| `icon` | Path to `.svg` (recommended) or `.png`; generated if missing |
| `hidden` | Hide from the launcher; for apps without a UI |
| `intents.<id>` | `name`, `description`, `properties.<key>` with `required` and `schema` or `schemas`, `responseProperties`, `addonMode: "overlay"`, `addonConfig` (`size` or explicit width and height, `headless`, `title`), `deprecated` |
| `pageTokens` | Map of token name to route |
| `actions[]`, `settings`, `documents`, `documentTypes` | Names and descriptions. Files are detected automatically and scaffold commands maintain the entries |
| `csp` | `font-src`, `img-src`, `media-src`, `style-src`, `script-src`; each a list of `value` and `comment` |
| `functionSandbox` | `unsafe-eval` with `value` and `comment`; avoid |
| `selfMonitoringAgent` | URL of a RUM script to monitor the app. If it cannot be reached, a production build stops |
| `uiCommands` | Experimental. `categories[]` with `commands[]`: `id`, `description`, `keyBindings` as a list or per platform (`windows`, `macos`, `other`) |

In `csp` and `scopes`, `comment` is mandatory. `connect-src` is not configurable: call external hosts from app functions instead.

### build

| Key | Default | Meaning |
| --- | --- | --- |
| `sourceRoot` | `./` | Folder that contains `ui/`, `api/` and the rest |
| `index` | `ui/index.html` | HTML entry |
| `mode` | `production` for build, `development` for dev | |
| `sourceMaps` | `all` in dev, off in build | `true` covers app code only, `all` includes packages |
| `namedChunks` | `false` | Readable chunk names; only with `--optimize` |
| `ui.assets[]` | `ui/assets/**` to `assets` | `glob`, `input`, `output`, `ignore` |
| `ui.plugins`, `api.plugins` | `[]` | Experimental. Vite plugins apply to the UI with `--optimize`; esbuild plugins apply otherwise and always to widgets and functions |

There is no `vite.config.js`. The toolkit owns the Vite configuration; add plugins through `build.ui.plugins`.

### server

| Key | Default |
| --- | --- |
| `port` | `3000` |
| `host` | `127.0.0.1` |
| `showWarnings` | `false` |
| `enableCSP` | `true` |
| `https.cert`, `https.key` | Not set; paths to PEM files |

## Dynamic configuration in TypeScript

Use a TypeScript config when values depend on the target. Rename `app.config.json` to `app.config.ts`, and keep only one config file.

```ts
// app.config.ts
import type { CliOptions } from "dt-app";

const isProd = process.env.DT_APP_PAYLOAD === "production";

const config: CliOptions = {
  environmentUrl: isProd
    ? "https://abc12345.apps.dynatrace.com/"
    : "https://xyz67890.apps.dynatrace.com/",
  app: {
    id: "my.host.explorer",
    name: isProd ? "Host Explorer" : "Host Explorer (dev)",
    version: "1.4.0",
    description: "Find hosts with rising error rates",
    scopes: [{ name: "storage:logs:read", comment: "Show error logs per host" }],
  },
};

module.exports = config;
```

```bash
npx dt-app deploy --payload production
```

`--payload` sets `DT_APP_PAYLOAD` before the config is loaded. The value is a free-form string, so you can pass JSON and parse it. In projects with `"type": "module"`, name the file `app.config.cts`. Scaffold commands can update only a JSON config; with TypeScript they print the entry for you to add.

## Environment variables

The CLI loads `.env` from the project for its own use. **App functions do not get `.env` values at run time.** Use Credential Vault or secret app settings for app secrets (`permissions-and-security.md`).

| Variable | Purpose |
| --- | --- |
| `DT_APP_ENVIRONMENT_URL` | Target environment; used only if the config has no `environmentUrl` |
| `DT_APP_PLATFORM_TOKEN` | Platform token; takes precedence over other sign-in methods |
| `DT_APP_OAUTH_CLIENT_ID`, `DT_APP_OAUTH_CLIENT_SECRET` | OAuth client for automation; set both |
| `DT_APP_OAUTH_SIGN_CLIENT_ID`, `DT_APP_OAUTH_SIGN_CLIENT_SECRET` | Separate client for signing; falls back to the pair above |
| `DT_APP_PAYLOAD` | Free-form input for a TypeScript config |
| `DT_APP_HTTPS_PROXY` | Proxy as `http://user:pass@host:port` |
| `DT_RUNTIME_EXTRA_CA_CERTS` | Extra CA files for local function execution, comma-separated |
| `DT_APP_NPM_USER_CONFIG` | Alternative npm user config |
| `DT_APP_SUPPRESS_NODE_WARNING` | `1` or `true` hides the Node.js version warning |
| `DT_APP_DISABLE_TELEMETRY` | `true` turns off CLI usage reporting |
| `DT_APP_DEACTIVATE_SPINNER` | `true` for clean CI logs |
| `DT_APP_SKIP_CONFIG_VALIDATION` | `true` skips schema validation; debugging only |

## Assets

Files in `ui/assets/` are copied to `assets/` in the bundle. Reference them relative to the app base:

```tsx
// ui/app/components/Logo.tsx
import React from "react";

export const Logo = () => <img src="./assets/logo.svg" alt="Host Explorer" height={32} />;
```

For images or fonts from another host, add the host to `app.csp`. Bundling the file is usually better.

## Ready-made documents

Ship dashboards, notebooks or launchpads with the app:

```bash
npx dt-app document create --name error-overview --type dashboard --ext json --non-interactive
npx dt-app document create --name runbook --type notebook --ext json --file-path ./exported.json
```

- The file is `documents/<name>.<type>.<ext>`. Without `--file-path` it is empty, so fill it with content exported from the platform.
- `name` allows ASCII letters, digits and hyphens, 1-50 characters. Spaces, dots and underscores are rejected, because dots separate name, type and extension.
- The command also registers `app.documents.<name>` with a placeholder description. Replace the description; it is visible to users.
- The deployed document ID is `<app-id>.<name>`. Renaming the file therefore creates a new document.
- For your own document types, add `document-types/<type>.icon.svg` and an `app.documentTypes.<type>` entry to avoid a build warning.
- Remove environment-specific IDs, bucket names and personal data from exported content.

## AI skills

Skills give Dynatrace Intelligence domain knowledge about your app:

```bash
npx dt-app skill create --name analyze-errors --description "Analyze error logs for a service"
npx dt-app skill add-reference --name fields --skill analyze-errors
```

```text
dynatrace-intelligence/skills/analyze-errors/
  SKILL.md               frontmatter with name and description is mandatory
  references/fields.md
```

- `dt-app build` validates skills and fails on missing frontmatter, or on a skill whose name duplicates a ready-made document.
- Every file in the skill folder is bundled (since 1.23), except `catalog-info.yaml` and `catalog-info.yml` at its root. Do not leave drafts or secrets there.
- Skills are deployed as documents. The changelog introduced them "for signed apps": if a skill does not appear after an unsigned deployment, deploy with `--sign-archive`. This was not verified against an environment.

## Linting and type checking

The template's ESLint configuration is part of the quality bar:

- importing from the root of `@dynatrace/strato-components` or `@dynatrace/strato-design-tokens` is an error
- `@typescript-eslint/no-deprecated` is an error, which makes lint the best detector of outdated APIs
- `eval` and hard-coded secrets, including Dynatrace token formats, are errors
- React hooks rules are enforced

`dt-app build` and `dt-app dev` also type-check. `--no-type-check` is for quick local experiments, not for CI.

## Problems and fixes

| Symptom | Fix |
| --- | --- |
| Warning about the Node.js version | See [Which Node.js version](#which-nodejs-version) |
| `create` cannot fetch templates | Allow `github.com`, or clone `Dynatrace/dt-app-templates` and pass `--template-dir ./dt-app-templates/templates/default` |
| `self-signed certificate` errors | `npm config set cafile <path>`; add `DT_RUNTIME_EXTRA_CA_CERTS` for functions |
| 404 "This application doesn't exist" in dev | Allow local network access and third-party cookies in the browser |
| "Invalid project structure detected" | Pre-1.0 layout; set `build.sourceRoot` or move files (`migration.md`) |
| Function not found | File must end in `.function.ts` and live under `api/` |
| Settings schema not found in dev | Deploy the app once |
| Port 30000 in use | Stop the other `dt-app dev` process; this port is fixed |
| Sign-in problems after a scope change | Restart `dt-app dev` and sign in again |

More in `troubleshooting.md`.

## Sources

- https://developer.dynatrace.com/develop/app-toolkit/
- https://developer.dynatrace.com/develop/app-toolkit/dt-app-cli/
- https://developer.dynatrace.com/develop/app-toolkit/dt-app-cli/dt-app-commands/
- https://developer.dynatrace.com/quickstart/first-app-in-5-minutes/
- https://developer.dynatrace.com/quickstart/tutorial/create-new-dynatrace-app/
- https://developer.dynatrace.com/changelogs/app-toolkit/
- https://developer.dynatrace.com/blog/dt-app-vite/
- `--help` output, `app.config.schema.json` and bundled source of dt-app 1.24.0
- Verified 2026-12-28 against dt-app 1.24.0. `create` options, `build`, `analyze` and the function, document and skill scaffolds were checked locally; the dev server was not run against an environment.
