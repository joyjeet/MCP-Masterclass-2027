namespace DevOpsMcp.Server;

/// <summary>An expected, client-visible failure with a stable contract code (contracts/tool-contracts.v1.json).</summary>
public sealed class ToolFailure(string code, string message) : Exception($"{code}: {message}")
{
    public static readonly IReadOnlySet<string> Codes = new HashSet<string>
    {
        "INVALID_ARGUMENT", "NOT_FOUND", "FORBIDDEN", "APPROVAL_REQUIRED", "APPROVAL_INVALID",
        "IDEMPOTENCY_CONFLICT", "PAYLOAD_TOO_LARGE",
    };

    public string Code { get; } = Codes.Contains(code) ? code : throw new ArgumentException($"unknown code {code}");
    public string Detail { get; } = message;
}
