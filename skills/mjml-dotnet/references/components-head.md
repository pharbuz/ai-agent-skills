# Document and Head Components

Sources: [documentation.mjml.io](https://documentation.mjml.io), attributes and
behavior checked against Mjml.Net 4.16.0.

## mjml

Contains `mj-head` and `mj-body`.

| Attribute | Default | Notes |
|---|---|---|
| `lang` | `und` | Set it, for screen readers. Also applied to the body wrapper |
| `dir` | `auto` | `ltr`, `rtl` |

`owa` is not implemented. Use `MjmlOptions.ForceOWAQueries`.

## mj-body

| Attribute | Default | Notes |
|---|---|---|
| `width` | `600px` | Email width in pixels |
| `background-color` | | |
| `css-class` | | |

`id` is not implemented. The body wrapper gets `role="article"` and an
`aria-label` from `mj-title`.

## mj-attributes

Default attributes for components, classes, or everything:

```xml
<mj-attributes>
  <mj-all font-family="Arial, sans-serif" />
  <mj-text font-size="16px" />
  <mj-class name="muted" color="#52606d" font-size="12px" />
</mj-attributes>
```

Use a class with `mj-class="muted"`; separate several with spaces, and the last
one wins. `mj-class` sets MJML attributes. `css-class` sets an HTML class for
`mj-style`. They are unrelated.

**Precedence, highest first**:

1. Attribute on the element
2. Inherited from the parent component (`mj-social`, `mj-accordion`, ...)
3. `mj-class`
4. Child defaults inside the parent's `mj-class`
5. Component entry in `mj-attributes`
6. `mj-all`
7. Built-in default

> **Keep whitespace between entries.** In
> `<mj-attributes><mj-all .../><mj-text .../></mj-attributes>` without line
> breaks, Mjml.Net skips every second self-closed entry. Put each on its own
> line, and don't minify MJML before rendering.

## Other head components

| Component | Purpose | Notes |
|---|---|---|
| `mj-title` | `<title>` and the `aria-label` | Always set |
| `mj-preview` | Inbox preview text | Always set. No attributes |
| `mj-font` | Web font: `name`, `href` to a CSS file | Mjml.Net emits it **even if unused**. Always give fallback fonts |
| `mj-breakpoint` | `width` where the layout switches | Default `480px` |
| `mj-style` | CSS in the head | `inline="inline"` needs [post-processors.md](post-processors.md) |
| `mj-html-attributes` | Attributes by CSS selector | Needs `AddHtmlAttributes()` and a post processor |
| `mj-raw` | Raw head HTML, for example `meta` tags | |

## mj-style

```xml
<mj-style>
  .promo div { color: #0b5fff !important; }
  @media (prefers-color-scheme: dark) { .promo div { color: #8ab4ff !important; } }
</mj-style>
```

One component generates several elements, and `css-class` goes on the outermost.
Text color sits on an inner `div`, hence `.promo div`. Overriding generated
inline styles needs `!important`. Not every client reads head styles, so the
email must stay readable without them.
