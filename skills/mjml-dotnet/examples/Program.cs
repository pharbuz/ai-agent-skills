using Mjml.Net;
using MyApp.Email;

var builder = WebApplication.CreateBuilder(args);

// One renderer for the whole process: rendering is thread safe and pools its buffers.
// Add<T>() is not thread safe, so register components here and never later.
builder.Services.AddSingleton<IMjmlRenderer>(_ => new MjmlRenderer().Add<CalloutComponent>());

builder.Services.AddSingleton(sp => new MjmlTemplateRenderer(
    sp.GetRequiredService<IMjmlRenderer>(),
    Path.Combine(builder.Environment.ContentRootPath, "Templates")));

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    // Browser preview with sample data. Keep it out of production.
    app.MapGet("/dev/email/order-confirmation", async (MjmlTemplateRenderer templates) =>
        Results.Content(await templates.RenderAsync("order-confirmation", SampleData.Order), "text/html; charset=utf-8"));
}

app.Run();

public static class SampleData
{
    public static readonly Dictionary<string, object> Order = new()
    {
        ["customer"] = "Zażółć <Gęślą>",
        ["order_url"] = "https://example.com/orders/42?a=1&b=2",
        ["items"] = new[]
        {
            new Dictionary<string, object> { ["name"] = "Keyboard", ["price"] = "199.00" },
            new Dictionary<string, object> { ["name"] = "Mouse & pad", ["price"] = "49.00" },
        },
    };
}
