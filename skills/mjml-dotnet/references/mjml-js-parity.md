# Differences from Node MJML

The official docs describe MJML 5 for Node.js. Mjml.Net is a port of MJML 4.
This list compares every attribute table in the docs with the attributes in
Mjml.Net 4.16.0.

## Documented, but not implemented

Without a validator, all of these are ignored silently.

| Element | Attributes | Alternative |
|---|---|---|
| `mjml` | `owa` | `MjmlOptions.ForceOWAQueries = true` |
| `mj-body` | `id` | None |
| `mj-section` | `gutter` | Column padding |
| `mj-wrapper` | `gap` | Section padding |
| `mj-button` | `title` | `mj-html-attributes` |
| `mj-social` | `border` | Own icon images with a border |
| `mj-social-element` | `border`, `icon-position` | Same |
| `mj-accordion-title` | `font-weight` | `mj-style` with a `css-class` selector |
| `mj-raw` | `position="file-start"` | A `mj-raw` placed before `mj-head` and `mj-body` is written before the doctype anyway |

## Same name, different behavior

| Topic | Node MJML | Mjml.Net 4.16.0 |
|---|---|---|
| Strict validation | Throws, no output | Returns errors **and** HTML |
| Default validation | `soft` | None |
| `mj-class` | Valid | Applied, but reported as unknown |
| Self-closed ending tags | Accepted | Swallow the following siblings |
| Minified `mj-attributes` | Accepted | Loses every second self-closed entry |
| Includes | Disabled by default in 5, then sandboxed | Need a loader, no sandbox |
| Relative include paths | From the including file | Your loader decides, without knowing that file |
| `mj-font` | Only if used | Always written |
| `inline="inline"` styles | Built in | Post processor and `RenderAsync` |
| `mj-html-attributes` | Built in | Registration, post processor, and `RenderAsync` |
| `beautify` | `false` by default | `true` by default |
| Comments | Kept by default | Removed by default |
| HTML inside `mj-accordion-title`, `mj-social-element`, `mj-navbar-link` | Kept | Tags are stripped, text stays |

Checked by running MJML 5.4.1: strict and default validation, self-closed
ending tags, minified `mj-attributes`, `mj-font`, comments, and HTML in
`mj-accordion-title`. The other Node entries come from the docs.

## Only in Mjml.Net

`mj-msobutton` is built in (npm community package in Node). `mj-list` / `mj-li`
exist after `AddList()`.

## Options

| Node | Mjml.Net |
|---|---|
| `beautify` | `Beautify` |
| `minify`, `minifyOptions` | None. `Beautify = false`, then a separate HTML minifier if needed |
| `validationLevel: 'strict' / 'soft' / 'skip'` | `StrictValidator.Instance` / `SoftValidator.Instance` / `null`, plus your own rejection |
| `keepComments` | `KeepComments` |
| `fonts` | `Fonts` |
| `ignoreIncludes`, `filePath`, `includePath` | `FileLoader` |
| `preprocessors` | Change the string before `Render` |
| `sanitizeStyles`, `templateSyntax`, `allowMixedSyntax` | None. See [templating-and-data.md](templating-and-data.md) |
| `juicePreserveTags` | None |
| `.mjmlconfig`, npm components | `renderer.Add<T>()` |
| JSON input | None. MJML markup only |

## When Node MJML is the better choice

Use it if templates depend on `gutter`, npm components, or exact MJML 5 output,
or if designers already build HTML with the CLI. Compile to HTML in the build and
merge data in .NET.
