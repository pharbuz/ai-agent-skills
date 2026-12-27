# Body Components

Attribute names, types, and defaults were read by reflection from
**Mjml.Net 4.16.0**, not copied from the MJML docs, so an attribute missing here
does nothing in .NET. Usage notes come from <https://documentation.mjml.io>.

All body components accept `mj-class` and `css-class`; the tables omit both.
`css-class` lands on the outermost generated element, so target inner
elements with a descendant selector such as `.my-class div`.

## Nesting

```
mjml
├── mj-head
└── mj-body
    ├── mj-wrapper ── mj-section | mj-hero
    ├── mj-section ── mj-column | mj-group ── mj-column
    │                 └── content components
    └── mj-hero ───── content components
```

Content components are `mj-text`, `mj-button`, `mj-image`, `mj-divider`,
`mj-spacer`, `mj-table`, `mj-social`, `mj-navbar`, `mj-accordion`, and
`mj-carousel`.

**Ending tags** contain HTML or text, never MJML: `mj-text`, `mj-button`, `mj-table`,
`mj-raw`, `mj-social-element`, `mj-navbar-link`, `mj-accordion-title`,
`mj-accordion-text`. Never self-close them in Mjml.Net: `<mj-text />` swallows
the siblings that follow. Write `<mj-text></mj-text>`. Components without
content (`mj-image`, `mj-spacer`, `mj-divider`) are safe to self-close.

`mj-social-element`, `mj-navbar-link`, and `mj-accordion-title` keep **text
only**: Mjml.Net strips tags such as `<b>` inside them without an error.

## Attribute types

`StrictValidator` checks these. Without a validator, or with `SoftValidator`,
wrong values pass straight into the HTML.

| Type | Accepts |
|---|---|
| `Color` | CSS color names, 3 or 6 digit hex, `rgb()`, `rgba()`. **Not** `hsl()` |
| `Pixels`, `PixelsOrPercent`, `PixelsOrEm` | Number with the named unit |
| `PixelsOrPercentOrNone` | Also unitless (`line-height="1.5"`) |
| `FourPixelsOrPercent` | One to four `px` / `%` values |
| `Align` / `AlignJustify` | `left`, `center`, `right` / plus `justify` |
| `VerticalAlign` | `top`, `middle`, `bottom` |
| `Direction` | `ltr`, `rtl` |
| `String` | Anything |

## mj-section

Rows. Put columns inside, never content. Cannot nest in another section.

**Parents**: `mj-body`, `mj-wrapper`

**Documented for MJML, not implemented here**: `gutter`

`full-width="full-width"` stretches the background past the body width. `direction="rtl"` reverses the desktop order while keeping the mobile stacking order. Outlook desktop ignores `background-repeat="no-repeat"` unless `background-size` is set.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `background-position` | String | `top center` |
| `background-position-x` | String |  |
| `background-position-y` | String |  |
| `background-repeat` | String | `repeat` |
| `background-size` | String | `auto` |
| `background-url` | String |  |
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String |  |
| `border-radius` | PixelsOrPercent |  |
| `direction` | String | `ltr` |
| `full-width` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `20px 0` |
| `text-align` | TextAlign | `center` |
| `text-padding` | FourPixelsOrPercent | `4px 4px 4px 0` |

## mj-wrapper

Groups several sections under one shared background, border or padding.

**Parents**: `mj-body`

**Documented for MJML, not implemented here**: `gap`

Do not combine a wrapper `background-url` with a child section `background-url` (unsupported in Outlook desktop). A full-width wrapper makes its full-width sections fall back to standard width.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `background-position` | String | `top center` |
| `background-position-x` | String |  |
| `background-position-y` | String |  |
| `background-repeat` | String | `repeat` |
| `background-size` | String | `auto` |
| `background-url` | String |  |
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String |  |
| `border-radius` | PixelsOrPercent |  |
| `direction` | String | `ltr` |
| `full-width` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `20px 0` |
| `text-align` | TextAlign | `center` |
| `text-padding` | FourPixelsOrPercent | `4px 4px 4px 0` |

