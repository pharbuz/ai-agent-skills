# mjml-dotnet examples

Copy-and-adapt files for Mjml.Net 4.16.0 on .NET 10.

| File | Shows | Validation |
|---|---|---|
| [MjmlTemplateRenderer.cs](MjmlTemplateRenderer.cs) | Compile MJML once, cache, merge Liquid data with HTML encoding, reject invalid templates | Compiled, tested |
| [SafeDirectoryFileLoader.cs](SafeDirectoryFileLoader.cs) | `IFileLoader` with root containment, cycle guard, and errors for missing files | Compiled, tested |
| [CalloutComponent.cs](CalloutComponent.cs) | Custom component without `[Bind]` | Compiled, tested |
| [Program.cs](Program.cs) | ASP.NET Core registration and a development-only preview | Compiled, run, endpoint requested |
| [MjmlTemplateTests.cs](MjmlTemplateTests.cs) | xUnit tests over all templates, merging, loader safety | **Executed: 8 of 8 passed** |
| [Templates/](Templates/) | Order confirmation with theme, header, and footer partials | Rendered, viewed in Chrome. Not tested in email clients |

Packages: `Mjml.Net`, `Fluid.Core` (tested with 3.0.1), and for the tests
`xunit`, `xunit.runner.visualstudio`, and `Microsoft.NET.Test.Sdk`.

The templates must reach the output directory:

```xml
<ItemGroup>
  <Content Include="Templates/**/*.mjml" CopyToOutputDirectory="PreserveNewest" />
</ItemGroup>
```
