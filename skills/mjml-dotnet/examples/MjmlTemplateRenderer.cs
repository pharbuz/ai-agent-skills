using System.Collections.Concurrent;
using System.Text.Encodings.Web;
using System.Text.Unicode;
using Fluid;
using Mjml.Net;
using Mjml.Net.Validators;

namespace MyApp.Email;

public sealed class MjmlValidationException(string template, IReadOnlyList<ValidationError> errors)
    : Exception($"Template '{template}' is invalid:{Environment.NewLine}{string.Join(Environment.NewLine, errors.Select(Format))}")
{
    public IReadOnlyList<ValidationError> Errors { get; } = errors;

    private static string Format(ValidationError e) =>
        $"{e.Position.File ?? "(root)"}({e.Position.LineNumber},{e.Position.LinePosition}): {e.Type}: {e.Error}";
}

/// <summary>
/// Compiles each MJML file once, then merges recipient data into the cached HTML with Liquid.
/// Register as a singleton.
/// </summary>
/// <remarks>
/// This order (MJML first, data second) only works without post processors.
/// </remarks>
public sealed class MjmlTemplateRenderer(IMjmlRenderer mjml, string templateRoot)
{
    // Encodes markup, but keeps letters such as "ż" readable instead of "&#x17C;".
    private static readonly HtmlEncoder Encoder = HtmlEncoder.Create(UnicodeRanges.All);
    private static readonly FluidParser Parser = new();
    private readonly ConcurrentDictionary<string, IFluidTemplate> cache = new();

    /// <param name="name">A template name from code. Never pass user input.</param>
    /// <param name="model">Values for the template. Fluid exposes dictionaries without registration.</param>
    public async ValueTask<string> RenderAsync(string name, IDictionary<string, object> model)
    {
        var template = cache.GetOrAdd(name, Compile);
        var context = new TemplateContext();

        foreach (var (key, value) in model)
        {
            context.SetValue(key, value);
        }

        // The encoder is what protects {{ values }} against HTML injection.
        return await template.RenderAsync(context, Encoder);
    }

    /// <summary>Compiles MJML to HTML that still contains the Liquid tokens.</summary>
    public string CompileMjml(string name)
    {
        var options = new MjmlOptions
        {
            Beautify = false,
            Validator = StrictValidator.Instance,
            FileLoader = () => new SafeDirectoryFileLoader(templateRoot),
        };

        var (html, allErrors) = mjml.Render(File.ReadAllText(Path.Combine(templateRoot, name + ".mjml")), options);

        // Even StrictValidator only reports. Rejecting the template is up to the caller.
        var errors = allErrors.Where(e => !IsMjClassFalsePositive(e)).ToList();

        return errors.Count == 0 ? html : throw new MjmlValidationException(name, errors);
    }

    private IFluidTemplate Compile(string name) =>
        Parser.TryParse(CompileMjml(name), out var template, out var error)
            ? template
            : throw new InvalidOperationException($"Liquid error in '{name}': {error}");

    // Mjml.Net 4.16.0 applies mj-class correctly, but its validators report it as unknown.
    private static bool IsMjClassFalsePositive(ValidationError e) =>
        e.Type == ValidationErrorType.UnknownAttribute && e.Error.StartsWith("'mj-class' ", StringComparison.Ordinal);
}
