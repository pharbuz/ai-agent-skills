# Layout, Email Clients, and Accessibility

Layout rules and Outlook limits come from the MJML docs. Items marked *general*
are common email practice, not from those docs and not tested for this skill.

## Column widths

- Columns without `width` share the section equally: 2 are 50% each, 3 are 33%.
- Set `width` in px or %. The sum must not exceed the section width.
- Below the breakpoint columns stack and become full width. Wrap them in
  `mj-group` to keep them side by side, with **percentage** widths.
- Columns hold content. Don't use empty ones as offsets; use `padding`.

There is no `gutter` in Mjml.Net. Emulate it with column padding:

```xml
<mj-section>
  <mj-column padding-right="8px"><mj-text>Left</mj-text></mj-column>
  <mj-column padding-left="8px"><mj-text>Right</mj-text></mj-column>
</mj-section>
```

There is no `gap` on `mj-wrapper` either. Use `padding-bottom` on the sections.

## Order on mobile

Write columns in **mobile** order, then set `direction="rtl"` on the section to
reverse them on desktop.

## Full-width backgrounds

`full-width="full-width"` on `mj-section` or `mj-wrapper` extends the
background, while the content keeps the body width. Set it on one level only.

## Outlook desktop

- Without `background-size`, `no-repeat` is ignored.
- A single percentage `background-size` shrinks the image and never crops it.
- Use a background image on the wrapper **or** its sections, not both.
- A wrapper `background-color` can cover a child's background image.
- Rounded buttons need `mj-msobutton` with `mso-proof="true"`.

## Interactive components

`mj-accordion`, `mj-carousel`, and the `mj-navbar` hamburger rely on CSS that
many clients lack. Never put essential information only inside them.

Accordion, carousel, and social icons default to images on `i.imgur.com` and
`mailjet.com`. In production host your own and set the URL attributes.

## Accessibility

- Set `lang`, `dir`, and `mj-title`.
- Set `alt` on every image. The default is empty, which marks it decorative.
- Use real headings in `mj-text` (`<h1 style="margin:0;font-size:24px">`).
- Write link text that makes sense alone.
- `mj-table` is for data. Give header cells `scope`. *(general)*
- Keep body text at 14 to 16px and check contrast. *(general)*

## Delivery

- Gmail clips large messages, at roughly 102 KB of HTML. Set
  `Beautify = false` and watch the size of long emails. *(general)*
- Use absolute HTTPS image URLs; relative ones cannot work. *(general)*
- Marketing email needs an unsubscribe link and usually a
  `List-Unsubscribe` header. *(general)*
