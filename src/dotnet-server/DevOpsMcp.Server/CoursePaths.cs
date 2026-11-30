namespace DevOpsMcp.Server;

/// <summary>Finds the repository's shared files (sample-data/, contracts/). Override with DEVOPS_REPO_ROOT.</summary>
public static class CoursePaths
{
    public static string RepoRoot { get; } = Find();

    static string Find()
    {
        var env = Environment.GetEnvironmentVariable("DEVOPS_REPO_ROOT");
        if (!string.IsNullOrEmpty(env)) return env;
        foreach (var start in new[] { AppContext.BaseDirectory, Directory.GetCurrentDirectory() })
        {
            for (var d = new DirectoryInfo(start); d is not null; d = d.Parent)
                if (File.Exists(Path.Combine(d.FullName, "contracts", "tool-contracts.v1.json"))) return d.FullName;
        }
        throw new InvalidOperationException("repository root not found; set DEVOPS_REPO_ROOT");
    }

    public static string Contracts(string file) => Path.Combine(RepoRoot, "contracts", file);
    public static string SampleData(string rel) => Path.Combine(RepoRoot, "sample-data", rel);
}
