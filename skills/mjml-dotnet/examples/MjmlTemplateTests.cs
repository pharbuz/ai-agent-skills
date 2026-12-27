using Mjml.Net;
using MyApp.Email;
using Xunit;

namespace MyApp.Tests;

public sealed class MjmlTemplateTests
{
    private static readonly string Root = Path.Combine(AppContext.BaseDirectory, "Templates");
    private static readonly IMjmlRenderer Mjml = new MjmlRenderer().Add<CalloutComponent>();
    private readonly MjmlTemplateRenderer sut = new(Mjml, Root);

    // Finds new templates automatically. Partials are covered through the templates that include them.
    public static TheoryData<string> Templates() =>
        new(Directory.GetFiles(Root, "*.mjml").Select(x => Path.GetFileNameWithoutExtension(x)!));

    [Theory]
    [MemberData(nameof(Templates))]
    public void Template_compiles_without_errors(string name) =>
        Assert.NotEmpty(sut.CompileMjml(name));

    [Fact]
    public async Task Values_are_merged_and_encoded()
    {
        var html = await sut.RenderAsync("order-confirmation", SampleData.Order);

        Assert.Contains("Zażółć &lt;Gęślą&gt;", html);
        Assert.Contains("Mouse &amp; pad", html);
        Assert.Contains("href=\"https://example.com/orders/42?a=1&amp;b=2\"", html);
        Assert.DoesNotContain("{{", html);
        Assert.DoesNotContain("{%", html);
    }

    [Fact]
    public async Task Includes_theme_and_custom_component_are_applied()
    {
        var html = await sut.RenderAsync("order-confirmation", SampleData.Order);

        Assert.Contains("logo.png", html);              // first include
        Assert.Contains("1 Main Street", html);         // later include from the same folder
        Assert.Contains("font-size:24px", html);        // mj-class
        Assert.Contains("border-left:4px solid #0b5fff", html);
    }

    [Theory]
    [InlineData("../secret.mjml", typeof(UnauthorizedAccessException))]
    [InlineData("/etc/hosts", typeof(UnauthorizedAccessException))]
    [InlineData("partials/missing.mjml", typeof(FileNotFoundException))]
    public void Loader_rejects_bad_paths(string path, Type expected) =>
        Assert.Throws(expected, () => new SafeDirectoryFileLoader(Root).LoadText(path));

    [Fact]
    public void Include_cycle_fails_instead_of_overflowing_the_stack()
    {
        var dir = Directory.CreateTempSubdirectory();
        File.WriteAllText(Path.Combine(dir.FullName, "loop.mjml"), "<mj-include path=\"loop.mjml\" />");

        Assert.Throws<InvalidOperationException>(() => new MjmlTemplateRenderer(Mjml, dir.FullName).CompileMjml("loop"));
    }

    [Fact]
    public void Invalid_template_is_rejected_with_its_position()
    {
        var dir = Directory.CreateTempSubdirectory();
        File.WriteAllText(Path.Combine(dir.FullName, "bad.mjml"),
            "<mjml><mj-body><mj-section gutter=\"4%\"><mj-column></mj-column></mj-section></mj-body></mjml>");

        var ex = Assert.Throws<MjmlValidationException>(() => new MjmlTemplateRenderer(Mjml, dir.FullName).CompileMjml("bad"));

        Assert.Equal(ValidationErrorType.UnknownAttribute, Assert.Single(ex.Errors).Type);
    }
}
