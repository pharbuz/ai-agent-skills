# Testing Email Templates

Complete file: [MjmlTemplateTests.cs](../examples/MjmlTemplateTests.cs).

| Test | Catches |
|---|---|
| Every `*.mjml` compiles strictly with no real errors | Typos, unsupported attributes, wrong nesting, swallowed siblings, missing includes (when the loader throws) |
| Merge with hostile data (`<b>`, `&`, quotes, non-ASCII) | Missing encoding |
| No `{{` or `{%` after merging | Broken or misplaced tokens |
| Text from each partial is present | Lost includes |
| Loader rejects `../`, absolute, and missing paths | Path traversal |

The first test gives the most value. Discover files from the directory, so new
templates are covered without a code change.

```csharp
public static TheoryData<string> Templates() =>
    new(Directory.GetFiles(Root, "*.mjml").Select(x => Path.GetFileNameWithoutExtension(x)!));
```

## Asserting on HTML

- Assert on content, links, and a few styles, not on whole documents.
- Set `Beautify = false`, so that indentation doesn't matter.
- For real snapshots, use a fixed id generator
  ([rendering-api.md](rendering-api.md#deterministic-output)), and expect to
  update them with each Mjml.Net release.
- Use the real `MjmlRenderer`. It is fast and has no dependencies, so mocking
  `IMjmlRenderer` only hides errors.

## What unit tests can't show

They don't prove how Outlook, Gmail, or Apple Mail display the email. Capture
messages with a local SMTP server such as Mailpit or smtp4dev during
development, and check important templates in real clients or a preview service.
