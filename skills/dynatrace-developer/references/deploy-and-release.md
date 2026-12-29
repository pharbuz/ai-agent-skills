# Deploy and release

How to build, check, deploy and remove a Dynatrace app, automate that in CI/CD with the right credentials, and prepare a release. Deploying changes a shared environment, so an agent should deploy only when the user asks for it.

## Contents

- [Deployment in short](#deployment-in-short)
- [Build](#build)
- [Analyze the bundle](#analyze-the-bundle)
- [Dry run](#dry-run)
- [Versioning](#versioning)
- [Authentication and scopes](#authentication-and-scopes)
- [Signing](#signing)
- [CI/CD](#cicd)
- [Several environments](#several-environments)
- [Dependency updates](#dependency-updates)
- [App name](#app-name)
- [App icon](#app-icon)
- [Uninstall and rollback](#uninstall-and-rollback)
- [Release checklist](#release-checklist)
- [Deployment problems](#deployment-problems)
- [Sources](#sources)

## Deployment in short

```bash
npm ci
npm run lint
npm run build
npm run deploy -- --non-interactive --no-open
```

`npm run deploy` in the project template runs `dt-app deploy --optimize --enable-code-splitting`. The command builds, compresses the result, validates the manifest against the target environment, uploads the archive and polls for up to 5 minutes until the installation succeeds or fails. The deployed app opens at `https://<environment>.apps.dynatrace.com/ui/apps/<app-id>`.

## Build

```bash
npx dt-app build --optimize --enable-code-splitting
```

- Output goes to `dist/`: `ui/`, `api/`, `documents/` (including skills), and the icon.
- Type errors fail the build. Do not use `--no-type-check` in a pipeline.
- `--optimize` uses Vite for the UI. `--enable-code-splitting` makes `React.lazy` routes separate chunks; without it everything is one bundle.
- `--named-chunks` gives readable chunk names, which helps when comparing bundles between builds.
- `app.selfMonitoringAgent` must be reachable from the build machine. Otherwise a production build stops.

## Analyze the bundle

```bash
npx dt-app analyze --optimize --enable-code-splitting --named-chunks
```

This writes `dist/ui.metafile.json` and `dist/function.metafile.json`. Load them in an esbuild-compatible bundle analyzer. The file `esbuild-bundle-information.json` is still written but Deprecated. Typical findings are root imports, a chart or map library on the start page, and large JSON files. Remedies are in `performance.md`.

## Dry run

```bash
npx dt-app deploy --dry-run --optimize --enable-code-splitting --non-interactive
```

The archive is written to `out/artifact.zip` and nothing is installed. **A dry run is not offline**: the CLI signs in and validates the manifest against the schema of the target environment. In a pipeline without credentials use `dt-app build` as the check instead.

## Versioning

- `app.version` must be semver `MAJOR.MINOR.PATCH`.
- Raise it for every deployment. If `app.config.json` changed and the version did not, the environment rejects the deployment until you raise the version or uninstall the app.
- Keep `package.json` and `app.config.json` in step, or treat `app.config.json` as the only source.
- Suggested meaning: MAJOR for changes that break intents, workflow action inputs or outputs, or settings schemas; MINOR for features and new scopes; PATCH for fixes.
- New scopes may require administrators to adjust IAM policies. Mention them in the release notes.
- Other apps and workflows depend on your intents, page tokens and action payloads. Extend them compatibly and mark old intents as `deprecated` before removing them.

## Authentication and scopes

| Method | Use for | Configuration |
| --- | --- | --- |
| Browser sign-in (SSO) | Local work | None; tokens are cached in `.dt-app/.tokens.json` |
| OAuth client | CI/CD, as documented | `DT_APP_OAUTH_CLIENT_ID` and `DT_APP_OAUTH_CLIENT_SECRET` |
| Platform token | CI/CD, simpler setup | `DT_APP_PLATFORM_TOKEN`; takes precedence over the other two |

Required scopes:

| Operation | Scopes |
| --- | --- |
| Deploy | `app-engine:apps:install`, `app-engine:apps:run` |
| Uninstall | `app-engine:apps:delete` |
| `dt-app dev` | `app-engine:apps:run` and all scopes declared in `app.config.json` |

Sources differ on deployment: the documentation lists only `install` and `run`, while the CLI's own error text also names `app-engine:apps:delete`. Start with `install` and `run`, and add `delete` only if the pipeline also uninstalls or the CLI reports it as missing.

The scopes listed in `app.config.json` do **not** need to be granted to the deployment credential. They apply to users of the app at run time.

An account administrator creates OAuth clients in Account Management under **Identity & access management > OAuth clients**. The secret is shown once. The client's service user also needs an IAM policy with the same permissions. Create one client per pipeline and environment, and rotate it on a schedule.

## Signing

`dt-app deploy --sign-archive` signs the archive, so that the environment can verify its origin. The CLI requests the signature from a Dynatrace service using `DT_APP_OAUTH_SIGN_CLIENT_ID` and `DT_APP_OAUTH_SIGN_CLIENT_SECRET`, or the normal OAuth client if these are not set.

Signing is not needed to install a custom app in your own environment. Consider it when a feature requires a signed app; bundled AI skills are described that way in the changelog. The old key-based signing with `DT_APP_SIGNING_PK` and `DT_APP_SIGNING_CERT` was removed in dt-app 1.0.

A hidden `dt-app publish` command exists for Dynatrace Hub. It is missing from the CLI help and the documentation, so do not build a process on it.

## CI/CD

Rules for every system:

1. **Use the same build flags in `build` and `deploy --skip-build`.** If the build used `--optimize` and the deploy command does not, the deployment stops with "app was built with --optimize". The shorter examples in the documentation omit the flags in both places, which also works but ships an unoptimised bundle.
2. When build and deploy run in different jobs, pass on `dist/` **and** `.dt-app/`. The second folder holds the build metadata that `--skip-build` needs. It is hidden, and `actions/upload-artifact` skips hidden files unless you set `include-hidden-files: true`.
3. Deploy only from the default branch or a tag, never from pull requests.
4. Pass `--non-interactive --no-open`, and keep credentials in the CI secret store.
5. Pin Node.js (`app-toolkit.md` explains which version) and use `npm ci`.

### GitHub Actions

```yaml
# .github/workflows/app.yml
name: app
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  verify-and-deploy:
    runs-on: ubuntu-latest
    env:
      DT_APP_DISABLE_TELEMETRY: "true"
      DT_APP_DEACTIVATE_SPINNER: "true"
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: "26"
          cache: npm
      - run: npm ci
      - run: npm run lint
      - run: npx tsc --noEmit -p ui && npx tsc --noEmit -p api
      - run: npx vitest run
      - run: npx jest --config=api/jest.config.js
      - run: npx dt-app build --optimize --enable-code-splitting --non-interactive
      - name: Deploy
        if: github.event_name == 'push' && github.ref == 'refs/heads/main'
        env:
          DT_APP_OAUTH_CLIENT_ID: ${{ secrets.DT_APP_OAUTH_CLIENT_ID }}
          DT_APP_OAUTH_CLIENT_SECRET: ${{ secrets.DT_APP_OAUTH_CLIENT_SECRET }}
        run: >
          npx dt-app deploy --skip-build --optimize --enable-code-splitting
          --non-interactive --no-open
```

Remove the Vitest or Jest step if the project has no such tests, because both fail when they find none. Remove the `api` type check if there are no functions. To use a platform token, replace the two secrets with `DT_APP_PLATFORM_TOKEN`.

### GitLab CI

```yaml
# .gitlab-ci.yml
default:
  image: node:26

stages: [build, deploy]

build:
  stage: build
  script:
    - npm ci
    - npm run lint
    - npx dt-app build --optimize --enable-code-splitting --non-interactive
  artifacts:
    paths:
      - .dt-app
      - dist
    expire_in: 1 day

deploy:
  stage: deploy
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
  script:
    - npm ci
    - npx dt-app deploy --skip-build --optimize --enable-code-splitting --non-interactive --no-open
```

Set the credentials as masked, protected CI/CD variables. In CI there is no `.dt-app/.tokens.json`; do not publish `.dt-app` as an artifact from a machine where someone has signed in.

### Jenkins

```groovy
// Jenkinsfile
pipeline {
  agent { docker { image 'node:26' } }
  environment { HOME = "${WORKSPACE}" }
  stages {
    stage('Verify') {
      steps {
        sh 'npm ci'
        sh 'npm run lint'
        sh 'npx dt-app build --optimize --enable-code-splitting --non-interactive'
      }
    }
    stage('Deploy') {
      when { branch 'main' }
      steps {
        withCredentials([usernamePassword(
          credentialsId: 'dynatrace-app-deploy',
          usernameVariable: 'DT_APP_OAUTH_CLIENT_ID',
          passwordVariable: 'DT_APP_OAUTH_CLIENT_SECRET'
        )]) {
          sh 'npx dt-app deploy --skip-build --optimize --enable-code-splitting --non-interactive --no-open'
        }
      }
    }
  }
}
```

## Several environments

Options, from simplest to most flexible:

- pass `--environment-url https://abc12345.apps.dynatrace.com` to `deploy`
- omit `environmentUrl` from the config and set `DT_APP_ENVIRONMENT_URL` per stage; the variable is ignored if the config contains a URL
- use `app.config.ts` with `--payload` to vary name, ID and URL (`app-toolkit.md`)

Build once and deploy the same `dist/` everywhere if nothing in the config changes between stages. If the config differs, build per stage. To run development and production versions side by side in one environment, give them different app IDs. Each ID has its own settings and state.

A staged GitHub Actions release builds once and deploys the same files to each stage. Store the credentials and the URL in GitHub environments (`staging`, `production`), and add required reviewers to `production` as the approval step. Without required reviewers there is no approval. Trigger the workflow only on a tag or the default branch. Jobs to add after a build job (fragment):

```yaml
      # last step of the build job
      - uses: actions/upload-artifact@v7
        with:
          name: app
          path: |
            dist
            .dt-app
          include-hidden-files: true
          if-no-files-found: error

  staging:
    needs: build
    runs-on: ubuntu-latest
    environment: staging
    steps: &deploy
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: "26"
          cache: npm
      - run: npm ci
      - uses: actions/download-artifact@v8
        with:
          name: app
      - run: >
          npx dt-app deploy --skip-build --optimize --enable-code-splitting
          --environment-url "$TARGET_URL" --non-interactive --no-open
        env:
          TARGET_URL: ${{ vars.DT_ENVIRONMENT_URL }}
          DT_APP_OAUTH_CLIENT_ID: ${{ secrets.DT_APP_OAUTH_CLIENT_ID }}
          DT_APP_OAUTH_CLIENT_SECRET: ${{ secrets.DT_APP_OAUTH_CLIENT_SECRET }}

  production:
    needs: staging
    runs-on: ubuntu-latest
    environment: production
    steps: *deploy
```

This pipeline was checked as YAML, not run. An empty `DT_ENVIRONMENT_URL` could let the CLI use the URL in `app.config.json`, so fail the job when it is not set.

## Dependency updates

Current and previous Strato majors are supported. Majors ship once a year around the end of the first calendar quarter, minors every two weeks. Updating every two weeks keeps each step small.

```bash
npx dt-app update --interactive          # choose packages, then run migrations
npm run lint && npm run build
```

`dt-app update` changes `package.json`, installs, and runs the codemods that packages ship. Commit before running it, so the changes are easy to review. See `migration.md` for what the codemods do not cover.

For automation, Dynatrace recommends Renovate:

```json
{
  "extends": ["config:best-practices", "config:js-app"],
  "packageRules": [
    {
      "groupName": "Strato - Patches",
      "matchPackageNames": ["@dynatrace/strato-**"],
      "matchUpdateTypes": ["patch"],
      "prPriority": 1
    },
    {
      "groupName": "Strato",
      "matchPackageNames": ["@dynatrace/strato-**"],
      "matchUpdateTypes": ["major", "minor"],
      "schedule": ["on monday"],
      "postUpgradeTasks": {
        "commands": [
          "npm ci --ignore-scripts",
          "npx dt-app migration execute --package \"{{{depName}}}\" --from \"{{{currentVersion}}}\" --to \"{{{newVersion}}}\"",
          "npx eslint . --fix"
        ],
        "executionMode": "update"
      }
    },
    {
      "groupName": "dt-app",
      "matchPackageNames": ["dt-app"],
      "matchUpdateTypes": ["major", "minor"],
      "postUpgradeTasks": {
        "commands": [
          "npm ci --ignore-scripts",
          "npx dt-app migration execute --package \"{{{depName}}}\" --from \"{{{currentVersion}}}\" --to \"{{{newVersion}}}\"",
          "npx eslint . --fix"
        ],
        "executionMode": "update"
      }
    }
  ]
}
```

`postUpgradeTasks` runs only on self-hosted Renovate, where an administrator allows the commands. The documented configuration also sets `minimumReleaseAge` to `0 days` for Dynatrace packages, so that they bypass the waiting period of `config:best-practices`. That is a trade-off between speed and supply-chain caution; decide it with the user.

Check peer dependencies before you accept a new SDK major. Strato 3.20.1 accepts, for example, `@dynatrace-sdk/client-notification-v2` only in versions 1 and 2, although version 3 exists.

## App name

The official guideline covers only the word "app":

- In running text write "app" in lowercase: "the Host Explorer app". Capitalise it only at the start of a sentence, in the trademark "Dynatrace Apps", or in offering names such as "App Toolkit".

General advice, not an official rule: keep the name short and tied to the user's task, and leave out "App" and "Dynatrace". You can change `app.name` later; changing `app.id` creates a different app.

## App icon

- Set `app.icon` to an SVG (recommended) or PNG file. Without it the CLI generates a placeholder from the app name, which is fine for prototypes only.
- One icon serves light and dark mode, so check it on both backgrounds.
- The official style is a minimalist 3D shape seen from the front or in isometric view, with matte surfaces, subtle gradients and clear contrast, and without shine.
- Recommended colours: `#8793AF`, `#47AE8F`, `#61BAB1`, `#65A2CE`, `#528DEE`, `#7D6AFA`, `#8261CF`, `#C16AAD`, `#DA7288`, `#E9B86E`. Aim for about 60% cold, 30% warm and 10% neutral tones.
- Do not reuse Dynatrace product icons, or a vendor's logo without permission.

## Uninstall and rollback

```bash
npx dt-app uninstall --dry-run
npx dt-app uninstall --non-interactive --no-open
```

Uninstalling needs `app-engine:apps:delete` and runs asynchronously. It affects every user of the environment, breaks workflows that use the app's actions, and you should expect its ready-made documents to go with it. Confirm with the user first and state the environment and app ID.

There is no rollback command. Check out the previous release, raise the version above the broken one, and deploy. Changes to settings schemas and stored state must therefore stay readable by the previous release.

## Release checklist

- [ ] `npm run lint`, tests and `npm run build` pass without warnings about deprecated APIs.
- [ ] `app.version` raised; release notes list new scopes and external hosts.
- [ ] `app.id`, `name`, `description` and `icon` are final. No template text such as "A starting project" remains.
- [ ] Unused template pages and scopes removed; every scope has a meaningful comment.
- [ ] No secrets, tokens or environment-specific IDs in the repository or in exported documents.
- [ ] Tested attached to AppShell, in light and dark mode, at narrow width, and by keyboard.
- [ ] Tested as a user without the required permissions.
- [ ] Production bundle tried locally with `dt-app dev --optimize --prod-preview`.
- [ ] External hosts allowlisted or EdgeConnect configured in the target environment.
- [ ] Intents, page tokens, action payloads and settings schemas are backward compatible.
- [ ] Deployment succeeded, and the app was opened once in the target environment.

## Deployment problems

| Symptom | Cause and fix |
| --- | --- |
| "app was built with --optimize" | Flags differ between `build` and `deploy --skip-build`; use the same ones |
| Rejected because the version exists | Raise `app.version` |
| "App manifest validation failed" | The printed errors name the field; often ID pattern, semver or a missing `comment` |
| "SSO-URL ... could not be processed" | `environmentUrl` wrong or unreachable; it must be the `.apps.` URL |
| 403 during deployment | Credential lacks a scope, or its user lacks the IAM policy |
| Status unknown after 5 minutes | Installation is still pending; check the app list in the environment before retrying |
| Deployed but not in the launcher | `app.hidden` is true, or the user lacks `app-engine:apps:run` |
| Works in dev, fails when deployed | Host not allowlisted, CSP, or missing user permission; see `troubleshooting.md` |

## Sources

- https://developer.dynatrace.com/develop/guides/deploy-your-app/
- https://developer.dynatrace.com/develop/guides/automate-dependency-updates/
- https://developer.dynatrace.com/develop/guides/access-platform-apis-from-outside/
- https://developer.dynatrace.com/develop/app-toolkit/dt-app-cli/dt-app-commands/
- https://developer.dynatrace.com/design/strato-versioning/
- https://developer.dynatrace.com/design/patterns/app-naming-guidelines/
- https://developer.dynatrace.com/design/icons/app-icons/
- Verified 2026-12-28 against dt-app 1.24.0 (`--help`, bundled source, local `build` and `analyze`, and the flag mismatch error). No real deployment, dry run with valid credentials, signing or pipeline was run.
