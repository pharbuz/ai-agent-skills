# mj-include and File Loaders

Sources: [mj-include](https://documentation.mjml.io/#mj-include), Mjml.Net
4.16.0 source and tests.

```xml
<mj-include path="partials/header.mjml" />
<mj-include path="styles.css" type="css" />
<mj-include path="inline.css" type="css" css-inline="inline" />
<mj-include path="legal.html" type="html" />
```

| `type` | Result |
|---|---|
| `mjml` (default) | Parsed and inserted. An outer `mjml` / `mj-body` is unwrapped. `mj-head` content moves to the document head, even when included from the body |
| `css` | Like `mj-style`. `css-inline="inline"` needs a post processor |
| `html` | Like `mj-raw` |

Without `type`, the extensions `.css` and `.html` select the type (Node MJML
requires the attribute; write it for portability).

An MJML partial holds whatever fits where it is included: sections for a
body-level include, content components inside a column. Several top-level
elements are fine.

## The loader contract

```csharp
public interface IFileLoader { string? LoadText(string path); }
```

- `MjmlOptions.FileLoader` is a `Func<IFileLoader>`, called lazily, at most
  once per render. A loader may therefore hold per-render state.
- `LoadText` gets the raw `path`. It does **not** know the including file, so
  define every path as relative to one template root.
- `null` means the include disappears **without any error**. Throw instead.
- It is synchronous. For templates in a database or blob storage, load the
  partials first and serve them from a dictionary.
- MJML files are loaded while parsing, CSS and HTML files later while rendering.

The package has no disk loader, although the README mentions one. Use
[SafeDirectoryFileLoader.cs](../examples/SafeDirectoryFileLoader.cs).

## Don't use InMemoryFileLoader with folders

`Tests.Internal.InMemoryFileLoader` (public, odd namespace) treats each file as
the parent of the next one. After `partials/header.mjml`, the path
`partials/footer.mjml` becomes `partials/partials/footer.mjml` and is lost.
This is enough:

```csharp
public sealed class DictionaryFileLoader(IReadOnlyDictionary<string, string> files) : IFileLoader
{
    public string LoadText(string path) =>
        files.TryGetValue(path, out var text) ? text : throw new FileNotFoundException($"Unknown include '{path}'.");
}
```

Add the include counter from `SafeDirectoryFileLoader` if the files can form a
cycle.

## Security

Node MJML 5 disables includes by default and sandboxes paths. Mjml.Net has
no includes until you set a loader, but then your loader is the **only**
protection:

- Resolve to a full path and require the template root as prefix.
- Limit the number of includes. A cycle overflows the stack and kills the
  process; `try`/`catch` cannot stop it.
- For MJML written by users, prefer an allowlist dictionary, or no loader.
- The example does not resolve symbolic links. Keep the template root
  writable only by deployment.
