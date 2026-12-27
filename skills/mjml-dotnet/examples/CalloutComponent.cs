using Mjml.Net;

namespace MyApp.Email;

/// <summary>
/// Usage: &lt;mj-callout accent-color="#0b5fff"&gt;Any &lt;b&gt;HTML&lt;/b&gt;&lt;/mj-callout&gt;.
/// Register with: new MjmlRenderer().Add&lt;CalloutComponent&gt;().
/// </summary>
/// <remarks>
/// The NuGet package does not ship the source generator behind [Bind], so [Bind] fields
/// stay at their defaults outside the Mjml.Net repository. Read Binder.Attributes instead.
/// </remarks>
public sealed class CalloutComponent : Component
{
    private static readonly AllowedParents Parents = ["mj-column", "mj-hero"];

    private static readonly AllowedAttributes Fields = new()
    {
        ["accent-color"] = AttributeTypes.Color,
        ["background-color"] = AttributeTypes.Color,
        ["css-class"] = AttributeTypes.String,
        ["padding"] = AttributeTypes.FourPixelsOrPercent,
    };

    public override string ComponentName => "mj-callout";

    // Raw: an ending tag whose inner HTML is passed through. Complex: contains MJML children.
    public override ContentType ContentType => ContentType.Raw;

    // Used by the validators only. Null disables the check.
    public override AllowedParents? AllowedParents => Parents;

    public override AllowedAttributes? AllowedFields => Fields;

    public override void Render(IHtmlRenderer renderer, GlobalContext context)
    {
        // Already merged: inline > mj-class > mj-attributes > mj-all.
        var attributes = Binder.Attributes;

        string Get(string name, string fallback) => attributes.GetValueOrDefault(name, fallback);

        // mj-column wraps its children in <table><tbody>, so a component starts with a row.
        renderer.StartElement("tr");
        renderer.StartElement("td")
            .Class(attributes.GetValueOrDefault("css-class"))
            .Style("background-color", Get("background-color", "#f4f6f8"))
            .Style("border-left", $"4px solid {Get("accent-color", "#414141")}")
            .Style("font-family", Get("font-family", "Arial, sans-serif"))
            .Style("font-size", "14px")
            .Style("line-height", "1.5")
            .Style("padding", Get("padding", "12px 16px"));

        RenderRaw(renderer);

        renderer.EndElement("td");
        renderer.EndElement("tr");
    }
}
