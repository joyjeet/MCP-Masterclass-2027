namespace DevOpsMcp.Server;

/// <summary>
/// Who is calling and what they may do. On local stdio there is no network authentication, so the identity is set by
/// whoever starts the server (DEVOPS_MCP_ACTOR, DEVOPS_MCP_SCOPES), never by the model. Remote hosts (Part 2) build this
/// from a validated Entra token instead.
/// </summary>
public sealed record CallerIdentity(string Actor, IReadOnlySet<string> Scopes)
{
    public static CallerIdentity FromEnvironment()
    {
        var actor = Environment.GetEnvironmentVariable("DEVOPS_MCP_ACTOR") ?? $"local:{Environment.UserName}";
        var scopes = (Environment.GetEnvironmentVariable("DEVOPS_MCP_SCOPES") ?? "diagnostics.read workitems.read")
            .Split(' ', StringSplitOptions.RemoveEmptyEntries).ToHashSet();
        return new CallerIdentity(actor, scopes);
    }
}
