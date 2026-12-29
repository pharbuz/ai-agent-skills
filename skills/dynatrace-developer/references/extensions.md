# Extensions 2.0 and the VS Code add-on

What Dynatrace Extensions are, how they differ from apps, and how to use the Dynatrace Extensions add-on for VS Code. **You do not need any of this to build a Dynatrace app.** For Python extension code, use a dedicated extensions skill if one is available.

## Contents

- [App or extension](#app-or-extension)
- [Set up the add-on](#set-up-the-add-on)
- [Commands](#commands)
- [Settings](#settings)
- [Python extensions](#python-extensions)
- [Migrate from Extensions 1.0](#migrate-from-extensions-10)
- [Troubleshooting](#troubleshooting)
- [Sources](#sources)

## App or extension

| | Dynatrace app | Extension 2.0 |
| --- | --- | --- |
| Purpose | UI and logic on top of data in Dynatrace | Brings data **into** Dynatrace |
| Built with | TypeScript, React, Strato, `dt-app` | `extension.yaml`; optionally Python |
| Runs in | Browser and AppEngine functions | OneAgent or ActiveGate |
| Data sources | Grail, platform services, external APIs through functions | SNMP, WMI, SQL, Prometheus, JMX, Python |
| Delivered as | App deployed with `dt-app deploy` | Signed `.zip`, uploaded and activated |
| VS Code tooling | Dynatrace Apps extension (`app-toolkit.md`) | Dynatrace Extensions add-on (this file) |

Choose an extension when data is not in Dynatrace yet and must be collected continuously. Choose an app to show or act on data. An app can visualize metrics that an extension collects; the two are deployed independently.

## Set up the add-on

The add-on is open source and **not officially supported** by Dynatrace; report problems in its GitHub repository.

1. Install **Dynatrace Extensions** (`DynatracePlatformExtensions.dynatrace-extensions`) from the VS Code marketplace.
2. Create an access token. The token template **Extension Development** has the exact scopes: `WriteConfig`, `ReadConfig`, `credentialVault.read`/`.write`, `extensions.read`/`.write`, `extensionEnvironment.read`/`.write`, `extensionConfigurations.read`/`.write`, `metrics.read`, `entities.read`, `settings.read`/`.write`.
3. In the add-on view, select **Add environment**. Accepted URLs: `https://<id>.live.dynatrace.com`, `https://<id>.apps.dynatrace.com`, or `https://<domain>/e/<id>` (Managed).
4. Open an empty folder and run **Initialize workspace**: choose a schema version, generate or select certificates, and pick a template (Extension 2.0, Python extension 2.0, JMX 1.0 conversion, or Existing 2.0 extension).
5. Edit `extension/extension.yaml`, then run **Build** and accept the prompts to upload and activate.

```yaml
# extension/extension.yaml (fragment)
name: custom:my.first.extension
version: "0.0.1"
minDynatraceVersion: "1.265.0"
author:
  name: Example Team
```

The workspace also gets `dist/` (packages), `config/` (monitoring configurations) and `.vscode/`.

## Commands

Press F1 and type "Dynatrace extensions".

| Command | Result |
| --- | --- |
| Initialize workspace | Registers the folder and creates the project files |
| Load schemas | Downloads manifest schemas for validation |
| Generate certificates | Creates the CA and developer certificates |
| Distribute certificate | Uploads the CA certificate to the Credentials Vault, and to local OneAgent/ActiveGate (needs administrator rights) |
| Build | Validates, signs and packages into `dist/`; raises the version on conflict |
| Upload | Uploads the latest package; prompts to remove a version if too many exist |
| Activate | Activates a chosen version |
| Create documentation | Generates `README.md` from the manifest |
| Create a dashboard | Generates `extension/dashboards/overview_dashboard.json`; needs a topology definition |
| Create alert | Generates a metric event in `extension/alerts`; needs metric metadata |
| Convert JMX | Converts a JMX 1.0 extension |
| Convert Python | Converts `plugin.json` to `activationSchema.json` |

The editor also offers completions, quick fixes, manifest diagnostics, and code lenses that run metric or entity selectors and WMI queries.

## Settings

All keys start with `dynatraceExtensions.` and can be set globally or per workspace.

| Key | Default | Purpose |
| --- | --- | --- |
| `developerCertkeyLocation`, `rootOrCaCertificateLocation` | none | Use your own certificates |
| `fastDevelopmentMode` | `false` | On each manifest save: raises the version, builds, signs and uploads. Skips pre-upload validation and may remove an old version |
| `diagnostics.all` | `true` | All custom diagnostics |
| `logging.level` | `INFO` | Log verbosity |
| `pythonExtraPlatforms` | `["linux_x86_64", "win_amd64"]` | Platforms to build Python packages for |
| `tenantConnectivitySettings` | none | Custom CA per environment; `settings.json` only |

For a custom CA, set `certificatePath` rather than `disableSSLVerification`:

```json
{
  "dynatraceExtensions.tenantConnectivitySettings": [
    { "tenantUrl": "https://dynatrace.example.com/e/abc12345", "certificatePath": "/path/to/ca.crt" }
  ]
}
```

## Python extensions

Use Python only when no declarative data source fits. Requirements: Python 3.10, `dt-extensions-sdk[cli]` on the `PATH`, Dynatrace 1.286 or later. Module names are lowercase with underscores. Subclass `Extension` from `dynatrace_extension`; `query()` runs every minute. `activation.json` holds local test configuration only and is not packaged; keep secrets out of version control. Run it with the **Simulate extension** code lens.

## Migrate from Extensions 1.0

**JMX:** enable the OneAgent feature **Java Metric Extensions 2.0 (JMX)**, restart the Java processes, then use the conversion template or **Convert JMX**. Review `extension/extension.yaml`, build, and add a monitoring configuration.

**Python:** create a Python 2.0 workspace, run **Convert Python**, and move the code into `ExtensionImpl` in `__main__.py`.

| 1.0 | 2.0 |
| --- | --- |
| `self.config.get(...)` | `self.activation_config.get(...)` |
| `device.absolute(key, value, dims)` | `self.report_metric(key, value, dims)` |
| `results_builder.report_custom_info_event` | `self.report_dt_event` |
| `topology_builder.create_group`, `create_device` | Topology in `extension.yaml` |

Remove `activation > remote` from the manifest for OneAgent-only extensions, or `activation > local` for ActiveGate-only ones.

## Troubleshooting

The add-on reports in VS Code's **Output** panel: channel **Dynatrace** (error details as JSON), **Dynatrace Fast Mode** (build errors in fast development mode) and **Dynatrace Log** (timestamped log). F1 > **Download support archive** packages debug logs for a GitHub issue.

| Symptom | Check |
| --- | --- |
| Build does nothing or fails | Workspace registered, certificates assigned, no manifest errors; read the **Dynatrace** channel |
| Validation fails on upload | Schema version versus environment version |
| Requests to a Managed environment fail | `tenantConnectivitySettings` with the CA certificate |
| Certificate distribution to local agents fails | Start VS Code with administrator rights |
| **Simulate extension** is missing | Run **Reload Window** |

## Sources

- https://developer.dynatrace.com/develop/extensions/
- https://developer.dynatrace.com/develop/extensions/dynatrace-extensions-vscode/ and its child pages

Verified 2026-12-28 against the documentation only; the add-on was not run. The data source list in the comparison table is general product knowledge, not taken from these pages.
