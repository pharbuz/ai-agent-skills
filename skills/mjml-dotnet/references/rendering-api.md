# Rendering API

Verified against Mjml.Net 4.16.0. Targets: `Mjml.Net` net7.0 to net10.0,
`Mjml.Net.PostProcessors` net7.0 to net9.0 (usable from net10.0).

According to the repository, only `IMjmlRenderer` is a stable API. Components,
binders, and post processor interfaces may change in any release, so pin the
version if you extend them.

## IMjmlRenderer

| Member | Notes |
|---|---|
| `RenderResult Render(string \| Stream \| TextReader, MjmlOptions?)` | Never runs post processors |
| `ValidationErrors Render(string, TextWriter, MjmlOptions?)` | Writes HTML directly, avoids one large string. Never runs post processors |
| `ValueTask<RenderResult> RenderAsync(string \| Stream \| TextReader, MjmlOptions?, CancellationToken)` | The only variant that runs post processors |
| `Add<T>()`, `Add(IHelper)` | Register a component or helper. **Not thread safe** |
| `ClearComponents()`, `ClearHelpers()` | Remove the defaults as well. **Not thread safe** |
| `AddList()` | Extension: `mj-list` and `mj-li` |
| `AddHtmlAttributes()` | Extension in `Mjml.Net.PostProcessors` |

`RenderResult` is a record `(string Html, ValidationErrors Errors)`, so
`var (html, errors) = renderer.Render(mjml);` works. Empty input returns empty
HTML and no errors.

Without post processors there is no I/O to await, so `Render` is the right
choice even in async code.

## Lifetime

Create one `MjmlRenderer`, register everything, then share it (singleton).
Rendering is thread safe and pools buffers. `MjmlOptions` can be shared too,
because `FileLoader` is a factory that runs at most once per render.

## MjmlOptions

| Option | Default | Notes |
|---|---|---|
| `Beautify` | `true` | Set `false` in production. A 50-section sample shrank from 108,714 to 70,768 characters |
| `Validator` | `null` | `StrictValidator.Instance` or `SoftValidator.Instance` ([validation.md](validation.md)) |
| `FileLoader` | `null` | `Func<IFileLoader>` ([includes.md](includes.md)) |
| `PostProcessors` | `[]` | A mutable **field**. Used by `RenderAsync` only ([post-processors.md](post-processors.md)) |
| `Breakpoint` | `"480px"` | `mj-breakpoint` in the template wins |
| `Fonts` | Droid Sans, Lato, Open Sans, Roboto, Ubuntu | Name to Google Fonts URL. Replace to self-host or to block external fonts |
| `Styles` | `null` | `Style[]` added to every document |
| `IdGenerator` | random | See below |
| `KeepComments` | `false` | Affects comments between MJML elements. Comments inside ending tags are always kept |
| `ForceOWAQueries` | `false` | The replacement for `owa="desktop"` |
| `Minify` | | Obsolete, does nothing. Use `Beautify = false` |

The README also lists `Lax`, `XmlEntities`, and `ValidatorFactory`. They no
longer exist.

```csharp
using Mjml.Net;
using Mjml.Net.Helpers;

var options = new MjmlOptions
{
    Fonts = new Dictionary<string, Font>(),   // no automatic Google Fonts requests
    Styles = [Style.Static(new InnerTextOrHtml(".brand { color: #0b5fff; }"), inline: false)],
};
```

The default `font-family` of text components starts with `Ubuntu`, so a
template that never mentions fonts still imports Ubuntu from Google. Set
`<mj-all font-family="Arial, sans-serif" />` or empty `Fonts` to avoid it.

## Deterministic output

`mj-carousel` and the `mj-navbar` hamburger use generated ids, so two renders
differ. For snapshot tests, supply a **new** generator per render:

```csharp
public sealed class SequentialIdGenerator : IIdGenerator
{
    private int next;

    public string Next() => $"id{next++}";
}

renderer.Render(mjml, new MjmlOptions { IdGenerator = new SequentialIdGenerator() });
```
