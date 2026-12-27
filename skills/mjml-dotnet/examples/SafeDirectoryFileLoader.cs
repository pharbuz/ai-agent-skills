using Mjml.Net;

namespace MyApp.Email;

/// <summary>
/// Resolves mj-include paths against one root directory.
/// Create a new instance per render: MjmlOptions.FileLoader is a factory for this reason.
/// </summary>
/// <remarks>
/// IFileLoader receives the raw path only, never the including file, so every include
/// path is relative to the root, also inside nested partials.
/// </remarks>
public sealed class SafeDirectoryFileLoader(string rootDirectory, int maxIncludes = 100) : IFileLoader
{
    private readonly string root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(rootDirectory)) + Path.DirectorySeparatorChar;
    private int includes;

    public string LoadText(string path)
    {
        // Mjml.Net has no cycle detection. A partial that includes itself ends in a
        // StackOverflowException, which cannot be caught and kills the process.
        if (++includes > maxIncludes)
        {
            throw new InvalidOperationException($"More than {maxIncludes} mj-include files. Check '{path}' for a cycle.");
        }

        var fullPath = Path.GetFullPath(Path.Combine(root, path));

        if (!fullPath.StartsWith(root, StringComparison.Ordinal))
        {
            throw new UnauthorizedAccessException($"mj-include path '{path}' leaves the template directory.");
        }

        // Returning null would drop the include silently, without a validation error.
        return File.Exists(fullPath)
            ? File.ReadAllText(fullPath)
            : throw new FileNotFoundException($"mj-include file '{path}' was not found.", fullPath);
    }
}