## mj-column

The responsive unit. Columns share the section width equally and stack below the breakpoint.

**Parents**: `mj-group`, `mj-section`

Declared widths must not exceed the section. `inner-*` attributes need a column `padding` to be visible. Every column needs content.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String |  |
| `border-radius` | FourPixelsOrPercent |  |
| `direction` | Direction | `ltr` |
| `inner-background-color` | Color |  |
| `inner-border` (and `-top`, `-right`, `-bottom`, `-left`) | String |  |
| `inner-border-radius` | FourPixelsOrPercent |  |
| `mobile-width` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent |  |
| `vertical-align` | VerticalAlign | `top` |
| `width` | PixelsOrPercent |  |

## mj-group

Keeps its columns side by side on mobile.

**Parents**: `mj-section`

Give grouped columns percentage widths, not pixels. The validator does not flag pixel widths.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `direction` | Direction | `ltr` |
| `vertical-align` | VerticalAlign |  |
| `width` | PixelsOrPercent |  |

## mj-hero

Section and single column in one, over a background image. Holds content components directly.

**Parents**: `mj-body`, `mj-wrapper`

Set `background-width`, `background-height`, and a fallback `background-color`. `height` matters for `mode="fixed-height"`; the alternative is `fluid-height`.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align |  |
| `background-color` | String | `#ffffff` |
| `background-height` | PixelsOrPercent |  |
| `background-position` | String | `center center` |
| `background-url` | String |  |
| `background-width` | PixelsOrPercent |  |
| `border-radius` | PixelsOrPercent |  |
| `container-background-color` | Color |  |
| `height` | PixelsOrPercent | `0px` |
| `inner-background-color` | Color |  |
| `inner-padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent |  |
| `mode` | String | `fixed-height` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `0px` |
| `vertical-align` | VerticalAlign | `top` |
| `width` | Pixels |  |

## mj-text

Text and inline HTML.

**Parents**: `mj-column`, `mj-hero`

Ending tag: content is passed through unescaped.

| Attribute | Type | Default |
|---|---|---|
| `align` | AlignJustify | `left` |
| `color` | Color | `#000000` |
| `container-background-color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String |  |
| `height` | Pixels |  |
| `letter-spacing` | PixelsOrEm |  |
| `line-height` | PixelsOrPercentOrNone | `1` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `text-decoration` | String |  |
| `text-transform` | String |  |
| `vertical-align` | VerticalAlign |  |

## mj-button

Table-based call-to-action link.

**Parents**: `mj-hero`, `mj-column`

**Documented for MJML, not implemented here**: `title`

Ending tag. `padding` is outside the button, `inner-padding` inside. Not fully clickable in every client.

| Attribute | Type | Default |
|---|---|---|
| `align` | String | `center` |
| `background-color` | Color | `#414141` |
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String | `none` |
| `border-radius` | PixelsOrPercent | `3px` |
| `color` | Color | `#FFFFFF` |
| `container-background-color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String | `normal` |
| `height` | PixelsOrPercent |  |
| `href` | String |  |
| `inner-padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `letter-spacing` | PixelsOrEm |  |
| `line-height` | PixelsOrPercentOrNone | `120%` |
| `name` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `rel` | String |  |
| `target` | String | `_blank` |
| `text-align` | TextAlign |  |
| `text-decoration` | String | `none` |
| `text-transform` | String | `none` |
| `vertical-align` | VerticalAlign | `middle` |
| `width` | PixelsOrPercent |  |

## mj-msobutton

`mj-button` plus a VML version for Outlook desktop. Registered by default in Mjml.Net (a community package in Node MJML).

**Parents**: `mj-hero`, `mj-column`

Has every `mj-button` attribute as well as these. Needs `mso-proof="true"` to emit VML; set explicit pixel `mso-width` / `mso-height`.

