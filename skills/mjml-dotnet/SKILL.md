---
name: mjml-dotnet
description: >-
  Build, render, validate, and troubleshoot responsive MJML emails in C#/.NET
  with Mjml.Net (NuGet `Mjml.Net`, `Mjml.Net.PostProcessors`), without Node.js.
  Use WHENEVER .NET code or the user mentions Mjml.Net, MJML.NET, MjmlRenderer,
  IMjmlRenderer, MjmlOptions, RenderAsync, IFileLoader, InMemoryFileLoader,
  StrictValidator, SoftValidator, ValidationErrors, AngleSharpPostProcessor,
  AddHtmlAttributes, or `.mjml` templates in a C# project; or asks to create
  email templates in ASP.NET Core, merge Liquid/Fluid, Scriban, or Razor data
  into MJML, load mj-include partials, inline mj-style CSS, write a custom MJML
  component in C#, test email templates, or debug missing includes, vanished
  elements, ignored attributes, or styles that are not inlined. DO NOT USE FOR
  compiling MJML with Node.js or the mjml CLI (use email-html-mjml), or for
  email HTML that does not use MJML.
---

# MJML in .NET with Mjml.Net

[Mjml.Net](https://github.com/SebastianStehle/mjml-net) is an unofficial C# port
of [MJML](https://documentation.mjml.io). It turns `mj-*` markup into responsive
email HTML in-process, with no Node.js. This skill combines the official MJML
docs with behavior **verified by running Mjml.Net 4.16.0**. The two differ, and
most differences fail silently, so trust this skill over the MJML docs and the
Mjml.Net README where they disagree.

## First, inspect the project

```bash
dotnet list package | grep -i -E "mjml|anglesharp|fluid|scriban|mailkit"
grep -rn -E "MjmlRenderer|MjmlOptions|IFileLoader|PostProcessors" --include=*.cs .
find . -name "*.mjml" -not -path "*/bin/*" -not -path "*/obj/*"
```

Determine the following before you write code:

1. **Version**: this skill targets 4.x. Before 2.0 the parser was XML-based
   (`FixXML`, `Lax`, `XmlEntities`); all three are gone.
2. **Inline CSS or `mj-html-attributes`** in the templates? They need the
   post-processor package and `RenderAsync`.
3. **Template engine and order**: is data merged before or after MJML?
4. **Who writes the templates**: developers, or users at runtime? User-supplied
   MJML needs a restricted file loader.

## Canonical setup

```bash
dotnet add package Mjml.Net
dotnet add package Mjml.Net.PostProcessors   # only for inline CSS or mj-html-attributes
```

```csharp
using Mjml.Net;
using Mjml.Net.Validators;

builder.Services.AddSingleton<IMjmlRenderer>(_ => new MjmlRenderer());

var options = new MjmlOptions
{
    Beautify = false,                                              // default true: larger and slower
    Validator = StrictValidator.Instance,                          // default null: almost no checks
    FileLoader = () => new SafeDirectoryFileLoader(templateRoot),  // default null: includes vanish
};

var (html, errors) = renderer.Render(mjml, options);

// Validators only report. Ignore the mj-class false positive, reject the rest.
var real = errors.Where(e => !e.Error.StartsWith("'mj-class' ")).ToList();
if (real.Count > 0) throw new MjmlValidationException(name, real);
```

`SafeDirectoryFileLoader` and `MjmlValidationException` are not part of the
library. Copy them from
[examples/SafeDirectoryFileLoader.cs](examples/SafeDirectoryFileLoader.cs) and
[examples/MjmlTemplateRenderer.cs](examples/MjmlTemplateRenderer.cs).

## Canonical template

```xml
<mjml lang="en" dir="ltr">
  <mj-head>
    <mj-title>Order confirmation</mj-title>
    <mj-preview>We received your order.</mj-preview>
    <mj-attributes>
      <mj-all font-family="Arial, Helvetica, sans-serif" />
      <mj-text font-size="16px" line-height="1.5" />
    </mj-attributes>
  </mj-head>
  <mj-body width="600px">
    <mj-section>
      <mj-column>
        <mj-image src="https://example.com/logo.png" alt="Example" width="140px" />
        <mj-text>Thank you for your order.</mj-text>
        <mj-button href="https://example.com/orders/42">View your order</mj-button>
      </mj-column>
    </mj-section>
  </mj-body>
</mjml>
```

Nesting is always `mj-body` > `mj-section` > `mj-column` > content. Optional
layers are `mj-wrapper` (around sections) and `mj-group` (around columns).
`mj-hero` holds content directly.

## Non-negotiable rules

- **Check `errors` yourself.** `StrictValidator` still returns HTML. It never
  throws and never blocks rendering, unlike `strict` in Node MJML.
- **Never self-close an ending tag.** `<mj-social-element ... />`,
  `<mj-navbar-link ... />`, and `<mj-text />` swallow the siblings after them.
  Write `<mj-text></mj-text>`. `mj-image`, `mj-spacer`, and `mj-divider` are safe.
- **Never minify MJML source.** Self-closed entries in `mj-attributes` with no
  whitespace between them are dropped, every second one. Keep one per line.
- **Set a `FileLoader`, and throw on missing files.** Without a loader, or when
  it returns `null`, `mj-include` disappears with no error.
- **Don't use the built-in `InMemoryFileLoader` with subfolders.** It resolves
  the second include relative to the first, so
  `partials/a.mjml` + `partials/b.mjml` loses the second. It also sits in the
  namespace `Tests.Internal`.
- **Guard against include cycles.** They end in a `StackOverflowException`,
  which kills the process.
- **Use `RenderAsync` for post processors.** `Render` ignores them silently.
- **Put template control flow in `mj-raw`.** Loose `{% if %}` or `{{ for }}`
  text between components is dropped.
- **HTML-encode merged data.** MJML does not escape ending-tag content.
- **Reuse one `MjmlRenderer`.** Rendering is thread safe. `Add<T>()` is not, so
  register components at startup only.
- **Don't use `[Bind]` in your own components.** Its source generator is not in
  the NuGet package. Read `Binder.Attributes`.
- **Don't use attributes that Mjml.Net lacks**: `gutter`, `gap`, `owa`, and
  others do nothing. See [mjml-js-parity.md](references/mjml-js-parity.md).

## Decision guide

| Need | Use | Reference |
|---|---|---|
| Render string, stream, or to a `TextWriter` | `Render` / `RenderAsync` | [rendering-api.md](references/rendering-api.md) |
| Fail the build on a broken template | `StrictValidator` + a test over all templates | [validation.md](references/validation.md), [testing.md](references/testing.md) |
| Shared header, footer, theme | `mj-include` + `IFileLoader` | [includes.md](references/includes.md) |
| Same layout, different data per recipient | MJML once, cache, then merge | [templating-and-data.md](references/templating-and-data.md) |
| Inline CSS or `mj-html-attributes` | Merge first, then `RenderAsync` with post processors | [post-processors.md](references/post-processors.md) |
| Default styles | `mj-attributes`, `mj-class`; `mj-style` only for what attributes can't do | [components-head.md](references/components-head.md) |
| Look up an attribute | Tables generated from the package | [components-body.md](references/components-body.md) |
| Reusable markup | `mj-include` first, custom component only for logic | [custom-components.md](references/custom-components.md) |
| Rounded button in Outlook desktop | `mj-msobutton` | [components-body.md](references/components-body.md#mj-msobutton) |
| Send the result | MailKit, with a text part | [aspnet-core-and-sending.md](references/aspnet-core-and-sending.md) |

## Workflows

**Add emails to an app**: install → copy the loader and renderer from
`examples/` → register singletons ([examples/Program.cs](examples/Program.cs))
→ copy `Templates/**/*.mjml` to the output → theme and partials → template →
test over all templates → development-only preview endpoint.

**Write a template**: structure and nesting → `mj-title`, `mj-preview`, `lang`
→ defaults in `mj-attributes` → content → strict validation with zero real
errors → look at the rendered HTML in a browser, then in real clients.

**Port from Node MJML**: list unsupported attributes and options
([mjml-js-parity.md](references/mjml-js-parity.md)) → validate strictly →
fix self-closed ending tags → supply a `FileLoader` → move inline styles to
`RenderAsync` → compare the output visually.

**Troubleshoot**: render with `StrictValidator` and print every error first,
then use the symptom table in
[troubleshooting.md](references/troubleshooting.md).

## Validation

Before you report a template or integration as done:

- [ ] `dotnet build` and the template tests pass
- [ ] Strict validation reports nothing except the `mj-class` false positive
- [ ] Text from **every** include appears in the HTML
- [ ] No `<style inline` remains, if inline CSS is used
- [ ] No template tokens remain after merging, and a value such as `<b>` is encoded
- [ ] Images have `alt`, a pixel `width`, and absolute HTTPS URLs

Rendering locally does not prove how Outlook or Gmail displays the email. Say so
unless it was tested in real clients.

## Reference map

| File | Contents |
|---|---|
| [rendering-api.md](references/rendering-api.md) | `IMjmlRenderer`, all `MjmlOptions`, threading, deterministic output, size |
| [validation.md](references/validation.md) | Validators, error types, positions, false positives |
| [includes.md](references/includes.md) | `mj-include` types, `IFileLoader` contract, paths, security |
| [post-processors.md](references/post-processors.md) | Inline CSS, `mj-html-attributes`, custom post processors |
| [templating-and-data.md](references/templating-and-data.md) | Merge order, engines, encoding, loops and conditions |
| [aspnet-core-and-sending.md](references/aspnet-core-and-sending.md) | DI, template files, preview, MailKit |
| [components-head.md](references/components-head.md) | `mjml`, `mj-body`, head components, attribute precedence |
| [components-body.md](references/components-body.md) | Every body component, with parents, attributes, types, and defaults |
| [layout-and-clients.md](references/layout-and-clients.md) | Column sizing, mobile, Outlook limits, accessibility |
| [custom-components.md](references/custom-components.md) | Components and helpers in C# |
| [testing.md](references/testing.md) | Template tests, snapshots |
| [mjml-js-parity.md](references/mjml-js-parity.md) | Missing features, option mapping from Node |
| [troubleshooting.md](references/troubleshooting.md) | Symptom → cause → fix |
| [documentation-sources.md](references/documentation-sources.md) | Sources, method, errata, validation status |

Compiled and tested code is in [examples/](examples/README.md).
