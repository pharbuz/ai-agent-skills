# Layout and navigation

Answers: how to structure an app shell with `PageLayout` and `AppHeader`, lay out content, set up React Router, keep state in the URL, link to other apps and pages, and add keyboard shortcuts. For app-to-app data exchange, see `intents.md`.

## Contents

- [App shell](#app-shell)
- [AppHeader and HelpMenu](#appheader-and-helpmenu)
- [PageLayout](#pagelayout)
- [Master-detail with the Details panel](#master-detail-with-the-details-panel)
- [Content layout components](#content-layout-components)
- [TitleBar, Breadcrumbs, Tabs, Menu, Stepper](#titlebar-breadcrumbs-tabs-menu-stepper)
- [URL state](#url-state)
- [Page titles](#page-titles)
- [Links to other apps, pages, and documents](#links-to-other-apps-pages-and-documents)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Mobile](#mobile)
- [Sources](#sources)

## App shell

The platform serves the app below `/ui`, so the router needs `basename="ui"` (see `ui/main.tsx` in `strato-foundations.md`). Use `react-router-dom` v6, which the template installs. Design docs import from `react-router`; both work, but stay with one.

```tsx
// ui/app/App.tsx
import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { EmptyState } from "@dynatrace/strato-components/content";
import { PageLayout } from "@dynatrace/strato-components/layouts";
import { ToastContainer } from "@dynatrace/strato-components/notifications";
import { Header } from "./components/Header";
import { ExternalPathSync } from "./components/ExternalPathSync";
import { HostsPage } from "./pages/HostsPage";
import { HostPage } from "./pages/HostPage";

export const App = () => (
  <>
    <ExternalPathSync />
    <PageLayout>
      <PageLayout.Header>
        <Header />
      </PageLayout.Header>
      <Routes>
        <Route path="/" element={<Navigate to="/hosts" replace />} />
        <Route path="/hosts" element={<HostsPage />} />
        <Route path="/hosts/:hostId" element={<HostPage />} />
        {/* Add /intent/:intentId here if the app receives intents */}
        <Route
          path="*"
          element={
            <PageLayout.Content>
              <EmptyState preset="no-result" size="large">
                <EmptyState.Title>Page not found</EmptyState.Title>
                <EmptyState.Details>Check the address or select a page above.</EmptyState.Details>
              </EmptyState>
            </PageLayout.Content>
          }
        />
      </Routes>
    </PageLayout>
    <ToastContainer />
  </>
);
```

- `PageLayout` finds its slots through `Routes`, `Outlet`, and `Suspense`, so each page component can render its own `PageLayout.Content`, `.Sidebar`, and `.Details`.
- Use `<Navigate replace>` for redirects, otherwise the back button gets stuck.
- Keep the hierarchy flat, with roughly 6 to 8 pages at most.

```tsx
// ui/app/pages/HostPage.tsx
import React from "react";
import { Link, useParams } from "react-router-dom";
import { Flex, PageLayout, TitleBar } from "@dynatrace/strato-components/layouts";
import { Breadcrumbs } from "@dynatrace/strato-components/navigation";
import { usePageTitle } from "../hooks/usePageTitle";

export const HostPage = () => {
  const { hostId = "" } = useParams<{ hostId: string }>();
  usePageTitle(hostId);
  return (
    <PageLayout.Content>
      <Flex flexDirection="column" gap={32}>
        <TitleBar>
          <TitleBar.Navigation>
            <Breadcrumbs>
              <Breadcrumbs.Item as={Link} to="/hosts">
                Hosts
              </Breadcrumbs.Item>
              <Breadcrumbs.Item disabled>{hostId}</Breadcrumbs.Item>
            </Breadcrumbs>
          </TitleBar.Navigation>
          <TitleBar.Title>{hostId}</TitleBar.Title>
        </TitleBar>
      </Flex>
    </PageLayout.Content>
  );
};
```

## AppHeader and HelpMenu

```tsx
// ui/app/components/Header.tsx
import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { Button } from "@dynatrace/strato-components/buttons";
import { AppHeader, HelpMenu } from "@dynatrace/strato-components/layouts";
import { Tooltip } from "@dynatrace/strato-components/overlays";
import { PlusIcon, SettingIcon } from "@dynatrace/strato-icons";

export const Header = () => {
  const navigate = useNavigate();
  return (
    <AppHeader>
      <AppHeader.Navigation>
        <AppHeader.Logo as={Link} to="/" />
        <AppHeader.NavigationItem as={NavLink} to="/hosts">
          Hosts
        </AppHeader.NavigationItem>
        <AppHeader.NavigationItem as={NavLink} to="/reports">
          Reports
        </AppHeader.NavigationItem>
      </AppHeader.Navigation>
      <AppHeader.ActionItems>
        <AppHeader.ActionButton prefixIcon={<PlusIcon />} onClick={() => navigate("/reports/new")}>
          New report
        </AppHeader.ActionButton>
      </AppHeader.ActionItems>
      <AppHeader.Menus>
        <Tooltip text="Settings">
          <Button aria-label="Settings" onClick={() => navigate("/settings")}>
            <Button.Prefix>
              <SettingIcon />
            </Button.Prefix>
          </Button>
        </Tooltip>
        <HelpMenu
          entries={{
            whatsNew: "default",
            documentation: { href: "https://docs.dynatrace.com/", target: "_blank" },
            keyboardShortcuts: "default",
            about: "default",
          }}
        />
      </AppHeader.Menus>
    </AppHeader>
  );
};
```

- `NavLink` marks the active item automatically. With plain `Link`, set `isSelected` yourself.
- App name and icon come from the app config. Pass `appName`, `appIcon`, or `releasePhase` (`preview`, `early-access`, `new`, `deprecated`) to `Logo` only to override them. In a routed app, do render `Logo as={Link} to="/"`: the default logo link reloads the app.
- `AppHeader.NavItems`, `.NavItem`, and `.AppNavLink` are **Deprecated**. Use `.Navigation`, `.NavigationItem`, and `.Logo`. (Docs call the names interchangeable; the types mark them deprecated.)
- `HelpMenu` is mandatory and always rightmost, with Settings directly left of it. `whatsNew` and `about` are required entries; the version number is shown automatically. Omit entries you can't support instead of disabling them.
- `HelpMenu` entry values: `'default'` (only `whatsNew`, `keyboardShortcuts`, `playground`, `feedback`, `about`), `{ onSelect }`, or `{ href, target }`. `getStarted` and `documentation` also accept an array of `{ label, href | onSelect }`, shown as a submenu.
- At most two app-wide actions in `ActionItems`. Page-specific actions go in the page's `TitleBar`.

The checkable header rules are in `ux-standards.md`.

## PageLayout

`Page` is **Deprecated**; use `PageLayout`. Mapping: `Page.Main` > `PageLayout.Content`, `Page.DetailView` > `PageLayout.Details`, `preferredWidth` > `defaultWidth`, `dismissed` > `collapsed`, `defaultDismissed` > `defaultCollapsed`, `onDismissChange` > `onCollapsedChange`. `Page.PanelControlButton` has no replacement because the controls are built in.

| Slot | Purpose | Defaults |
| --- | --- | --- |
| `Header` | `AppHeader` | - |
| `Sidebar` | Navigation, lists, or filters that drive `Content` | `defaultWidth` 15%, min 200px, max 50%, `breakpoint` 960 |
| `Content` (required) | Main content, renders `<main>` | `minWidth` 50% |
| `Details` | More about the item selected in `Content` | `defaultWidth` 25%, min 320px, `breakpoint` 600 |
| `Details.ControlBar` | Extra controls in the details header | - |

Behavior you must know:

- Width values are numbers (px) or percent strings such as `"30%"`.
- `breakpoint` compares container width, not the viewport. Below it, the panel becomes a drawer. An uncontrolled `Sidebar` also collapses by itself; `Details` never does.
- `Content` is never unmounted when a drawer covers it. Reset local state explicitly.
- `Details` supports `layout="split"` (default) and `"overlay"`, plus controlled `width` with `onResize`.
- `label` names the panel for assistive technology. Always set it.

## Master-detail with the Details panel

Derive `collapsed` from the selection and keep the selection in the URL, so that a shared link opens the same item.

```tsx
// ui/app/pages/HostsPage.tsx
import React from "react";
import { useSearchParams } from "react-router-dom";
import { Button } from "@dynatrace/strato-components/buttons";
import { Flex, PageLayout, TitleBar } from "@dynatrace/strato-components/layouts";
import { Heading, Text } from "@dynatrace/strato-components/typography";
import { usePageTitle } from "../hooks/usePageTitle";

const HOSTS = ["web-01", "web-02", "db-01"];

export const HostsPage = () => {
  usePageTitle("Hosts");
  const [params, setParams] = useSearchParams();
  const selected = params.get("host");

  const select = (host: string | null) =>
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      if (host) next.set("host", host);
      else next.delete("host");
      return next;
    });

  return (
    <>
      <PageLayout.Content>
        <Flex flexDirection="column" gap={16}>
          <TitleBar>
            <TitleBar.Title>Hosts</TitleBar.Title>
            <TitleBar.Subtitle>Monitored hosts in this environment</TitleBar.Subtitle>
          </TitleBar>
          {HOSTS.map((host) => (
            <Button key={host} onClick={() => select(host)} aria-pressed={host === selected}>
              {host}
            </Button>
          ))}
        </Flex>
      </PageLayout.Content>
      <PageLayout.Details
        label="Host details"
        collapsed={selected === null}
        onCollapsedChange={(collapsed) => {
          if (collapsed) select(null);
        }}
      >
        <Heading level={2}>{selected}</Heading>
        <Text>Show data for the selected host here.</Text>
      </PageLayout.Details>
    </>
  );
};
```

In a real list use `DataTable` with `interactiveRows` (see `tables.md`). Use the details panel for a quick look and a separate route when the item has its own tabs, actions, or a reason to be bookmarked.

## Content layout components

All from `@dynatrace/strato-components/layouts`.

| Component | Use | Key facts |
| --- | --- | --- |
| `Flex` | One-dimensional layout | `gap` in px, `flexDirection`, `flexItem` for its own behavior in a parent flex |
| `Grid` | Fixed two-dimensional layout | `gridTemplateColumns`, `gridItem` |
| `ResponsiveGrid` | Card grids | `columns={{ 0: 1, 600: 2, 1000: 4 }}`: container width > column count. The parent needs a width |
| `Surface` | Card or panel on the page | `elevation` `flat`, `raised`, `floating`; `selected`; `as="button"` for a clickable card |
| `Container` | Section inside a surface | `variant` `minimal`, `default`, `emphasized`, `accent`; `color`; 16px padding; `as={Flex}` |
| `Divider` | Separation when spacing isn't enough | `orientation` |
| `InputGroup` | Joined single-line controls, such as `Select` + `TextInput` | Horizontal only |

- Nesting order: page > `Surface` > `Container` > controls. No `Surface` in a `Surface`.
- Text-heavy pages: center the content and limit it to 960px. Data-heavy pages: use the full width.
- A flex child that must shrink (table, truncated text) needs `minWidth: 0`.

## TitleBar, Breadcrumbs, Tabs, Menu, Stepper

- **`TitleBar`** slots: `Title`, `Subtitle`, `Prefix`, `Suffix`, `Navigation` (breadcrumbs or back link), `Action`. One per page or section.
- **`Breadcrumbs`**: only with more than two levels. The last item is the current page and `disabled`. Don't combine with a back button. In a `Flex`, set `flexGrow: 1; minWidth: 0` so they can collapse.
- **`Tabs`** with `Tab title="..."` split one page's content. Uncontrolled `defaultIndex`, controlled `selectedIndex` with `onChange`. Keep the index in the URL. For switching a view mode or filter, use `ToggleButtonGroup`; for app sections, use the header.
- **`Menu`**: `Trigger`, `Content`, `Item onSelect`, `Group label`, `Link`, `Sub`/`SubTrigger`/`SubContent`, `Prefix`, `Suffix`, `ItemTooltip`, `Intent`. Labels have 1 to 3 words, verb first. An icon-only trigger needs `aria-label`.
- **`Stepper`**: multi-step flows. Call `createStepper<Steps>()` at module level and mount only one `Stepper` per call. See `forms.md` for validation.

If an action changes the URL, render a link (`Link`, `Button as={Link}`), not an `onClick` handler, so that users can open it in a new tab.

## URL state

The URL is the source of truth for everything a colleague needs to see the same view.

| In the URL | Not in the URL |
| --- | --- |
| Timeframe, filters, segments, selected entity, active tab, view mode, sorting, grouping | Hover, open menus, loading state, scroll position, session data, credentials, personal data |

- Push a history entry for a significant change (filter applied, item selected). Replace it for minor updates and for every automatic redirect.
- Always merge into the existing parameters. `setParams({ tab })` drops all others.
- Don't mirror URL state in `useState`. Derive it.
- If the state is too long for a URL, store it (see `storage-and-state.md`) and share its ID.
- If content loads asynchronously, the browser can't restore the scroll position. Set `history.scrollRestoration = "manual"` and restore it after loading only if users need it.

```tsx
// ui/app/hooks/useUrlParam.ts
import { useCallback } from "react";
import { useSearchParams } from "react-router-dom";

/** One string parameter in the URL. The default value is kept out of the URL. */
export function useUrlParam(name: string, defaultValue: string) {
  const [params, setParams] = useSearchParams();
  const value = params.get(name) ?? defaultValue;

  const setValue = useCallback(
    (next: string, options?: { replace?: boolean }) =>
      setParams(
        (prev) => {
          const merged = new URLSearchParams(prev);
          if (next === defaultValue) merged.delete(name);
          else merged.set(name, next);
          return merged;
        },
        { replace: options?.replace ?? false }
      ),
    [defaultValue, name, setParams]
  );

  return [value, setValue] as const;
}
```

The platform can change the path of an already open app, for example through a dock link. By default that reloads the app. `setPathChangeHandler` turns it into client-side navigation:

```tsx
// ui/app/components/ExternalPathSync.tsx
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { setPathChangeHandler } from "@dynatrace-sdk/navigation";

export const ExternalPathSync = () => {
  const navigate = useNavigate();
  useEffect(() => {
    setPathChangeHandler(({ pathWithoutBasePath }) => navigate(pathWithoutBasePath));
    return () => setPathChangeHandler(null);
  }, [navigate]);
  return null;
};
```

## Page titles

The platform shows `<page title> - <app name> - <environment ID> - Dynatrace` in the browser tab and uses the title for Recents.

```tsx
// ui/app/hooks/usePageTitle.ts
import { useEffect } from "react";

export function usePageTitle(title: string) {
  useEffect(() => {
    if (title) document.title = title;
  }, [title]);
}
```

- Set only the page part. Don't add the app name, and don't reset the title on unmount.
- Set titles for pages with a persistent URL, not for modals or intermediate states. Update the title once the entity name is loaded.
- Recents keeps one entry per app and pathname. Query parameters and hash are ignored, so an object that deserves its own entry needs its own path.

## Links to other apps, pages, and documents

| Goal | Use |
| --- | --- |
| Page in this app | `Link as={RouterLink} to`, `Button as={RouterLink}` |
| Another app, as link | `AppLink appId pageToken` from `/navigation`, or `getAppLink(appId, pageToken)` |
| Another app, from code | `openApp(appId, pageToken)` |
| Dashboard or notebook | `getDocumentLink(documentId)`, `openDocument(documentId)` |
| Another app with data | Intent, see `intents.md` |
| Website | `ExternalLink` |

Functions come from `@dynatrace-sdk/navigation`; see `sdk-api/navigation.md`. Never build platform URLs by hand. For a page of your own app with an ID in its path, share the address that the browser shows; page tokens cover only fixed pages.

A **page token** is a stable public name for a page, so that other apps don't depend on your routes. Declare it in the app config (fragment):

```json
{
  "app": {
    "pageTokens": {
      "documentation": "/about",
      "reports": "/reports"
    }
  }
}
```

Then `openApp("my.host.reports", "reports")` opens that page. Renaming or removing a token is a breaking change for other apps.

## Keyboard shortcuts

Two independent parts: `app.uiCommands` in the config only **lists** shortcuts in the overlay that opens with `?`. The code implements them. Restart the dev server after you change the config.

App config (fragment):

```json
{
  "app": {
    "uiCommands": {
      "categories": [
        {
          "id": "reports",
          "name": "Reports",
          "commands": [
            {
              "id": "save.report",
              "description": "Save report",
              "keyBindings": { "macos": ["Command+s"], "other": ["Control+s"] }
            }
          ]
        }
      ]
    }
  }
}
```

```tsx
// ui/app/components/SaveReportButton.tsx
import React from "react";
import { Button } from "@dynatrace/strato-components/buttons";
import { useKeyboardShortcut } from "@dynatrace/strato-components/core";

export const SaveReportButton = ({ onSave }: { onSave: () => void }) => {
  useKeyboardShortcut({
    keys: "mod+s",
    onTrigger: (event) => {
      event.preventDefault();
      onSave();
    },
    shouldIgnoreTarget: () => false,
  });
  return <Button onClick={onSave}>Save</Button>;
};
```

- `mod` is Command on macOS and Control elsewhere. For other differences pass `{ default, macos }`.
- By default, the hook ignores events from inputs and editors. `shouldIgnoreTarget: () => false` is right for save, wrong for single letters.
- Reserved by the platform: Control/Command+K, `?` (Shift+/), Control/Command+F. Don't override copy, paste, or undo.
- Every shortcut needs a visible alternative. Never bind destructive actions, and avoid Alt combinations because they type characters on many layouts.
- Show a shortcut in the UI with `KeyboardShortcut` or `KeyboardShortcutTooltip` from `/content`.

## Mobile

- Don't remove features on small screens; rearrange them. Pages opened from notifications (problem or alert details) must be fully usable on a phone.
- `PageLayout` panels become drawers on their own. Use 1 to 4 grid columns on mobile, up to 6 on tablet, up to 12 on desktop.
- Hide secondary table columns with `columnVisibility` and `useBreakpoint`; don't replace the table with a different view.
- Nothing may depend on hover.

## Sources

- https://developer.dynatrace.com/design/components/layouts/ (AppHeader, HelpMenu, PageLayout and migration, TitleBar, Flex, Grid, ResponsiveGrid, Surface, Container, Divider, InputGroup)
- https://developer.dynatrace.com/design/components/navigation/ (AppLink, Breadcrumbs, Menu, Stepper, Tabs)
- https://developer.dynatrace.com/design/foundations/layout/, /navigation/, /mobile-experience/
- https://developer.dynatrace.com/design/patterns/app-structure/
- https://developer.dynatrace.com/develop/guides/navigation/ (page-titles, page-tokens, url-sharing)
- https://developer.dynatrace.com/develop/guides/keyboard-shortcuts/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1, `@dynatrace-sdk/navigation` 2.3.2, `react-router-dom` 6.30.