| Attribute | Type | Default |
|---|---|---|
| `mso-height` | PixelsOrPercent |  |
| `mso-proof` | Boolean | `false` |
| `mso-width` | PixelsOrPercent |  |

## mj-image

Responsive image.

**Parents**: `mj-column`, `mj-hero`

Always set `alt`, and `width` in px. Width defaults to the column width. Use absolute HTTPS URLs.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `center` |
| `alt` | String | empty |
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String | `0` |
| `border-radius` | FourPixelsOrPercent |  |
| `container-background-color` | Color |  |
| `fluid-on-mobile` | String |  |
| `font-size` | Pixels | `13px` |
| `full-width` | Boolean |  |
| `height` | PixelsOrAuto | `auto` |
| `href` | String |  |
| `max-height` | PixelsOrPercent |  |
| `name` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `rel` | String |  |
| `sizes` | String |  |
| `src` | String |  |
| `srcset` | String |  |
| `target` | String | `_blank` |
| `title` | String |  |
| `usemap` | String |  |
| `width` | Pixels |  |

## mj-divider

Horizontal rule.

**Parents**: `mj-column`, `mj-hero`

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `center` |
| `border-color` | Color | `#000000` |
| `border-style` | String | `solid` |
| `border-width` | Pixels | `4px` |
| `container-background-color` | Color |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `width` | PixelsOrPercent | `100%` |

## mj-spacer

Vertical blank space.

**Parents**: `mj-column`, `mj-hero`

| Attribute | Type | Default |
|---|---|---|
| `border` (and `-top`, `-right`, `-bottom`, `-left`) | String |  |
| `container-background-color` | Color |  |
| `height` | Pixels | `20px` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent |  |

## mj-table

Data table. Children are plain `tr` / `td` HTML.

**Parents**: `mj-column`, `mj-hero`

Ending tag. Style cells inline.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `left` |
| `border` | String | `none` |
| `cellpadding` | String | `0` |
| `cellspacing` | String | `0` |
| `color` | Color | `#000000` |
| `container-background-color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-weight` | String |  |
| `line-height` | PixelsOrPercentOrNone | `22px` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `role` | String |  |
| `table-layout` | String | `auto` |
| `vertical-align` | VerticalAlign |  |
| `width` | PixelsOrPercent | `100%` |

## mj-social

Row or column of social links.

**Parents**: `mj-column`, `mj-hero`

**Documented for MJML, not implemented here**: `border`

Attributes are inherited by the elements.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `center` |
| `border-radius` | PixelsOrPercent | `3px` |
| `color` | String | `#333333` |
| `container-background-color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String |  |
| `icon-height` | PixelsOrPercent |  |
| `icon-padding` | FourPixelsOrPercent |  |
| `icon-size` | PixelsOrPercent | `20px` |
| `inner-padding` | FourPixelsOrPercent |  |
| `line-height` | PixelsOrPercentOrNone | `22px` |
| `mode` | SocialMode | `horizontal` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |
| `table-layout` | SocialTableLayout |  |
| `text-decoration` | String | `none` |
| `text-padding` | FourPixelsOrPercent |  |
| `vertical-align` | VerticalAlign |  |

## mj-social-element

One social link.

**Parents**: `mj-social`

**Documented for MJML, not implemented here**: `border`, `icon-position`

Ending tag (text only), always close it explicitly. Share networks (`facebook`, `twitter`, `x`, `google`, `pinterest`, `linkedin`, `tumblr`, `xing`) wrap `href` in a share URL; append `-noshare` to the name for a plain profile link. Others: `github`, `instagram`, `web`, `snapchat`, `youtube`, `vimeo`, `medium`, `soundcloud`, `dribbble`. Built-in icons are hosted by Mailjet, so prefer your own `src`. An unknown `name` without `src` renders an image without a source.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `left` |
| `alt` | String |  |
| `background-color` | Color |  |
| `border-radius` | PixelsOrPercent | `3px` |
| `color` | Color | `#000` |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String |  |
| `href` | String |  |
| `icon-height` | PixelsOrPercent |  |
| `icon-padding` | FourPixelsOrPercent |  |
| `icon-size` | PixelsOrPercent |  |
| `line-height` | PixelsOrPercentOrNone | `22px` |
| `name` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `4px` |
| `rel` | String |  |
| `sizes` | String |  |
| `src` | String |  |
| `srcset` | String |  |
| `target` | String | `_blank` |
| `text-decoration` | String | `none` |
| `text-padding` | FourPixelsOrPercent | `4px 4px 4px 0` |
| `title` | String |  |
| `vertical-align` | VerticalAlign | `middle` |

