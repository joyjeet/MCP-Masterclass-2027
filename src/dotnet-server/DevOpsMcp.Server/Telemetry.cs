using System.Text.Json.Nodes;

namespace DevOpsMcp.Server;

/// <summary>get_application_health over the SAME synthetic file the Python server reads (sample-data/telemetry).</summary>
public sealed class Telemetry
{
    public static readonly string[] Services = ["orders-api", "payments-api", "inventory-api"];
    readonly JsonObject _health = JsonNode.Parse(File.ReadAllText(CoursePaths.SampleData("telemetry/health.json")))!.AsObject();

    public JsonObject GetApplicationHealth(string? service)
    {
        if (service is null || !Services.Contains(service))
            throw new ToolFailure("INVALID_ARGUMENT", $"service must be one of {string.Join(", ", Services)}");
        var svc = _health["services"]![service]!;
        return new JsonObject
        {
            ["service"] = service,
            ["status"] = svc["status"]!.DeepClone(),
            ["checks"] = svc["checks"]!.DeepClone(),
            ["observed_at"] = _health["observed_at"]!.DeepClone(),
            ["data_source"] = "synthetic",
        };
    }
}
