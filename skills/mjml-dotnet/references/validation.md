# Validation

Verified against Mjml.Net 4.16.0.

## What each level reports

| Problem | No validator | `SoftValidator` | `StrictValidator` |
|---|---|---|---|
| Unknown element | yes | yes | yes |
| Text outside ending tags | yes | yes | yes |
| Broken or unclosed tags | yes | yes | yes |
| Unknown attribute | no | yes | yes |
| Wrong parent, missing `mj-body` | no | yes | yes |
| Invalid attribute value | no | no | yes |
| Missing include | no | no | no |
| Pixel width inside `mj-group` | no | no | no |

**No level blocks rendering.** `StrictValidator` returns errors next to complete
HTML. In Node MJML `strict` throws, so ported code often has a hidden gap here.

## Results

`ValidationErrors` is a `List<ValidationError>`. Each error has `Error` (text),
`Type`, and `Position` (`LineNumber`, `LinePosition`, `File`).

`ValidationErrorType`: `Other`, `InvalidAttribute`, `InvalidParent`,
`UnknownAttribute`, `UnknownElement`, `UnexpectedText`, `InvalidHtml`.

`Position.File` is the include path for problems inside an include and `null`
in the root template. For "Unexpected end element" errors it holds the
**element name** instead. Only the first such error is reported per document.

## False positive: mj-class

Both validators report `'mj-class' is not a valid attribute of ...` although
the class is applied. Filter exactly this case:

```csharp
var real = errors.Where(e => !(e.Type == ValidationErrorType.UnknownAttribute
    && e.Error.StartsWith("'mj-class' ", StringComparison.Ordinal))).ToList();
```

Do not filter all `UnknownAttribute` errors. They are how you notice typos and
attributes that Mjml.Net does not implement, such as `gutter`.

`StrictValidator` also rejects some valid CSS: `hsl()` colors and
`width="auto"` on `mj-table`. Prefer hex colors to weakening the validator.

## Policy

- **Developer-owned templates**: strict, fail in tests, and throw at first use.
- **User-edited templates**: strict on save, return errors with positions to
  the editor, and refuse to publish. At send time use the last valid version.
- Never log and continue for transactional email. A dropped element can be the
  payment link.
