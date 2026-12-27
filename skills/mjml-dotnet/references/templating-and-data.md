# Merging Data into Templates

MJML has no variables, loops, or conditions. Combine it with a template
engine, and choose the order deliberately.

## Order

| | MJML first, then data | Data first, then MJML |
|---|---|---|
| How | Render once, cache HTML with tokens, merge per recipient | Merge into MJML, render per recipient |
| Cost per email | Merge only | Merge and MJML render |
| Post processors | **No**, they damage tokens | Yes |
| Data can change the number of columns | No, widths are computed at render time | Yes |
| Errors | Template errors appear once | Data can break the MJML |
| Default choice | **Yes**, for transactional and bulk email | When a row above requires it |

[MjmlTemplateRenderer.cs](../examples/MjmlTemplateRenderer.cs) implements the
first column with Fluid (Liquid).

## Where tokens may go

| Place | Works |
|---|---|
| Inside ending tags (`mj-text`, `mj-button`, `mj-table`) | Yes, including loops over `<tr>` |
| In attributes such as `href="{{ url }}"` | Yes. `StrictValidator` rejects tokens in typed attributes such as `color` or `width` |
| In `mj-title` and `mj-preview` | Yes |
| Loose between components | **No**. Reported as `UnexpectedText` and dropped |
| Between components, in `mj-raw` | Yes |

```xml
<mj-raw>{% if has_discount %}</mj-raw>
<mj-section>
  <mj-column><mj-text>{{ discount }} off</mj-text></mj-column>
</mj-section>
<mj-raw>{% endif %}</mj-raw>
```

Wrap **whole sections** this way. Columns get fixed percentage widths at render
time, so hiding one of two columns leaves a gap.

The parser is an HTML parser: a loose `<` in a condition can break the markup
around it. Inside ending tags it is kept.

## Encoding

Ending-tag content passes through unescaped, so an unencoded customer name is an
HTML injection.

| Engine | Escapes by default? |
|---|---|
| Fluid | Only with an encoder: `template.RenderAsync(context, HtmlEncoder.Default)`. Without one it does not encode |
| Scriban | No. Use `{{ value \| html.escape }}` on every value |
| Handlebars.Net | `{{ value }}` yes, `{{{ value }}}` no |
| Razor | `@value` yes, `@Html.Raw` no |

Only the Fluid row was tested for this skill; check the others against the
version in the project.

- HTML-encoding does not make URLs safe. Allow only `https:` links from data,
  because `javascript:` survives encoding.
- `HtmlEncoder.Default` writes `ż` as `&#x17C;`. That is valid but long. Use
  `HtmlEncoder.Create(UnicodeRanges.All)` to keep letters.
- When data is merged first, also keep user text from introducing `mj-*` tags.
  HTML-encoding covers this.
- Never let users choose the template name or an include path.

## Razor

In `.cshtml`, `@` starts code, so write `@@media` in styles. Razor needs data-first order, because it produces the MJML itself.
Tag helpers do not touch `mj-*` elements unless one targets them.

## Localization

Set `lang` and `dir` on `mjml`; they reach `html` and the body wrapper. Prefer one
template with localized strings passed as data over one template per language.
Format dates and money with an explicit `CultureInfo` before merging, since
background workers run with the server culture.
