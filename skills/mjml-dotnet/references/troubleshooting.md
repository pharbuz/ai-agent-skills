# Troubleshooting

First render with a strict validator and print everything:

```csharp
var (html, errors) = renderer.Render(mjml, new MjmlOptions { Validator = StrictValidator.Instance, FileLoader = loader });

foreach (var e in errors)
{
    Console.WriteLine($"{e.Position.File}({e.Position.LineNumber},{e.Position.LinePosition}) {e.Type}: {e.Error}");
}
```

| Symptom | Cause | Fix |
|---|---|---|
| Included content is missing, no error | No `FileLoader`, or it returned `null` | Set a loader that throws ([includes.md](includes.md)) |
| First partial appears, the next from the same folder does not | `InMemoryFileLoader` path handling | Own dictionary loader |
| Process dies with `StackOverflowException` | Include cycle | Count includes in the loader |
| Only the first social icon or menu link appears; `Unexpected end element, expected 'mj-social-element'` | Self-closed ending tag | Write the closing tag |
| Some `mj-attributes` defaults don't apply | Entries without whitespace between them | One entry per line |
| `'mj-class' is not a valid attribute` | Validator false positive | Filter this message ([validation.md](validation.md)) |
| `UnknownAttribute` for something in the MJML docs | Not implemented in Mjml.Net | [mjml-js-parity.md](mjml-js-parity.md) |
| Invalid template is sent despite `StrictValidator` | It only reports | Check `errors` and throw |
| `<style inline="inline">` in the output | `Render`, or no post processor | `RenderAsync` with `AngleSharpPostProcessor.Default` |
| `Invalid element 'mj-html-attributes'` | Not registered | `AddHtmlAttributes()` |
| Loop in a table renders once or not at all | Post processor moved the tokens | Merge data before rendering |
| `Unexpected text content`, conditions are gone | Tokens between components | Wrap them in `mj-raw` |
| `<b>` or `<br>` vanishes in a social, navbar, or accordion title label | These keep text only | Style with attributes or `mj-style` |
| Custom component ignores its attributes | `[Bind]` without the generator | `Binder.Attributes` |
| `mj-style` rule has no effect | Selector hits the outer element, or inline style wins | `.my-class div`, `!important` |
| Google Fonts request although no font was chosen | Default `font-family` is Ubuntu | `mj-all font-family`, or empty `Fonts` |
| Output differs between renders | Random ids in carousel or navbar | Fixed `IdGenerator` |
| `Style`, `Font` not found | Namespace | `using Mjml.Net.Helpers;` |
| `StrictValidator` not found | Namespace | `using Mjml.Net.Validators;` |
| `FixXML`, `Lax`, `XmlEntities`, `ValidatorFactory` not found | Removed after 1.x, still in the README | Delete them; use `Validator` |
| Ambiguous call `Render(null)` | Overloads for string, stream, reader | Check for `null` first |
| Templates missing after publish | Files not copied | `Content Include` ([aspnet-core-and-sending.md](aspnet-core-and-sending.md)) |

If nothing matches, cut the template down to the smallest failing case. Then
check the [source](https://github.com/SebastianStehle/mjml-net) at the tag of
the installed version.
