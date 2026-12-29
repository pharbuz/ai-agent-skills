# Intents

Answers: how apps exchange data and hand over tasks. Covers declaring, receiving, and sending intents, `IntentButton`, add-on overlays with a response, deep links, and debugging.

## Contents

- [Concept and choice of mechanism](#concept-and-choice-of-mechanism)
- [Declare an intent](#declare-an-intent)
- [Receive an intent](#receive-an-intent)
- [Send an intent](#send-an-intent)
- [IntentButton and Menu.Intent](#intentbutton-and-menuintent)
- [Common properties and targets](#common-properties-and-targets)
- [Add-on intents](#add-on-intents)
- [Debugging](#debugging)
- [Sources](#sources)

## Concept and choice of mechanism

An intent is a payload of key-value pairs that one app sends and another app receives. The AppShell matches the payload to the intents that installed apps declare. The sender needs no scope for it. The receiving app runs with its own scopes and the user's permissions, so a payload never grants access.

| Goal | Mechanism |
| --- | --- |
| Open a known app and task with data | `sendIntent` or `IntentButton` with `recommendedAppId` and `recommendedIntentId` |
| Let the user pick any app that can handle the data | `sendIntent` or `IntentButton` with `keyProperties`: opens the **Open with...** dialog |
| Do a small task without leaving the app | Add-on intent (overlay) |
| Get a value back | `sendIntentWithResponse` with an add-on intent |
| Shareable link that carries data | `getIntentLink` |
| Only open an app or page, no data | `openApp`, `AppLink`, page token (see `layout-and-navigation.md`) |
| Navigate in your own app | React Router `Link`, never an intent |

## Declare an intent

In the app config, under `app.intents` (fragment):

```json
{
  "app": {
    "intents": {
      "view-host-report": {
        "name": "View host report",
        "description": "View the report of a host",
        "properties": {
          "dt.entity.host": {
            "required": true,
            "schema": { "type": "string" }
          },
          "dt.timeframe": {
            "required": false,
            "schema": {
              "type": "object",
              "properties": {
                "from": { "type": "string" },
                "to": { "type": "string" }
              }
            }
          }
        }
      }
    }
  }
}
```

- Intent ID: kebab-case, verb first, no app name (`view-host-report`). `description` is what users see in **Open with...**: "[Verb] + [object]".
- List every property that you read. Undeclared properties are removed from the payload before your app gets it. Names are case-sensitive.
- An intent appears in **Open with...** only if at least one property is `required` and all required ones match by name and schema type. If all properties are optional, only explicit senders can reach it.
- Requiring only a common property such as `dt.query` makes your app match nearly every query payload. Require more specific properties if that isn't intended.
- Intents are a public API. Don't change the meaning or required properties of a released intent. Add `view-host-report-v2`, and mark the old one with `"deprecated": true`.

## Receive an intent

The AppShell opens your app at `/intent/<intent-id>`. An app with routing must have that route. `getIntent()` returns `null` on any other route.

The payload is untrusted input from another app and typed as `any`. Validate it, then redirect to the canonical page so that the URL is shareable and Back works.

```tsx
// ui/app/pages/IntentPage.tsx
import React from "react";
import { Link, Navigate } from "react-router-dom";
import { getIntent } from "@dynatrace-sdk/navigation";
import { Button } from "@dynatrace/strato-components/buttons";
import { EmptyState } from "@dynatrace/strato-components/content";

/** Element of <Route path="/intent/:intentId" />. */
export const IntentPage = () => {
  const intent = getIntent();

  if (intent?.getId() === "view-host-report") {
    const hostId: unknown = intent.getProperty("dt.entity.host");
    const timeframe: unknown = intent.getProperty("dt.timeframe");

    if (typeof hostId === "string" && hostId.startsWith("HOST-")) {
      const search = new URLSearchParams();
      if (isTimeframe(timeframe)) {
        search.set("from", timeframe.from);
        search.set("to", timeframe.to);
      }
      return <Navigate to={`/hosts/${encodeURIComponent(hostId)}?${search}`} replace />;
    }
  }

  return (
    <EmptyState preset="something-wrong" size="large">
      <EmptyState.Title>Couldn't open this content</EmptyState.Title>
      <EmptyState.Details>
        The link is incomplete or isn't supported. Select a host from the list instead.
      </EmptyState.Details>
      <EmptyState.Actions>
        <Button as={Link} to="/hosts" variant="accent" color="primary">
          View hosts
        </Button>
      </EmptyState.Actions>
    </EmptyState>
  );
};

function isTimeframe(value: unknown): value is { from: string; to: string } {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as { from?: unknown }).from === "string" &&
    typeof (value as { to?: unknown }).to === "string"
  );
}
```

If you use a received value in DQL, escape it or pass it safely (see `dql-in-apps.md`). Never run a received `dt.query` with side effects or without showing it to the user.

## Send an intent

```tsx
// ui/app/utils/intents.ts
import { getIntentLink, sendIntent } from "@dynatrace-sdk/navigation";

/** Opens a specific app and intent. */
export function openQueryInNotebook(query: string) {
  sendIntent(
    { "dt.query": query },
    { recommendedAppId: "dynatrace.notebooks", recommendedIntentId: "view-query" }
  );
}

/** Lets the user choose. Only intents that use a key property are offered. */
export function openHostWith(hostId: string, query: string) {
  sendIntent(
    { "dt.entity.host": hostId, "dt.query": query },
    { keyProperties: ["dt.entity.host"] }
  );
}

/** URL for copy, share, or href. Pass both IDs or neither. */
export function hostReportLink(hostId: string) {
  return getIntentLink({ "dt.entity.host": hostId }, "my.host.reports", "view-host-report");
}
```

- `recommendedAppId` + `recommendedIntentId` and `keyProperties` exclude each other.
- The form `sendIntent(payload, appId, intentId)` is **Deprecated**. Use the options object. `getIntentLink` still uses positional arguments.
- If the recommended app or intent doesn't exist, users get the **Open with...** dialog.
- Send identifiers and queries, not data. For large data, store a document and send its ID. Don't put secrets or personal data in a payload, least of all in an intent link.
- Send only on a user action, never on page load.

## IntentButton and Menu.Intent

Prefer `IntentButton` to `Button` + `sendIntent`: it shows the target app's icon and adds a menu with alternatives.

```tsx
// ui/app/components/OpenQueryButton.tsx
import React from "react";
import { IntentButton } from "@dynatrace/strato-components/buttons";

export const OpenQueryButton = ({ query }: { query: string }) => {
  const payload = { "dt.query": query };
  return (
    <IntentButton
      payload={payload}
      options={{ recommendedAppId: "dynatrace.notebooks", recommendedIntentId: "view-query" }}
    >
      Open in Notebooks
      <IntentButton.Item
        payload={payload}
        options={{ recommendedAppId: "dynatrace.dashboards", recommendedIntentId: "pin" }}
      >
        Pin to dashboard
      </IntentButton.Item>
    </IntentButton>
  );
};
```

- Label: "[Verb] + [object]", 1 to 3 words. `showMenu={false}` hides the menu.
- In menus, use `Menu.Intent` with the same `payload` and `options` props.
- `IntentButton` can render as a link, so in tests look it up by text or by role `link`, not by role `button`.
- Works only in the AppShell, so not in isolated unit tests or Storybook. Mock `@dynatrace-sdk/navigation` (see `testing.md`).

## Common properties and targets

| Property | Value |
| --- | --- |
| `dt.query` | DQL string |
| `dt.timeframe` | `{ from, to }`, ISO timestamps or expressions such as `now-2h` |
| `dt.entity.<type>` | Entity ID, for example `dt.entity.host` with `HOST-...` |
| `dt.segment` | Selected segments (named by the filtering standard; its schema isn't documented) |

Reuse these names instead of inventing your own: matching depends on them. Prefix app-specific properties with your app's name.

Targets that official examples use: `dynatrace.notebooks` / `view-query`, `dynatrace.dashboards` / `pin`, `dynatrace.logs` / `view-query`, `dynatrace.classic.hosts` / `view-host`. Which intents exist depends on the installed app versions. Check in the target environment before you rely on others. The docs also mention a list of recommended intents, but no API for it is documented.

## Add-on intents

An add-on opens the receiving app as an overlay on top of the calling app and can return data. Declare it in the target app (fragment):

```json
{
  "app": {
    "intents": {
      "pick-host": {
        "description": "Pick a host",
        "addonMode": "overlay",
        "addonConfig": { "size": "medium", "title": "Pick a host" },
        "properties": {},
        "responseProperties": {
          "dt.entity.host": {
            "required": true,
            "schema": { "type": "string" }
          }
        }
      }
    }
  }
}
```

- `size`: `small`, `medium`, `large`, `maximized`, or `{ width: "small" | "medium" | "large", height: preset | "auto" | number }`. Default: medium width, auto height.
- `title` (default: app name) and `headless: true` exclude each other. A headless add-on must provide its own heading and close button.

Render the add-on route outside the main `PageLayout`, before `path="*"`, so that the overlay has no app header:

```tsx
// ui/app/AddonRoutes.tsx
import React, { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { ProgressCircle } from "@dynatrace/strato-components/content";
import { PickHostAddon } from "./addons/PickHostAddon";

const MainApp = lazy(() => import("./MainApp").then((m) => ({ default: m.MainApp })));

export const AddonRoutes = () => (
  <Routes>
    <Route path="/intent/pick-host" element={<PickHostAddon />} />
    <Route
      path="*"
      element={
        <Suspense fallback={<ProgressCircle aria-label="Loading app" />}>
          <MainApp />
        </Suspense>
      }
    />
  </Routes>
);
```

```tsx
// ui/app/addons/PickHostAddon.tsx
import React, { useState } from "react";
import { rejectAddon, resolveAddonWithResponse } from "@dynatrace-sdk/addons";
import { Button } from "@dynatrace/strato-components/buttons";
import { FormField, Label, Select } from "@dynatrace/strato-components/forms";
import { Flex } from "@dynatrace/strato-components/layouts";

const HOSTS = [
  { id: "HOST-0000000000000001", name: "web-01" },
  { id: "HOST-0000000000000002", name: "web-02" },
];

export const PickHostAddon = () => {
  const [hostId, setHostId] = useState<string | null>(null);
  return (
    <Flex flexDirection="column" gap={32}>
      <FormField>
        <Label>Host</Label>
        <Select value={hostId} onChange={setHostId}>
          <Select.Trigger placeholder="Select host" />
          <Select.Content>
            {HOSTS.map(({ id, name }) => (
              <Select.Option key={id} value={id}>
                {name}
              </Select.Option>
            ))}
          </Select.Content>
        </Select>
      </FormField>
      <Flex justifyContent="flex-end" gap={8}>
        <Button onClick={() => rejectAddon()}>Cancel</Button>
        <Button
          variant="accent"
          color="primary"
          disabled={hostId === null}
          onClick={() => resolveAddonWithResponse({ "dt.entity.host": hostId })}
        >
          Select
        </Button>
      </Flex>
    </Flex>
  );
};
```

`@dynatrace-sdk/addons` functions: `resolveAddon()` done without data, `resolveAddonWithResponse(data)`, `resolveAddonWithNavigation(route)` close and open a page of the add-on's app, `rejectAddon(reason?)`, and `getMode()`, which returns `'overlay'` or `undefined`. Write `onClick={() => rejectAddon()}`; `onClick={rejectAddon}` would send the click event as the reason.

The caller waits for the response:

```tsx
// ui/app/utils/pickHost.ts
import { sendIntentWithResponse } from "@dynatrace-sdk/navigation";

/** Returns the host ID, or null if the user canceled. */
export async function pickHost(): Promise<string | null> {
  const response = await sendIntentWithResponse(
    {},
    {
      recommendedAppId: "my.host.reports",
      recommendedIntentId: "pick-host",
      responseProperties: ["dt.entity.host"],
    }
  );
  if (!response) return null;
  if (!response.ok) {
    if (response.error.reason === "Canceled") return null;
    throw new Error("The host picker reported a problem.");
  }
  const hostId: unknown = response.data["dt.entity.host"];
  return typeof hostId === "string" ? hostId : null;
}
```

- Response values are `unknown`: narrow them.
- `Canceled` means that the user closed the overlay. `Rejected` comes from `rejectAddon` and may carry `payload`. The Cancel button above therefore arrives as `Rejected`: agree on a reason with the add-on if you must tell a cancel from a failure.
- `IntentButton` and `Menu.Intent` support responses through `options.responseProperties` and `onResponse`.
- An add-on that opens another add-on is closed by it, and its state is lost. Don't chain them.

## Debugging

Intents need the AppShell: test with `npx dt-app dev` or a deployed app. In the browser developer tools, set the console context to **top**, then:

```js
// Browser console, context "top"
sendIntent({ "dt.query": "fetch logs | limit 10" }); // send any payload
lastIntent; // the last intent, as received
```

| Symptom | Check |
| --- | --- |
| Nothing in **Open with...** | Is the target app installed? Do required property names (case) and schema types match? |
| Wrong app opens | Do `recommendedAppId` and `recommendedIntentId` exist? Is the payload too generic? |
| Your app matches too much | Require more specific properties |
| A property is missing | Is it declared in the target's `properties`? |
| `getIntent()` is `null` | Is the current route `/intent/:intentId`? Did a redirect run before you read it? |
| Opens a page instead of an overlay | Is `addonMode: "overlay"` set in the installed version of the target app? |
| New declaration has no effect | Restart the dev server or redeploy |

## Sources

- https://developer.dynatrace.com/develop/guides/navigation/intents/ (about-intents, send-intents, receive-intents, addon-intents, debug-intents)
- https://developer.dynatrace.com/design/components/buttons/IntentButton/
- https://developer.dynatrace.com/design/components/navigation/Menu/

Verified 2026-12-28 against `@dynatrace-sdk/navigation` 2.3.2, `@dynatrace-sdk/addons` 1.0, `@dynatrace/strato-components` 3.20.1.