## mj-navbar

Link menu, with an optional CSS-only hamburger.

**Parents**: `mj-column`, `mj-hero`

`hamburger="hamburger"` only works in Apple Mail class clients; elsewhere the links stay inline. `ico-*` needs the hamburger.

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `center` |
| `base-url` | String |  |
| `hamburger` | String |  |
| `ico-align` | Align | `center` |
| `ico-close` | String | `&#8855;` |
| `ico-color` | Color | `#000000` |
| `ico-font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `ico-font-size` | PixelsOrPercent | `30px` |
| `ico-line-height` | PixelsOrPercentOrNone | `30px` |
| `ico-open` | String | `&#9776;` |
| `ico-padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px` |
| `ico-text-decoration` | String | `none` |
| `ico-text-transform` | String | `uppercase` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent |  |

## mj-navbar-link

One menu link.

**Parents**: `mj-navbar`

Ending tag (text only), always close it explicitly. `navbar-base-url` is internal; set `base-url` on the navbar.

| Attribute | Type | Default |
|---|---|---|
| `color` | Color | `#000000` |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String | `normal` |
| `href` | String |  |
| `letter-spacing` | PixelsOrEm |  |
| `line-height` | PixelsOrPercentOrNone | `22px` |
| `name` | String |  |
| `navbar-base-url` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `15px 10px` |
| `rel` | String |  |
| `target` | String | `_blank` |
| `text-decoration` | String | `none` |
| `text-transform` | String | `uppercase` |

## mj-accordion

Collapsible content. Clients without support show it expanded.

**Parents**: `mj-column`, `mj-hero`

Attributes are inherited by elements and titles.

| Attribute | Type | Default |
|---|---|---|
| `border` | String | `2px solid black` |
| `container-background-color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `icon-align` | VerticalAlign | `middle` |
| `icon-height` | PixelsOrPercent | `32px` |
| `icon-position` | LeftRight | `right` |
| `icon-unwrapped-alt` | String | `-` |
| `icon-unwrapped-url` | String | `https://i.imgur.com/w4uTygT.png` |
| `icon-width` | PixelsOrPercent | `32px` |
| `icon-wrapped-alt` | String | `+` |
| `icon-wrapped-url` | String | `https://i.imgur.com/bIXv1bk.png` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `10px 25px` |

## mj-accordion-element

One title/text pair.

**Parents**: `mj-accordion`

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `border` | String |  |
| `font-family` | String |  |
| `icon-align` | VerticalAlign |  |
| `icon-height` | PixelsOrPercent |  |
| `icon-position` | LeftRight |  |
| `icon-unwrapped-alt` | String |  |
| `icon-unwrapped-url` | String |  |
| `icon-width` | PixelsOrPercent |  |
| `icon-wrapped-alt` | String |  |
| `icon-wrapped-url` | String |  |

## mj-accordion-title

Accordion heading.

**Parents**: `mj-accordion-element`

**Documented for MJML, not implemented here**: `font-weight`

