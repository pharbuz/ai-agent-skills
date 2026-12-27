# Post Processors: Inline CSS and HTML Attributes

Package `Mjml.Net.PostProcessors` (AngleSharp). Upstream calls the feature
**experimental** and advises against production use because of CSS library
bugs. Prefer component attributes, and use it only when a template needs it.

```csharp
var renderer = new MjmlRenderer().AddHtmlAttributes();   // registers mj-html-attributes
var options = new MjmlOptions { PostProcessors = [AngleSharpPostProcessor.Default] };

var (html, errors) = await renderer.RenderAsync(mjml, options, ct);
```

| Processor | Does |
|---|---|
| `AngleSharpPostProcessor.Default` | Both of the following in one parse |
| `InlineCssPostProcessor.Instance` | Inlines `mj-style inline="inline"` and CSS includes with `css-inline="inline"` |
| `AttributesPostProcessor.Instance` | Applies `mj-html-attributes` |

`new MjmlOptions().WithPostProcessors()` is shorthand for the default.

## What goes wrong silently

| Mistake | Result |
|---|---|
| `Render` instead of `RenderAsync` | A `<style inline="inline">` block stays in the head, nothing is inlined |
| No post processor configured | Same |
| `AddHtmlAttributes()` missing | `mj-html-attributes` is reported as unknown element and dropped |

## Behavior

- Only `inline` styles are inlined and then removed. Other `mj-style` blocks,
  including media queries, stay in the head. Put `:hover`, `@media`, and dark
  mode there.
- Matched elements get a rewritten `style` attribute: colors become
  `rgba(...)`, and properties are reordered. Don't assert on exact strings.
- Outlook conditional comments survive.
- Documents with nothing to process skip the parsing step.

## Merge data first

The HTML is reparsed, which damages template tokens. Verified:

| Token | After post-processing |
|---|---|
| `{% for %}...{% endfor %}` around rows in `mj-table` | Moved **out of the table**; the loop is empty |
| `{{ if a < b }}` | `{{ if a &lt; b }}` |
| `{{ value }}` in text or `href` | Unchanged |

So with post processors, merge the data into the MJML first, then render. See
[templating-and-data.md](templating-and-data.md).

## mj-html-attributes

```xml
<mj-head>
  <mj-html-attributes>
    <mj-selector path=".custom div">
      <mj-html-attribute name="data-id">42</mj-html-attribute>
    </mj-selector>
  </mj-html-attributes>
</mj-head>
```

`path` is a CSS selector on the **generated** HTML. Set `css-class="custom"` on
the component and inspect the output to find the right element.

## Custom post processor

Implement `IPostProcessor` for string work. For DOM work implement
`IAngleSharpPostProcessor` and pass it to `new AngleSharpPostProcessor(...)`,
so that all steps share one parse:

```csharp
using AngleSharp.Dom;
using Mjml.Net;

public sealed class UtmPostProcessor(string campaign) : IAngleSharpPostProcessor
{
    public ValueTask ProcessAsync(IDocument document, MjmlOptions options, CancellationToken ct)
    {
        foreach (var link in document.QuerySelectorAll("a[href^='https://example.com']"))
        {
            var href = link.GetAttribute("href")!;
            link.SetAttribute("href", $"{href}{(href.Contains('?') ? '&' : '?')}utm_campaign={Uri.EscapeDataString(campaign)}");
        }

        return default;
    }
}

var options = new MjmlOptions
{
    PostProcessors = [new AngleSharpPostProcessor(
        new InlineCssPostProcessor(), new AttributesPostProcessor(), new UtmPostProcessor("spring"))],
};
```
