# Custom Components in C#

Community MJML packages from npm don't work in Mjml.Net. Before writing a
component, check that a partial with `mj-include` is not enough. Write one when
you need parameters or logic.

Complete, tested example:
[CalloutComponent.cs](../examples/CalloutComponent.cs).

## Don't copy the upstream style

Components in the Mjml.Net repository use `partial` classes with
`[Bind("name")]` fields. A source generator fills them, and **the NuGet package
does not contain it**. In your project such code compiles, but the fields keep
their defaults and validators reject every attribute.

Read the merged attributes instead:

```csharp
var color = Binder.Attributes.GetValueOrDefault("accent-color", "#414141");
```

`Binder.Attributes` already applies `mj-class`, `mj-attributes`, and `mj-all`.

## Members

| Member | Meaning |
|---|---|
| `ComponentName` | Tag name, for example `mj-callout`. Reusing a built-in name replaces that component |
| `ContentType` | `Raw`: inner HTML, emit with `RenderRaw`. `Text`: inner text, read with `Binder.GetText()`. `Complex` (default): MJML children, emit with `RenderChildren` |
| `AllowedParents` | Used by validators. `null` allows any |
| `AllowedFields` | Attribute names and types (`AttributeTypes.*`). `null` disables attribute checks |
| `Render` | Writes HTML |
| `ActualWidth` | Available width in px, set before `Render` |

## Writing HTML

```csharp
renderer.StartElement("td").Attr("align", "left").Class("x").Style("color", color);
renderer.Content("text");
renderer.EndElement("td");
```

- Order matters and is enforced by the types: `Attr`, then `Class`, then `Style`.
- `null` values are skipped for optional attributes and styles.
- Pass `true` as second argument of `StartElement` for void elements.
- `mj-column` puts children in a table body, so a content component starts with
  `tr` and `td`.
- `StartConditional` / `EndConditional` write Outlook comments.
- `Attr` and `Content` don't encode. Encode data yourself.
- Use tables and inline styles, not flexbox or grid.

## Register

```csharp
var renderer = new MjmlRenderer().Add<CalloutComponent>();
```

`Add<T>` needs a public parameterless constructor and creates an instance per
element, so constructor injection is not possible. Register at startup only.

## Helpers

`IHelper` adds output at `HeadStart`, `HeadEnd`, `BodyStart`, or `BodyEnd` of
every document. Each helper is called for every target, so check it:

```csharp
public sealed class ColorSchemeHelper : IHelper
{
    public void Render(IHtmlRenderer renderer, HelperTarget target, GlobalContext context)
    {
        if (target == HelperTarget.HeadEnd)
        {
            renderer.Content("<meta name=\"color-scheme\" content=\"light dark\">");
        }
    }
}

renderer.Add(new ColorSchemeHelper());
```

These interfaces are not covered by upstream's stability promise. Test custom
components on every package update.
