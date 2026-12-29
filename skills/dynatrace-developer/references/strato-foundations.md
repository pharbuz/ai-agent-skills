# Strato foundations

Answers: which Strato package and subpath to import from, how `AppRoot` and theming work, which design token to pick, and which icons, typography components, responsive hooks, and accessibility rules to apply.

## Contents

- [Packages and imports](#packages-and-imports)
- [AppRoot](#approot)
- [Design tokens](#design-tokens)
- [Color tokens](#color-tokens)
- [Spacing, borders, shadows, elevation, breakpoints, motion](#spacing-borders-shadows-elevation-breakpoints-motion)
- [Theming and dark mode](#theming-and-dark-mode)
- [Typography](#typography)
- [Icons](#icons)
- [Responsive hooks](#responsive-hooks)
- [Focus, overlay, and utility hooks](#focus-overlay-and-utility-hooks)
- [Interaction states](#interaction-states)
- [Accessibility essentials](#accessibility-essentials)
- [React code style](#react-code-style)
- [Sources](#sources)

## Packages and imports

| Package | Content | Import form |
| --- | --- | --- |
| `@dynatrace/strato-components` | All UI components and hooks | Category subpath, named import |
| `@dynatrace/strato-design-tokens` | Tokens as CSS variables | Token-family subpath, default import |
| `@dynatrace/strato-icons` | Functional icons | Package root, named import |
| `@dynatrace/strato-geo` | Maps, see `geo-maps.md` | Package root |
| `@dynatrace/strato-components-preview` | **Deprecated**. Re-exports `strato-components` | Replace with `@dynatrace/strato-components/<category>` |

Categories of `@dynatrace/strato-components`: `buttons`, `charts`, `content`, `core`, `editors`, `filters`, `forms`, `layouts`, `navigation`, `notifications`, `overlays`, `tables`, `typography`.

Rules:

- Never import from the root of `strato-components` or `strato-design-tokens`. The template's ESLint config blocks it, and it hurts bundle size.
- Don't use exports that start with an underscore (`_Form`, `_useForm`, `_isFocusable`, ...). They are internal and can change in any release.
- Look up props in `strato-api/<Component>.md` before you write JSX. If a component isn't there, it doesn't exist in the verified version.
- Update Strato with `npx dt-app update`. Strato packages are released together, so update them together.

## AppRoot

`AppRoot` from `@dynatrace/strato-components/core` must wrap the whole app exactly once. It provides overlay containers, global styles, theme detection, and the user's language (English is the fallback). Without it, overlays, theming, and translations fail.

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

Toasts need one `ToastContainer` from `@dynatrace/strato-components/notifications` as well. Render it once in `App.tsx`; `AppRoot` doesn't add it.

## Design tokens

Use tokens only when you build something Strato has no component for. Component props (`variant`, `color`, `elevation`, `gap`) come first, tokens second, hard-coded CSS never.

```tsx
// ui/app/components/ScoreCard.tsx
import React from "react";
import Borders from "@dynatrace/strato-design-tokens/borders";
import BoxShadows from "@dynatrace/strato-design-tokens/box-shadows";
import Colors from "@dynatrace/strato-design-tokens/colors";
import Spacings from "@dynatrace/strato-design-tokens/spacings";
import { Heading, Text } from "@dynatrace/strato-components/typography";

type ScoreCardProps = { title: string; score: number };

export const ScoreCard = ({ title, score }: ScoreCardProps) => (
  <section
    style={{
      padding: Spacings.Size24,
      background: Colors.Background.Surface.Default,
      color: Colors.Text.Neutral.Default,
      borderRadius: Borders.Radius.Surface.Default,
      boxShadow: BoxShadows.Surface.Raised.Rest,
    }}
  >
    <Heading level={3}>{title}</Heading>
    <Text>{score} points</Text>
  </section>
);
```

For exactly this case, prefer `<Surface elevation="raised">` (see `layout-and-navigation.md`).

Families and import paths:

| Default import | Subpath | Use for |
| --- | --- | --- |
| `Colors` | `/colors` | Text, icon, background, border, chart colors |
| `Spacings` | `/spacings` | `gap`, `margin`, `padding` only |
| `Borders` | `/borders` | Radius, width, style |
| `Typography` | `/typography` | Font values when no typography component fits |
| `BoxShadows` | `/box-shadows` | Depth of custom surfaces |
| `Elevations` | `/elevations` | `z-index` |
| `Breakpoints` | `/breakpoints-js` (numbers) | Media and container queries in JS |
| `Animations` | `/animations` | Duration and easing |

Token values are CSS variables such as `var(--dt-spacings-size-16, 16px)`, so colors and shadows follow the theme automatically. They work in `style`, CSS, and SVG, but not where code needs the raw value: canvas drawing, arithmetic, or media queries. For those, `/breakpoints-js`, `/animations-js`, `/easings-js`, and `/timings-js` export plain numbers.

**Gotcha**: never put a token from `/breakpoints` into `useBreakpoint` or `@media`. Browsers don't resolve `var()` in media queries, so the query silently never matches. Use `/breakpoints-js` and append `px`.

## Color tokens

Name structure: `Colors.<Property>.<Element or role>.<Emphasis><State>`. The property must match the CSS property: a `Text` token for `color`, an `Icon` token for icons, a `Background` token for `background`, a `Border` token for borders. Mixing them breaks contrast guarantees.

| Group | Roles | Leaves |
| --- | --- | --- |
| `Colors.Text.*`, `Colors.Icon.*` | `Neutral`, `Primary`, `Success`, `Warning`, `Critical` | `Default`, `DefaultHover`, `DefaultActive`, `Disabled`; `Neutral` also has `Subdued`, `SubduedHover`, `SubduedActive` |
| `Colors.Text.<Role>.OnAccent`, same for `Icon`, `Border` | same roles | `Default`, `DefaultHover`, `DefaultActive`, `Disabled` |
| `Colors.Border.*` | same roles | `Default*`, `Accent*`, `Disabled`; `Neutral` also has `Subdued*` |
| `Colors.Background.Base` | - | `Default` |
| `Colors.Background.Surface` | - | `Default`, `Backdrop`, `BackdropEmbedded` |
| `Colors.Background.Container.<Role>` | same roles | `Default`, `Emphasized`, `Accent`; `Neutral` also has `Subdued` |
| `Colors.Background.Field.<Role>` | same roles | `Default*`, `Emphasized*`, `Accent*`, `Disabled` |
| `Colors.Charts.*` | See `charts.md` | Data visualization only |
| `Colors.Theme.*` | Raw palette | Don't use directly |

`*` means the plain name plus its `Hover` and `Active` variants, for example `Accent`, `AccentHover`, `AccentActive`.

How to choose:

1. Pick the element by nesting: `Base` (app canvas) > `Surface` (cards, panels, overlays) > `Container` (sections in a surface) > `Field` (controls). An element never contains another element of its own kind.
2. Pick the role by meaning: `Primary` = brand or main action, `Success` = ideal, `Warning` = potential issue, `Critical` = failure or destructive. Everything else is `Neutral`.
3. Pick emphasis by hierarchy: `Default` first, `Emphasized` when it must stand out, `Accent` for the single strongest element.
4. On an `Accent` background, use the `OnAccent` text, icon, and border tokens of the same role.

Contrast that the tokens are designed for: text and icon tokens at least 4.5:1, background and border tokens at least 3:1. Status colors in charts use `Colors.Charts.Status.{Ideal,Good,Neutral,Warning,Critical}.Default`.

## Spacing, borders, shadows, elevation, breakpoints, motion

**Spacings**: `Spacings.Size0`, `2`, `4`, `6`, `8`, `12`, `16`, `20`, `24`, `28`, `32`, `36`, `40`, `48`, `56`, `64` (px). `Flex` and `Grid` take the number directly: `gap={16}`. Don't use spacing tokens for width or height.

| Distance | Value |
| --- | --- |
| Between groups or page sections | 32 |
| Default between elements | 16 |
| Closely related elements | 8 |
| Heading and its subtitle, related text | 4 |
| Outer page inset | 48 or more, 16 when dense |
| Surface padding | 24, 16 when dense |
| Container padding | 16 |
| Field padding | 12 or less |

**Borders**: `Borders.Radius.Surface` (`Default` 12, `Subdued` 9), `.Container` (`Default` 9, `Subdued` 6), `.Field` (`Default` 6, `Subdued` 3, `Emphasized` 9999px pill). `Borders.Width.Default` 1px, `.Emphasized` 2px. `Borders.Style.Default` solid, `.Dashed`. A nested element has a smaller radius than its parent.

**Box shadows**: `BoxShadows.Surface.{Flat,Raised,Floating}.{Rest,Hover,Active,Drag}` and `BoxShadows.Field.<Role>.Emphasized.{Rest,Hover,Active}`.

**Elevations** (z-index): `Default` 1, `Sticky` 10, `Overlay` 20, `Notification` 1999999999. For stacked custom overlays use `useOverlayStacking` instead of adding numbers.

**Breakpoints** (px): `Breakpoints.Max.Mobile` 640, `Min.Tablet` 641, `Max.Tablet` 960, `Min.Desktop` 961, `Max.Desktop` 1920, `Min.Widescreen` 1921. Support a viewport of 320px and up.

**Animations**: `Animations.<Kind>.Duration.{Fast,Base,Slow}` and `.Easing` for `Open`, `Close`, `SlideIn`, `SlideOut`, `FadeIn`, `FadeOut`, `ExpandCollapse`, `Move`, `Rescale`, `StaggeredMotion`; `Hover` has only `Duration.Base`. Respect `prefers-reduced-motion` in custom animations.

## Theming and dark mode

- Strato components and tokens switch with the platform theme. There is nothing to configure, and you must not add your own theme toggle: the user sets the theme in the platform.
- Hard-coded colors, inline SVG with fixed fills, and raster images are the usual dark-mode bugs. Test both themes.
- `useCurrentTheme()` returns `'light'` or `'dark'`. Use it only for assets or third-party libraries that can't consume CSS variables.

```tsx
// ui/app/components/ThemedIllustration.tsx
import React from "react";
import { useCurrentTheme } from "@dynatrace/strato-components/core";

export const ThemedIllustration = () => {
  const theme = useCurrentTheme();
  return (
    <img
      src={theme === "dark" ? "./assets/setup-dark.png" : "./assets/setup.png"}
      alt="Agent sends data to the environment"
    />
  );
};
```

Static files live in `ui/assets` and are referenced as `./assets/...`.

## Typography

Import from `@dynatrace/strato-components/typography`. Never style raw `h1` or `p` tags.

| Need | Component |
| --- | --- |
| Page and section headings | `Heading` with `level={1..6}`. One level 1 per page, don't skip levels |
| Inline or block text | `Text` (`textStyle`, `as`), `Paragraph` for blocks |
| Emphasis | `Strong`, `Emphasis`, `Strikethrough`, `Code`, `Blockquote`, `List` |
| Link inside Dynatrace | `Link` (`as={RouterLink} to` for in-app routes) |
| Link outside Dynatrace | `ExternalLink` |
| Highlighted search match | `Highlight` |
| Truncated text | `TextEllipsis` with `truncationMode="start" \| "middle" \| "end"` |

Truncate only when the full value stays reachable, and never truncate the part that distinguishes items: use `middle` or `start` for IDs and paths. `Typography` tokens (`Typography.Text.Small.Default.Size`, `Typography.Heading.Level2.Family`, ...) are for custom elements only.

## Icons

```tsx
// ui/app/components/IconExamples.tsx
import React from "react";
import { Button } from "@dynatrace/strato-components/buttons";
import { Flex } from "@dynatrace/strato-components/layouts";
import { Tooltip } from "@dynatrace/strato-components/overlays";
import { DeleteIcon, PlusIcon } from "@dynatrace/strato-icons";

type IconExamplesProps = { onAdd: () => void; onDelete: () => void };

export const IconExamples = ({ onAdd, onDelete }: IconExamplesProps) => (
  <Flex gap={8}>
    {/* Text and icon: the icon is decorative, no aria-label */}
    <Button onClick={onAdd}>
      <Button.Prefix>
        <PlusIcon />
      </Button.Prefix>
      Add target
    </Button>
    {/* Icon only: aria-label and Tooltip with the same text */}
    <Tooltip text="Delete target">
      <Button onClick={onDelete} aria-label="Delete target">
        <Button.Prefix>
          <DeleteIcon />
        </Button.Prefix>
      </Button>
    </Tooltip>
  </Flex>
);
```

- `size`: `'default'` 20px, `'small'` 16px, `'large'` 32px, or a custom px value. Icons inherit `currentColor`; use `Colors.Icon.*` to color them.
- A prefix icon clarifies the label. A suffix icon announces extra behavior (menu, external target).
- Fixed meanings: `PlusIcon` new or add, `DeleteIcon` delete, `XmarkIcon` remove, clear, or close, `EditIcon` edit or rename, `SettingIcon` app settings, `ExternalLinkIcon` leaves Dynatrace, `AiIcon` generative AI. Arrows mean navigation or trends, chevrons mean expand or previous/next.
- Check that an icon exists before you import it: `grep -o "XmarkIcon" node_modules/@dynatrace/strato-icons -r | head -1`. The name is `XmarkIcon`; `XMarkIcon`, which appears in some guidance, is wrong.
- App icons aren't in this package. `AppHeader.Logo` and `IntentButton` resolve them for you.

## Responsive hooks

Prefer components that adapt on their own (`PageLayout`, `ResponsiveGrid`, `Flex flexWrap="wrap"`, `EmptyState size="auto"`). Then:

| Hook | Import | Measures | Returns |
| --- | --- | --- | --- |
| `useBreakpoint(query \| query[])` | `/layouts` | Viewport | `boolean` or `boolean[]` |
| `useBreakpointProps([{ matches, props }])` | `/core` | - | Merged props of matching entries |
| `useContainerBreakpoint(query \| query[], ref)` | `/core` | Element | `boolean` or `boolean[]` |
| `useContainerSize(ref)` | `/core` | Element | `{ width, height }` |

```tsx
// ui/app/components/ResponsiveToolbar.tsx
import React, { type ReactNode } from "react";
import { Flex, useBreakpoint } from "@dynatrace/strato-components/layouts";
import Breakpoints from "@dynatrace/strato-design-tokens/breakpoints-js";

const MOBILE = `(max-width: ${Breakpoints.Max.Mobile}px)`;

export const ResponsiveToolbar = ({ children }: { children: ReactNode }) => {
  const isMobile = useBreakpoint(MOBILE);
  return (
    <Flex flexDirection={isMobile ? "column" : "row"} gap={8}>
      {children}
    </Flex>
  );
};
```

Define a query array outside the component: `useBreakpoint` rebuilds its listeners whenever the array identity changes.

App width isn't viewport width when an app runs as an overlay or next to a panel, so prefer the container hooks for content inside `PageLayout`. Container hooks re-render on resize; don't let the result change the width of the observed element, or you create a loop.

## Focus, overlay, and utility hooks

All from `@dynatrace/strato-components/core`; signatures in `strato-api/core-functions.md`.

| API | Use |
| --- | --- |
| `useFocusRing({ color, isMinimal, focusWithin })` | Strato focus outline on a custom interactive element. Returns `focusClassName` and `focusProps`. `variant` is **Deprecated**, use `color` |
| `useKeyboardShortcut({ keys, onTrigger })` | Keyboard shortcuts, see `layout-and-navigation.md` |
| `useRovingFocus({ direction, focusableChildrenSelector })` | Arrow-key navigation in a custom static list or toolbar. Not for dynamic, nested, or virtualized children |
| `FocusScope` (`autoFocus`, `contain`) | Focus trap for a custom overlay. Needs at least one focusable child |
| `OverlayContainer`, `useOverlayStacking`, `OverlayStackingProvider` | Portal and z-index for a custom overlay |
| `useMergeRefs`, `usePrevious`, `useId` | Small helpers |
| `parseTime('now-2h')` | Parses a time expression or date string to time details |

`Modal`, `Sheet`, `Overlay`, `Menu`, and `Select` already handle focus, stacking, and Escape. Use these hooks only if none of them fits.

## Interaction states

- Rest, hover, active, drag, and disabled exclude each other. Focus and selected are added on top.
- Prefer disabling to hiding, so users know the function exists. Hide only what is sensitive or has no value for this user.
- `disabled`: not focusable, not submitted. `readOnly`: focusable, submitted. `aria-disabled`: focusable but inactive; use it if you must explain why with a tooltip, and guard the handler yourself.
- Don't use color alone to show that something is clickable. Underlines: solid for links, dotted for actions.

## Accessibility essentials

Target: WCAG 2.2 AA. Strato covers component internals; you own names, structure, and custom elements.

- Every icon-only control has an `aria-label` identical to its tooltip text. Don't label icons that sit next to text.
- Every input has a visible `Label` in a `FormField`. A placeholder isn't a label.
- Everything works with the keyboard only, in a logical order, with visible focus. Custom clickable `div`s aren't allowed: use `Button`, `Link`, or `Surface as="button"`.
- No interactive element inside another (no button in a clickable `Surface`).
- Status is never color only. Pair it with text, an icon, or a shape.
- Pointer targets are at least 24 x 24 px. Every drag-and-drop action has a non-drag alternative such as menu items.
- Information isn't available on hover only: touch and keyboard users can't reach it.
- Meaningful images have `alt` text without the words "image" or "photo"; decorative ones have `alt=""`.
- Link text describes the target. No "Click here".
- Don't use `accessKey`.

## React code style

The official style guide, reduced to rules that linters often miss: one component per file; `PascalCase.tsx` for component files and kebab-case for others; camelCase props and hooks; omit `={true}`; no array index as `key` when items can change; avoid prop spreading; self-close empty tags. A component folder may contain `hooks/`, `contexts/`, `providers/`, `types/`, and `util/`.

## Sources

- https://developer.dynatrace.com/design/about-strato-design-system/
- https://developer.dynatrace.com/design/foundations/ (accessibility, design-tokens-in-use, interaction-states, layout, mobile-experience)
- https://developer.dynatrace.com/design/design-tokens/ (all families)
- https://developer.dynatrace.com/design/icons/ (functional icons and usage)
- https://developer.dynatrace.com/design/components/core/ (components, hooks, utilities)
- https://developer.dynatrace.com/develop/guides/support-dark-light-themes/
- https://developer.dynatrace.com/develop/reference/react-style-guide/

Verified 2026-12-28 against `@dynatrace/strato-components` 3.20.1, `strato-design-tokens` 1.8.2, `strato-icons` 2.8.0. Token names were listed from the installed package.
