# Buttons, content, overlays, notifications, editors, typography

Which Strato component to use for actions, messages, status, loading, dialogs, code, and text, with correct snippets for the ones that need more than a glance. Full prop lists: `strato-api/<Component>.md`.

## Contents

[Where components live](#where-components-live) | [Buttons](#buttons) | [Messages and status](#messages-and-status) | [Empty states](#empty-states) | [Loading and progress](#loading-and-progress) | [Dialogs and overlays](#dialogs-and-overlays) | [Toasts and notification settings](#toasts-and-notification-settings) | [Help and onboarding](#help-and-onboarding) | [AI content](#ai-content) | [Other content](#other-content) | [Editors and code](#editors-and-code) | [Typography and links](#typography-and-links) | [Accessibility rules](#accessibility-rules) | [Sources](#sources)

## Where components live

Everything here is in the stable package `@dynatrace/strato-components` (3.20.1). `@dynatrace/strato-components-preview` is **deprecated** and only re-exports the same names. Some components are easy to miss:

| Component | Subpath |
|---|---|
| `FeedbackButton`, `FeedbackThumbs`, `InlineButton`, `NotifyButton`, `RunQueryButton` | `/buttons` |
| `Video`, `AiResponse`, `AiLoadingIndicator`, `ReleasePhaseIndicator`, `Microguide` | `/content` |
| `Combobox`, `SecretInput`, `SelectionCards`, `NumberInputV2` | `/forms`, see `forms.md` |
| `SpaceSelector`, `SegmentSelector` | `/filters`, see `filters.md` |
| `ResponsiveGrid` | `/layouts`, see `layout-and-navigation.md` |
| Stepper (`createStepper`) | `/navigation`, see `layout-and-navigation.md` |

## Buttons

| Action | Component |
|---|---|
| Trigger an action | `Button` |
| Action inside a sentence ("Show more") | `InlineButton` |
| Run or cancel a query | `RunQueryButton` with `queryState` |
| Continue in another Dynatrace app | `IntentButton`, see `intents.md` |
| Go to a page in this app | `Link`, not a button |
| Go to an external page | `ExternalLink` |
| Collect feedback on a feature | `FeedbackButton` (text), `FeedbackThumbs` (rating) |
| Subscribe to changes of a resource | `NotifyButton` |

`Button` rules:

- `variant`: `default`, `emphasized`, `accent`. `color`: `neutral`, `primary`, `success`, `warning`, `critical`. The main action is `variant="accent" color="primary"`, once per view. A destructive action is `color="critical"`.
- `type` defaults to `'button'`. Set `type="submit"` in forms.
- `loading` blocks interaction and keeps the focus. Prefer it to disabling the button during a request.
- Avoid disabled buttons, above all submit buttons. If one is needed, `aria-disabled` keeps it focusable, but `onClick` still fires: check the condition in the handler.
- An icon-only button needs an `aria-label`. Put the icon into `Button.Prefix`.
- `FeedbackButton`, `FeedbackThumbs`, and `IntentButton` work only in the AppShell, not in isolated tests. Give the feedback components a stable `featureName` without IDs (required for `FeedbackThumbs`), and users need the right `app-engine:apps:run` for the Hub app.
- The query state while running is `'loading'`. The documentation prose says `running`; use the typed value.

```tsx
// ui/app/components/SaveBar.tsx
import React from 'react';
import { Button, FeedbackThumbs, InlineButton } from '@dynatrace/strato-components/buttons';
import { Flex } from '@dynatrace/strato-components/layouts';
import { Paragraph } from '@dynatrace/strato-components/typography';
import { DeleteIcon } from '@dynatrace/strato-icons';

type Props = { saving: boolean; onSave: () => void; onDelete: () => void; onReset: () => void };

export const SaveBar = ({ saving, onSave, onDelete, onReset }: Props) => (
  <Flex alignItems="center" gap={8}>
    <Button variant="accent" color="primary" loading={saving} onClick={onSave}>
      Save
    </Button>
    <Button color="critical" aria-label="Delete rule" onClick={onDelete}>
      <Button.Prefix>
        <DeleteIcon />
      </Button.Prefix>
    </Button>
    <Paragraph>
      You have unsaved changes. <InlineButton onClick={onReset}>Discard</InlineButton>
    </Paragraph>
    <FeedbackThumbs featureName="Rule editor" aria-label="Rate the rule editor" />
  </Flex>
);
```

## Messages and status

| Situation | Component |
|---|---|
| Lasting message about the page or section | `MessageContainer` |
| Short feedback after an action | `showToast` |
| Validation of an input | `FormFieldMessages`, see `forms.md` |
| Nothing to show | `EmptyState` |
| Health of an object | `HealthIndicator` |
| Category or short state label | `Chip`, many: `ChipGroup` |
| Release phase of a feature | `ReleasePhaseIndicator`; for the whole app `releasePhase` on `AppHeader.Logo` |

```tsx
// ui/app/components/ConnectionStatus.tsx
import React from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { Chip, HealthIndicator, MessageContainer } from '@dynatrace/strato-components/content';
import { Flex } from '@dynatrace/strato-components/layouts';

export const ConnectionStatus = ({ ok, onRetry }: { ok: boolean; onRetry: () => void }) => (
  <Flex flexDirection="column" gap={16}>
    <Flex alignItems="center" gap={8}>
      <HealthIndicator status={ok ? 'ideal' : 'critical'}>
        <HealthIndicator.Label>{ok ? 'Connected' : 'Disconnected'}</HealthIndicator.Label>
      </HealthIndicator>
      <Chip>
        <Chip.Key>Region</Chip.Key>eu-west
      </Chip>
    </Flex>
    {!ok && (
      <MessageContainer variant="critical">
        <MessageContainer.Prefix />
        <MessageContainer.Title>Connection lost</MessageContainer.Title>
        <MessageContainer.Description>New data can't be loaded.</MessageContainer.Description>
        <MessageContainer.Actions>
          <Button onClick={onRetry}>Try again</Button>
        </MessageContainer.Actions>
      </MessageContainer>
    )}
  </Flex>
);
```

- `MessageContainer` variants: `neutral`, `primary`, `success`, `warning`, `critical`. `onDismiss` adds a close button; you keep the state.
- `HealthIndicator` status: `ideal`, `good`, `neutral`, `warning`, `critical`. `visual` is `'shape'` (default, always with a label) or `'icon'` (for the main status, about once per view). Without a label, set `aria-label`.
- `Chip` variants are `emphasized` (default) and `accent`; the maximum width is 250 px by default. Chips show state. For an interactive chip use `as={Button}`, and `Chip.DeleteButton` to remove one.
- Never communicate a status by color alone.

## Empty states

`EmptyState` has presets with title, details, and illustration. Slots that you pass replace the preset text.

| `reason` | Use when |
|---|---|
| `create-new` | The user has not created anything |
| `something-missing` | Setup is not complete |
| `no-result` | A filter or query found nothing |
| `something-wrong` | Loading failed |
| `cancelled` | The user cancelled the query |
| `no-permission` | The user cannot use the app at all; takes `missingPermissions` |

```tsx
// ui/app/components/RulesEmpty.tsx
import React from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { EmptyState } from '@dynatrace/strato-components/content';

export const RulesEmpty = ({ onCreate }: { onCreate: () => void }) => (
  <EmptyState preset={{ reason: 'create-new', context: 'table' }}>
    <EmptyState.Title>No rules yet</EmptyState.Title>
    <EmptyState.Actions>
      <Button variant="accent" color="primary" onClick={onCreate}>
        Create rule
      </Button>
    </EmptyState.Actions>
  </EmptyState>
);

export const AppNoPermission = () => (
  <EmptyState preset={{ reason: 'no-permission', missingPermissions: ['storage:logs:read'] }} />
);
```

`context` is `'generic'` (default), `'chart'`, `'document'`, `'table'`, or `'query'`. If content is still on screen and only an action failed, show a message instead of an empty state.

## Loading and progress

| Situation | Component |
|---|---|
| First load, most of the page | `Skeleton`, `SkeletonText` |
| One section loads | `ProgressCircle` |
| Saving or uploading | `ProgressBar` (with `value` if you know it) |
| Table or chart loads | Their `loading` prop |
| AI output is pending | `AiLoadingIndicator` |

Without `value`, the progress components are indeterminate. If `value` is not a percentage, set `aria-valuetext`. A `ProgressCircle` without text needs an `aria-label`.

## Dialogs and overlays

| Need | Component |
|---|---|
| Confirm a critical action, short focused task | `Modal` |
| Larger task on top of the page, editing a query or settings | `Sheet` |
| Details next to a table, page stays usable | `PageLayout.Details`, see `layout-and-navigation.md` |
| Actions menu | `Menu`, see `layout-and-navigation.md` |
| Name of an icon button, one short sentence | `Tooltip` |
| Longer help or a link | `InformationOverlay` |
| Definition of a term | `TerminologyOverlay` |
| Own popover | `Overlay` with `useOverlayWithTrigger` |

```tsx
// ui/app/components/DeleteRuleModal.tsx
import React, { useState } from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { Flex } from '@dynatrace/strato-components/layouts';
import { showToast } from '@dynatrace/strato-components/notifications';
import { Modal } from '@dynatrace/strato-components/overlays';
import { Paragraph } from '@dynatrace/strato-components/typography';

type Props = { name: string; show: boolean; onClose: () => void; onDelete: () => Promise<void> };

export const DeleteRuleModal = ({ name, show, onClose, onDelete }: Props) => {
  const [deleting, setDeleting] = useState(false);

  const confirm = async () => {
    setDeleting(true);
    try {
      await onDelete();
      showToast({ type: 'success', title: 'Deleted rule' });
      onClose();
    } catch {
      showToast({ type: 'critical', title: "Couldn't delete rule", message: 'Try again later.' });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <Modal
      title={`Delete ${name}`}
      size="small"
      show={show}
      onDismiss={onClose}
      footer={
        <Flex justifyContent="flex-end" gap={8}>
          <Button onClick={onClose}>Cancel</Button>
          <Button variant="accent" color="critical" loading={deleting} onClick={confirm}>
            Delete
          </Button>
        </Flex>
      }
    >
      <Paragraph>This rule will be permanently deleted. You can't undo this action.</Paragraph>
    </Modal>
  );
};
```

- `Modal` and `Sheet` are controlled: `show` plus `onDismiss`. In `onDismiss`, set `show` to `false`.
- Give each of them a focusable element and a `title`; a `Sheet` without `title` needs `aria-label`.
- `Modal` has `dismissible` (default `true`: Escape and backdrop click) and `size` (default `medium`). Set `dismissible={false}` while unsaved input would be lost.
- `Sheet` places `actions` at the top right, and calls `onDismiss` only for Escape. Add your own close button to `actions`.
- The trigger of a `Tooltip` must be interactive. Screen readers do not read the tooltip by default: the trigger needs `aria-label` or a link through `id` and `aria-describedby`. Do not put links, formatting, or required information into a tooltip.

Own popover:

```tsx
// ui/app/components/LegendPopover.tsx
import React from 'react';
import { Button } from '@dynatrace/strato-components/buttons';
import { useMergeRefs } from '@dynatrace/strato-components/core';
import { Flex } from '@dynatrace/strato-components/layouts';
import { Overlay, useOverlayWithTrigger } from '@dynatrace/strato-components/overlays';
import { Paragraph } from '@dynatrace/strato-components/typography';

export const LegendPopover = () => {
  const { targetRef, triggerRef, overlayRef, overlayState, overlayProps, overlayTriggerProps } =
    useOverlayWithTrigger({ placement: 'bottom-start', offset: 8 });
  const ref = useMergeRefs([triggerRef, targetRef]);

  return (
    <>
      <Button ref={ref} {...overlayTriggerProps}>
        Show legend
      </Button>
      <Overlay ref={overlayRef} isOpen={overlayState.isOpen} overlayProps={overlayProps}>
        <Flex padding={8}>
          <Paragraph>Red cells exceed the limit.</Paragraph>
        </Flex>
      </Overlay>
    </>
  );
};
```

Set `trapFocus: true` only if the overlay always contains a focusable element.

## Toasts and notification settings

Render one `<ToastContainer />` in `App.tsx`, then call `showToast({ title, message, type, actions })` from anywhere in the UI.

| `type` | Closes | ARIA role |
|---|---|---|
| `info` (default), `success` | After 8 seconds | `status` |
| `warning` | By the user | `status` |
| `critical` | By the user | `alert` |

- `showToast` returns an ID for `dismissToast(id)`; `dismissAllToasts()` closes all. Pass your own `id` to prevent duplicates.
- At most five toasts are visible; others wait in a queue. Position is `bottom-left` by default.
- Titles: at most five words, past tense ("Deleted rule"), errors start with "Couldn't", no end punctuation. At most one action.
- Do not use a toast for form validation, for lasting problems, or for effects that the user sees anyway.

`NotifyButton` and `NotificationSettings` let users subscribe to e-mail notifications for a resource or an event query. The hook `useNotificationSettingsMenuItem` puts the same into a `Menu`. The component calls `@dynatrace-sdk/client-notification-v2`, whose operations need `notification:notifications:read` and `notification:notifications:write`. The component pages do not list scopes, so test this in your environment. See `sdk-api/client-notification-v2.md` for the resource types.

## Help and onboarding

- `InformationOverlay`: put the text into `InformationOverlay.Content`. The default trigger is an icon; add `aria-label` if you use an own trigger without text.
- `TerminologyOverlay`: `Trigger` (the term) and `Description`. Works inline in a `Paragraph`.
- `FeatureHighlight` points at one element. `Microguide` has several `Step`s in a corner of the page. Both are controlled with `open` and `onClose` and have no trigger. Show a `FeatureHighlight` once and one at a time; keep a `Microguide` to five steps and let users skip it. Store that the user has seen them, see `storage-and-state.md`. Visuals: 400 x 250 px.
- `KeyboardShortcutTooltip keys="mod+S"` shows a shortcut; `mod` is Command on macOS and Control elsewhere. It does not register the shortcut.

## AI content

- `AiResponse` renders Markdown and animates it. `responseState`: `streaming` (default) while text arrives, then `complete`; `static` for text that is available at once.
- `customCodeBlockRenderers` maps a fence language to your component, for example to render a chart. Keep the map stable with `useMemo`. Wait for `isComplete` before you parse the code.
- Treat model output as untrusted: validate parsed JSON, and do not run generated DQL without the user's action.

## Other content

| Component | Notes |
|---|---|
| `Accordion` | `Accordion.Section id`, `.SectionLabel`, `.SectionContent`. The header is interactive by default: do not nest buttons in the label |
| `Markdown` | Read-only. Children must be a string. Override elements with `customComponentMappings` |
| `ExpandableText` | Inline "Show more" for long text |
| `Avatar`, `AvatarGroup` | For people only, not for hosts or services. Avatar needs `abbreviation`; the group shows at most five, the rest go into a menu |
| `Video` | One source. Set `poster`, `width`, `height`; captions through `Video.Track`; `lightbox={{ title }}` opens a modal |

## Editors and code

| Need | Component |
|---|---|
| Edit DQL | `DQLEditor` |
| Edit JSON, YAML, TypeScript, and so on | `CodeEditor` |
| Show a code block | `CodeSnippet` |
| Show code in a sentence | `Code` |
| Filter without knowledge of DQL | `FilterField`, see `filters.md` |

```tsx
// ui/app/components/QueryAndConfig.tsx
import React, { useMemo, useState } from 'react';
import { CodeSnippet } from '@dynatrace/strato-components/content';
import { CodeEditor, DQLEditor } from '@dynatrace/strato-components/editors';
import { FormField, FormFieldMessages, Label } from '@dynatrace/strato-components/forms';
import { Flex } from '@dynatrace/strato-components/layouts';

export const QueryAndConfig = ({ curl }: { curl: string }) => {
  const [query, setQuery] = useState('fetch logs | limit 10');
  const [config, setConfig] = useState('{}');

  // A new array on each render would redraw the diagnostics.
  const diagnostics = useMemo(
    () =>
      config.trim() === ''
        ? [{ from: 0, to: 0, message: 'Add a configuration', severity: 'error' as const }]
        : undefined,
    [config],
  );

  return (
    <Flex flexDirection="column" gap={16}>
      <FormField required>
        <Label>Query</Label>
        <DQLEditor value={query} onChange={setQuery} placeholder="Add DQL">
          <DQLEditor.ActionsMenu />
        </DQLEditor>
        <FormFieldMessages />
      </FormField>
      <CodeEditor
        aria-label="Configuration"
        language="json"
        value={config}
        onChange={setConfig}
        diagnostics={diagnostics}
      />
      <CodeSnippet language="bash" maxHeight={200}>
        {curl}
        <CodeSnippet.ActionsMenu>
          <CodeSnippet.Copy />
        </CodeSnippet.ActionsMenu>
      </CodeSnippet>
    </Flex>
  );
};
```

- Both editors: Enter starts editing, Escape leaves it. `fullHeight` needs a parent with a definite height. `readOnly` disables editing.
- `DQLEditor` has autocomplete and validation against the environment. "Format query" appears only if the optional package `@dynatrace-sdk/dqlint` is installed.
- `CodeEditor` checks JSON on its own. Passing `diagnostics` turns the built-in JSON check off.
- `CodeSnippet`: `allowCopy`, `showCopyAction`, and the top-level `onCopy` are deprecated. Use `CodeSnippet.ActionsMenu` with `CodeSnippet.Copy` or `CodeSnippet.Download`.

## Typography and links

- `Heading level={2}` sets the look and the tag; `as="h3"` changes only the tag. Do not skip heading levels.
- `Paragraph` for blocks (`maxLines` truncates), `Text` for inline text without meaning, `Strong` and `Emphasis` for meaning, `Code` for inline code, `List` (`ordered`), `Blockquote`, `Highlight` (`term`) for search matches, `Strikethrough`.
- `TextEllipsis` truncates at `start`, `middle`, or `end`. `middle` is slower. Wrap it in a `Tooltip` that is enabled through `onTextOverflow`.
- In-app links use the router: `<Link as={RouterLink} to="/rules">`. A plain `href` reloads the app frame. Links to other Dynatrace apps are intents. The link text names the destination, never "here" or "more". `ExternalLink` opens a new tab; use it for everything outside this environment.

## Accessibility rules

- Icon-only trigger: set `aria-label` and show the same text in a `Tooltip`. With visible text, do not add an `aria-label`.
- Overlays, menus, and selectors manage focus themselves: into the content on open, back to the trigger on close. Do not override it. `Accordion` and `ExpandableText` leave the focus on the trigger.
- Wrap `AiLoadingIndicator` in an element with `role="status"` and `aria-live="polite"`.
- Each avatar in an `AvatarGroup` needs the full name as `aria-label` and as tooltip.
- Do not nest interactive elements.

## Sources

- https://developer.dynatrace.com/design/components/ (sections buttons, content, overlays, notifications, editors, typography)

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1 and `@dynatrace/strato-components-preview` 3.4.1.