Ending tag (text only).

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `border` | String |  |
| `color` | Color |  |
| `font-family` | String |  |
| `font-size` | Pixels | `13px` |
| `icon-align` | String |  |
| `icon-height` | PixelsOrPercent |  |
| `icon-position` | String |  |
| `icon-unwrapped-alt` | String |  |
| `icon-unwrapped-url` | String |  |
| `icon-width` | PixelsOrPercent |  |
| `icon-wrapped-alt` | String |  |
| `icon-wrapped-url` | String |  |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `16px` |

## mj-accordion-text

Accordion content.

**Parents**: `mj-accordion-element`

Ending tag.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `border` | String |  |
| `color` | Color |  |
| `font-family` | String |  |
| `font-size` | Pixels | `13px` |
| `font-weight` | String |  |
| `letter-spacing` | PixelsOrEm |  |
| `line-height` | PixelsOrPercentOrNone | `1` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent | `16px` |

## mj-carousel

Interactive image gallery.

**Parents**: `mj-column`, `mj-hero`

Limited client support; the first image must work alone. Uses random ids (see [rendering-api.md](rendering-api.md#deterministic-output)).

| Attribute | Type | Default |
|---|---|---|
| `align` | Align | `center` |
| `border-radius` | PixelsOrPercent | `6px` |
| `container-background-color` | Color |  |
| `icon-width` | PixelsOrPercent | `44px` |
| `left-icon` | String | `https://i.imgur.com/xTh3hln.png` |
| `padding` (and `-top`, `-right`, `-bottom`, `-left`) | FourPixelsOrPercent |  |
| `right-icon` | String | `https://i.imgur.com/os7o9kz.png` |
| `tb-border` | String | `2px solid transparent` |
| `tb-border-radius` | PixelsOrPercent | `6px` |
| `tb-hover-border-color` | Color | `#fead0d` |
| `tb-selected-border-color` | Color | `#ccc` |
| `tb-width` | PixelsOrPercent |  |
| `thumbnails` | String | `visible` |

## mj-carousel-image

One carousel image.

**Parents**: `mj-carousel`

| Attribute | Type | Default |
|---|---|---|
| `alt` | String |  |
| `border-radius` | FourPixelsOrPercent |  |
| `href` | String |  |
| `rel` | String |  |
| `src` | String |  |
| `target` | String | `_blank` |
| `tb-border` | String |  |
| `tb-border-radius` | FourPixelsOrPercent |  |
| `tb-width` | Pixels |  |
| `thumbnails-src` | String |  |
| `title` | String |  |

## mj-raw

HTML passed through untouched. The only safe place for template control flow between components.

**Parents**: `mj-accordion`, `mj-accordion-element`, `mj-body`, `mj-column`, `mj-group`, `mj-head`, `mj-hero`, `mjml`, `mj-navbar`, `mj-section`, `mj-social`, `mj-wrapper`

**Documented for MJML, not implemented here**: `position`

Ending tag. Also valid in `mj-head` (for example `meta` tags) and directly under `mjml`.

## mj-list and mj-li (Mjml.Net extension)

Not part of MJML. Register with `new MjmlRenderer().AddList()`. `mj-list` takes
the place of an `mj-column` (same attributes and parents), and `mj-li` is an
ending tag inside it. Templates that use them no longer compile with Node MJML
or preview in MJML editors.

| Attribute | Type | Default |
|---|---|---|
| `background-color` | Color |  |
| `bullet-color` | Color |  |
| `color` | Color |  |
| `font-family` | String | `Ubuntu, Helvetica, Arial, sans-serif` |
| `font-size` | Pixels | `13px` |
| `font-style` | String |  |
| `font-weight` | String |  |
| `gutter` | Pixels | `3px` |
| `letter-spacing` | PixelsOrEm |  |
| `line-height` | PixelsOrPercentOrNone |  |
| `padding-left` | PixelsOrPercent |  |
| `padding-right` | PixelsOrPercent |  |
| `text-align` | TextAlign | `left` |
| `text-color` | Color |  |
| `text-decoration` | String |  |
| `text-transform` | String |  |
| `vertical-align` | VerticalAlign | `top` |
