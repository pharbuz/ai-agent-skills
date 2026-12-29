# UX standards

Answers: how to implement loading, empty, error, and missing-permission states, and which rules a Dynatrace app must meet to look and behave like a platform app. Use the checklists before you call a UI finished.

## Contents

- [Choose the state](#choose-the-state)
- [Data states component](#data-states-component)
- [Error text from exceptions](#error-text-from-exceptions)
- [Missing permissions](#missing-permissions)
- [Which message component](#which-message-component)
- [Writing error messages](#writing-error-messages)
- [Checklists](#checklists): [AppHeader](#appheader), [HelpMenu](#helpmenu), [Filtering](#filtering), [DataTable](#datatable), [Accessibility](#accessibility), [App structure](#app-structure)
- [Status and health](#status-and-health)
- [AI presence](#ai-presence)
- [Actions and wording](#actions-and-wording)
- [Guidance and onboarding](#guidance-and-onboarding)
- [Anti-patterns](#anti-patterns)
- [Sources](#sources)

## Choose the state

Every view that loads data needs all of these. Implement them together, not after the happy path.

| Situation | Show |
| --- | --- |
| First load of a page or section | `Skeleton`, `SkeletonText` in the shape of the content |
| Loading a small part, or a refresh | `ProgressCircle`, or the `loading` prop of the component. Keep old data visible on refresh |
| Saving, uploading | `loading` on the button, or `ProgressBar` |
| Query succeeded, no rows | `EmptyState preset="no-result"`. **Never** an error |
| Nothing created yet | `EmptyState preset="create-new"` with the create action |
| Setup is missing | `EmptyState preset="something-missing"` with a link to the setup |
| Loading failed, nothing to show | `EmptyState preset="something-wrong"` with **Try again** |
| Action failed, content still visible | `MessageContainer` or critical toast. Keep the content |
| User canceled the query | Previous results plus a toast, or `EmptyState preset="cancelled"` |
| No access to the app's core data | `EmptyState` with the `no-permission` preset |
| Data hidden by a policy condition | `no-result`: "No [entity] available". Don't reveal that data exists |

Timing: show a progress indicator only after about 500 ms to 1 s, then keep it for at least 200 ms. Use one indicator per area. Load progressively: structure first, then slow parts.

`EmptyState` sizes: `large` for a full page, `default` for a section, `small` for tiles and tables (icon instead of illustration, no footer), `auto` to follow the container width (small below 700px, large from 1000px). Slots such as `EmptyState.Title` replace the text of the preset. `preset={{ reason: "no-result", context: "table" }}` picks a matching illustration (`generic`, `document`, `table`, `chart`, `query`).

## Data states component

```tsx
// ui/app/components/DataState.tsx
import React, { type ReactNode } from "react";
import { Button } from "@dynatrace/strato-components/buttons";
import { EmptyState, SkeletonText } from "@dynatrace/strato-components/content";
import { describeError, getMissingPermissions } from "../utils/errors";

type DataStateProps<T> = {
  data: T | undefined;
  error: unknown;
  isLoading: boolean;
  isEmpty: (data: T) => boolean;
  onRetry: () => void;
  /** Replaces the default "no results" state. */
  empty?: ReactNode;
  /** Replaces the default skeleton. */
  skeleton?: ReactNode;
  children: (data: T) => ReactNode;
};

export function DataState<T>({
  data,
  error,
  isLoading,
  isEmpty,
  onRetry,
  empty = <EmptyState preset="no-result" />,
  skeleton = <SkeletonText lines={5} />,
  children,
}: DataStateProps<T>) {
  if (error) {
    const missingPermissions = getMissingPermissions(error);
    if (missingPermissions.length > 0) {
      return <EmptyState preset={{ reason: "no-permission", missingPermissions }} />;
    }
    return (
      <div role="alert">
        <EmptyState preset="something-wrong">
          <EmptyState.Title>Couldn't load data</EmptyState.Title>
          <EmptyState.Details>{describeError(error)}</EmptyState.Details>
          <EmptyState.Actions>
            <Button onClick={onRetry}>Try again</Button>
          </EmptyState.Actions>
        </EmptyState>
      </div>
    );
  }
  // Keep existing data on screen during a refresh.
  if (data === undefined) {
    return isLoading ? <div aria-busy="true">{skeleton}</div> : null;
  }
  return <>{isEmpty(data) ? empty : children(data)}</>;
}
```

```tsx
// ui/app/pages/LogLevelsPage.tsx
// Required scopes: storage:logs:read, storage:buckets:read
import React from "react";
import { useDql } from "@dynatrace-sdk/react-hooks";
import { List } from "@dynatrace/strato-components/typography";
import { DataState } from "../components/DataState";

const QUERY = "fetch logs, from: now() - 2h | summarize count = count(), by: { loglevel }";

export const LogLevelsPage = () => {
  const { data, error, isLoading, refetch } = useDql({ query: QUERY });
  return (
    <DataState
      data={data}
      error={error}
      isLoading={isLoading}
      isEmpty={(result) => result.records.length === 0}
      onRetry={() => void refetch()}
    >
      {(result) => (
        <List>
          {result.records.map((record) => (
            <span key={String(record?.loglevel)}>
              {String(record?.loglevel)}: {String(record?.count)}
            </span>
          ))}
        </List>
      )}
    </DataState>
  );
};
```

Use the `no-permission` state only if the denied data is the core of the app. For one section among others, render the smaller variant in [Missing permissions](#missing-permissions). Rendering crashes need an error boundary as well; see `troubleshooting.md`.

## Error text from exceptions

SDK clients throw typed errors. The client packages export the same guards (`isClientRequestError`, `isApiGatewayError`); import them from a client that your app already uses. The platform's error envelope is `{ error: { code, message, details } }`, where `details` may contain `missingScopes`, `missingPermissions`, `constraintViolations`, `errorRef`, and `traceId`. Not every client types all of these: `client-document`, for example, has no `missingScopes` in its types, so read the field from the body as `unknown` and check it.

```ts
// ui/app/utils/errors.ts
import { isClientRequestError } from "@dynatrace-sdk/client-query";

/** Missing scopes and permissions of a 403 response; empty for other errors. */
export function getMissingPermissions(error: unknown): string[] {
  if (!isClientRequestError(error) || error.response.status !== 403) return [];
  const details = error.body?.error?.details;
  return [...new Set([...(details?.missingScopes ?? []), ...(details?.missingPermissions ?? [])])];
}

/** One or two sentences: what happened and what to do next. */
export function describeError(error: unknown): string {
  if (!isClientRequestError(error)) {
    return "Check your connection and try again.";
  }
  const ref = error.body?.error?.details?.errorRef;
  const suffix = ref ? ` Reference for support: ${ref}.` : "";
  switch (error.response.status) {
    case 400:
      return `The request isn't valid. Adjust your filters and try again.${suffix}`;
    case 401:
      return "Your session has expired. Reload the page to sign in again.";
    case 403:
      return `You don't have permission to view this data. Contact your admin.${suffix}`;
    case 404:
    case 410:
      return "This item doesn't exist anymore. Go back and refresh the list.";
    case 409:
      return "Someone else changed this item. Reload it and apply your changes again.";
    case 429:
    case 503:
      return "The service is busy. Wait a moment and try again.";
    default:
      return `The service reported a problem. Try again later.${suffix}`;
  }
}
```

For 429 and 503, wait for the `retry-after` header (seconds) before an automatic retry. For DQL syntax errors, show the server's message next to the editor: there it is the useful information.

## Missing permissions

Three scenarios with different rules:

**1. No access to the core of the app.** Use the built-in preset for a full page. It creates the title "You'll need some additional permissions to access [app name].", a copyable snippet for the admin (permissions, environment, app, user), and a Playground link. Don't build this yourself.

Fragment:

```tsx
<EmptyState
  size="large"
  preset={{
    reason: "no-permission",
    missingPermissions: ["storage:logs:read", "storage:buckets:read"],
    showPlaygroundLink: false, // if the app isn't available in Playground
  }}
/>
```

**2. A single action is denied.** Keep the control visible. Use `aria-disabled`, not `disabled`, so that keyboard users can reach the explanation.

```tsx
// ui/app/components/PermissionButton.tsx
import React, { useState, type ReactNode } from "react";
import {
  getAppName,
  getCurrentUserDetails,
  getEnvironmentId,
} from "@dynatrace-sdk/app-environment";
import { Button } from "@dynatrace/strato-components/buttons";
import { CodeSnippet } from "@dynatrace/strato-components/content";
import { Flex } from "@dynatrace/strato-components/layouts";
import { Modal, Tooltip } from "@dynatrace/strato-components/overlays";
import { Paragraph } from "@dynatrace/strato-components/typography";

type PermissionButtonProps = {
  /** Empty if the user may run the action. */
  missingPermissions: string[];
  onClick: () => void;
  children: ReactNode;
};

export const PermissionButton = ({
  missingPermissions,
  onClick,
  children,
}: PermissionButtonProps) => {
  const [showDetails, setShowDetails] = useState(false);

  if (missingPermissions.length === 0) {
    return <Button onClick={onClick}>{children}</Button>;
  }
  return (
    <>
      <Tooltip text="You need additional permissions. Select for details.">
        {/* aria-disabled doesn't block onClick, which is what we need here */}
        <Button aria-disabled onClick={() => setShowDetails(true)}>
          {children}
        </Button>
      </Tooltip>
      <Modal
        title="Additional permissions needed"
        show={showDetails}
        onDismiss={() => setShowDetails(false)}
      >
        <Flex flexDirection="column" gap={16}>
          <Paragraph>Send these details to your admin to request access.</Paragraph>
          <CodeSnippet showLineNumbers={false} size="condensed">
            {permissionRequest(missingPermissions)}
          </CodeSnippet>
        </Flex>
      </Modal>
    </>
  );
};

function permissionRequest(missingPermissions: string[]) {
  const user = getCurrentUserDetails();
  return [
    `Missing permissions: ${missingPermissions.join(", ")}`,
    `Environment: ${getEnvironmentId()}`,
    `App name: ${getAppName()}`,
    `User email: ${user.email}`,
    `User ID: ${user.id}`,
  ].join("\n");
}
```

The official checklist puts a **View details** button inside the tooltip and, elsewhere, forbids actions in tooltips. Opening the modal from the control itself avoids the conflict and works with the keyboard. If several controls on a page lack permissions, add one `MessageContainer variant="warning"` that lists all of them.

**3. Data is filtered by a policy condition.** Show "No [entity] available", identical to no data. Never mention that hidden data exists or which condition applies.

Check permissions up front to avoid failing requests; see `permissions-and-security.md`. A UI check is only for usability: the services enforce access.

## Which message component

| Component | Use | Not for |
| --- | --- | --- |
| Field message (`FormFieldMessages`) | Problem with one input | - |
| `MessageContainer` | Persistent information about the page or section. Critical ones get the role `alert` | Transient feedback |
| Toast (`showToast`) | Result of an action or background process. Info and success close after 8 s, warning and critical stay | Problems that need an immediate decision |
| `Modal` | Blocking problem or confirmation of a destructive action | Anything that can wait |
| `EmptyState` | An area has nothing to show | Failure while content is still visible |
| `HealthIndicator` | Ongoing status of an entity | Errors to act on |

`showToast` needs one `ToastContainer` in `App.tsx`. Base icons (`WarningIcon`, `CriticalIcon`) mean "needs attention"; the failed variants (`WarningFailedIcon`, `CriticalFailedIcon`) mean "process failed".

## Writing error messages

Say what happened, then what to do next. Keep technical codes as an addition, never as the whole message.

| Rule | Do | Don't |
| --- | --- | --- |
| Be specific | Passwords must be at least 16 characters. | Password is too short. |
| Plain words | Your query reached the data scan limit. Narrow the time range or add filters. | Query exceeded max scan bytes threshold. |
| No blame | Use a value between 1 and 100. | You entered an invalid value. |
| No drama, no excess apology | Couldn't save your changes. Try again later. | We're really sorry! An error occurred. |
| Action label is a verb | Retry | OK |

Summaries repeat the field messages word for word.

## Checklists

### AppHeader

- [ ] Present on every page, first element of the layout, imported from `/layouts`.
- [ ] Logo leads to the app's home and nothing else.
- [ ] Tabs only for two or more sections; the active one is marked.
- [ ] At most two app-wide actions, neutral (not accent), with a prefix icon.
- [ ] Settings button directly left of `HelpMenu`; `HelpMenu` is rightmost.
- [ ] Icon-only buttons have a tooltip and an `aria-label` with the same text.

### HelpMenu

- [ ] Strato `HelpMenu`, with unchanged icon, position, and item order.
- [ ] `whatsNew` and `about` are set. The version is shown automatically and follows SemVer.
- [ ] Recommended if they exist: `getStarted`, `documentation`, `keyboardShortcuts`, `playground` (direct link to this app), `feedback` (a channel that someone reads).
- [ ] Entries that don't apply are omitted, not disabled.

### Filtering

Applies to pages whose main content is Grail data. For five or fewer simple categories use `FilterBar`. Implementation: `filters.md`.

- [ ] Order: `SegmentSelector`, `FilterField` (or `FilterBar`, never both), `TimeframeSelector`, apply button. Directly above the data.
- [ ] `FilterField` changes apply only with the button or shortcut, never while typing.
- [ ] Before the first fetch nothing runs automatically. After it, segment and timeframe changes apply immediately.
- [ ] Invalid filter: run nothing and return the focus to `FilterField`.
- [ ] While loading, the button says Cancel. Canceling restores the previous results and shows a toast.
- [ ] Table cells offer "Filter by" and "Remove filters for"; already active filters are disabled.
- [ ] No result: `EmptyState` with a way to clear filters.
- [ ] Filters persist in the URL, or in the document for document apps.
- [ ] Segments and timeframe travel to other apps through `dt.segment` and `dt.timeframe` in intents.
- [ ] On narrow screens only `FilterField` shrinks; below tablet width it moves to its own row.
- [ ] No second search input for the same data.

### DataTable

Implementation: `tables.md`.

| Feature | Data-heavy table (logs, spans) | Structured list (hosts, configs) |
| --- | --- | --- |
| `sortable`, `resizable` | Yes | Yes |
| `columnOrdering`, `ColumnOrderSettings`, `HideColumn` | Yes | No |
| `LineWrap`, `DownloadData` in `DataTable.Toolbar` | Yes | No |
| `TableActionsMenu.CopyItem` as first cell action | Yes | Optional |
| `interactiveRows` | Always | If a row opens something |
| Search in `DataTable.TableActions` | Optional | Yes |

- [ ] A row click opens something on the same page (details panel, modal). Going to another page is a `Link` in a cell. Don't use `interactiveRows.link`.
- [ ] Row actions in `DataTable.RowActions`, bulk actions in `DataTable.SelectedRowsActions`.
- [ ] `data` and `columns` are memoized.
- [ ] Preview tables (few rows, link to the full view) skip toolbar and column settings.

### Accessibility

Rules are in `strato-foundations.md`. Minimum check:

- [ ] Complete the main task with the keyboard only.
- [ ] Every control has a name; every input a visible label.
- [ ] Both themes, 200% zoom, and 320px width work.
- [ ] No information by color or hover alone.
- [ ] Loading, errors, and results are announced (`role="alert"`, `role="status"`, `aria-busy`).

### App structure

- [ ] Shell: `PageLayout` with `Header`, `Content`, optional `Sidebar` (controls the content) and `Details` (more about the selection).
- [ ] Each page has a `TitleBar` and sets the page title.
- [ ] View state is in the URL; Back works; unknown routes show a not-found state.
- [ ] Cross-app links use intents or `AppLink`, not hard-coded URLs.

## Status and health

Five levels. Map your domain states to them; don't invent new ones.

| Level | Meaning | Color role | Shape |
| --- | --- | --- | --- |
| Ideal | Success, healthy | `success` | Circle, checkmark |
| Good | Informative, minor, in progress | `primary` | Circle, info |
| Neutral | Inactive, unknown, muted | `neutral` | Circle, slash |
| Warning | Potential issue | `warning` | Triangle |
| Critical | Failure, act now | `critical` | Diamond |

- Always combine color with text, icon, or shape. In charts use `Colors.Charts.Status.<Level>.Default`.
- Use `HealthIndicator` for a subtle status with label, `Chip` for a prominent tag.
- Place the status next to the heading or element that it describes. Show negative states first, and don't decorate everything that is healthy.
- Use a toast for a status change only if the user must know about it now.

## AI presence

Mark everything that generative or other AI produces. The umbrella name is "Dynatrace Intelligence"; "Davis AI" is the old name.

- **Trigger** that opens Assist: `Button` or `Menu.Item` with `AiIcon` as prefix, plus verb and object: "Explain problem".
- **Embedded insight** (finished result in your UI): `AiIcon` and a heading that names the outcome ("Root cause analysis", not "AI insights"), loading state, copy and thumbs feedback, timestamp with refresh, and **Continue in Assist**. Name the agent only if it isn't the default one. Don't add your own chat input.
- Generate insights on request or once ahead of time, and store them. Never on every page view, and never on home pages or dashboards.
- **Loading**: `AiLoadingIndicator` with an -ing verb and ellipsis: "Analyzing logs...".
- **AI feature label**: interactive `Chip` with `AiIcon` and the text "Intelligence".
- **Disclaimer** after a complete response, with this exact text: "Dynatrace Intelligence is an AI system. Verify before acting on important information." Link "Dynatrace Intelligence" to its documentation. It may be omitted in small areas that have the feature chip.
- AI unavailable: "Dynatrace Intelligence isn't enabled in this environment.", with the trigger visible but disabled. Failure: "We couldn't complete the analysis. Try again."

## Actions and wording

| Action | Label | Icon | Notes |
| --- | --- | --- | --- |
| Create a top-level item | New [item], or Create | `PlusIcon` | Not "Add new" or "Create new" |
| Add to an existing item | Add [item] | `PlusIcon` | Opposite of Remove |
| Destroy | Delete [item], Delete permanently | `DeleteIcon` | Confirm in a modal |
| Detach, reset | Remove [item], Clear [filters] | `XmarkIcon` | No confirmation |
| Copy an object | Duplicate | `DuplicateIcon` | Not "Clone" |
| To clipboard | Copy [link] | `CopyIcon` | Tooltip "Copied" |
| Change | Edit, Rename | `EditIcon` | Not "Modify" or "Update" |
| Persist | Save, Save changes | `SaveIcon` | Confirm leaving with unsaved changes |
| Export | Download [results] | `DownloadIcon` | Not "Export" |
| Give access | Share | `ShareIcon` | - |
| Mark | Favorite, Pin | `FavoriteIcon`, `PinIcon` | Opposites: Unfavorite, Unpin |

Writing checklist:

- American English, sentence case everywhere (also buttons and headings), Oxford comma.
- No closing punctuation, question marks, or -ing verbs in headings and buttons. Full sentences end with a period.
- Common contractions ("can't", "isn't"), active voice, digits for numbers, no emoji, no idioms.
- Dynatrace product names as in the official documentation. Spell out other acronyms on first use.
- Items in a group are phrased alike. Links describe their target.
- Text must be ready for translation: don't build sentences from fragments, and allow for longer text.

## Guidance and onboarding

Start with an obvious UI, then pick the lightest help that works: `Tooltip` (names an action, truncated text), `InformationOverlay` (explains an element), `TerminologyOverlay` (defines a term), `FeatureHighlight` (points to one new feature), `Microguide` (a tour of a few steps), dismissible card (announces something not visible). Critical information never belongs in a tooltip. All guidance can be dismissed and reopened from the `HelpMenu`.

## Anti-patterns

- Spinner that replaces content the user was reading during a refresh.
- Error state for an empty result, or an empty result that hides an error.
- "Something went wrong" without a next step, raw JSON, or a bare status code.
- Hidden buttons for missing permissions without any explanation.
- Row click that leaves the page; `onClick` navigation where a link belongs.
- Cards in cards, several accent buttons per view, status colors as decoration.
- Custom header, help menu, date picker, table, or modal where Strato has one.
- Own theme switch, hard-coded colors, or fixed pixel widths for content.

## Sources

- https://developer.dynatrace.com/design/patterns/ (ai-presence, app-structure, common-actions, error-messages, filtering, loading-saving, status-and-health)
- https://developer.dynatrace.com/design/foundations/content-checklist/, /guided-interaction/, /accessibility/
- https://developer.dynatrace.com/design/components/content/EmptyState/, /MessageContainer/
- https://developer.dynatrace.com/develop/platform-services/core-concepts/error-handling/
- Experience Standards bundled with the official Dynatrace App Development MCP server (AppHeader, HelpMenu, Filtering, DataTable, MissingPermissions, Accessibility)

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1, `@dynatrace-sdk/react-hooks` 1.15.4, `@dynatrace-sdk/app-environment` 1.1.6.
