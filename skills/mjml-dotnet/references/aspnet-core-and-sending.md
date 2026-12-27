# ASP.NET Core Integration and Sending

Full program: [examples/Program.cs](../examples/Program.cs).

## Registration

```csharp
builder.Services.AddSingleton<IMjmlRenderer>(_ => new MjmlRenderer().Add<CalloutComponent>());

builder.Services.AddSingleton(sp => new MjmlTemplateRenderer(
    sp.GetRequiredService<IMjmlRenderer>(),
    Path.Combine(builder.Environment.ContentRootPath, "Templates")));
```

The library has no DI package. Both types are singletons: the renderer pools
buffers, and the template renderer caches compiled templates.

## Template files

```xml
<ItemGroup>
  <Content Include="Templates/**/*.mjml" CopyToOutputDirectory="PreserveNewest" />
</ItemGroup>
```

Forgetting this works locally from the project directory and fails after
`dotnet publish`. In class libraries, embedded resources are simpler:
implement `IFileLoader` over `Assembly.GetManifestResourceStream`.

The example cache never expires, so a template edit needs a restart (or
`dotnet watch`). Skip the cache in development if that is annoying.

## Preview

Map a preview endpoint only inside `if (app.Environment.IsDevelopment())`, with
sample data. Never expose an endpoint that renders posted MJML without
authentication, a size limit, and a restricted loader.

## Sending with MailKit

Mjml.Net only produces HTML. Checked against MailKit 5.2.0:

```csharp
using MailKit.Net.Smtp;
using MailKit.Security;
using MimeKit;

var message = new MimeMessage();
message.From.Add(new MailboxAddress("Example Shop", "shop@example.com"));
message.To.Add(MailboxAddress.Parse(recipient));
message.Subject = "Order confirmation";
message.Body = new BodyBuilder { HtmlBody = html, TextBody = text }.ToMessageBody();

using var smtp = new SmtpClient();
await smtp.ConnectAsync(host, 587, SecureSocketOptions.StartTls, ct);
await smtp.AuthenticateAsync(user, password, ct);
await smtp.SendAsync(new SmtpSendRequest(message), ct);   // MailKit 4.x: SendAsync(message, ct)
await smtp.DisconnectAsync(true, ct);
```

- Use the MailKit `SmtpClient`, not `System.Net.Mail.SmtpClient`. Both names
  exist, so check the `using`.
- Always set `TextBody`. Write a separate short text template; stripping tags
  from the generated table HTML gives poor results.
- Read credentials from configuration or a secret store.
- Send from a background job, not in the request, and make it idempotent.
  Render before queuing if the email must show the data as it was.
