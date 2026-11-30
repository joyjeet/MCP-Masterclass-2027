using System.Text.Json;
using System.Text.Json.Nodes;

namespace DevOpsMcp.Server;

/// <summary>Output schemas published on tools/list come straight from the shared contract (definitions inlined).</summary>
public static class ContractSchemas
{
    static readonly JsonObject Contract = JsonNode.Parse(File.ReadAllText(CoursePaths.Contracts("tool-contracts.v1.json")))!.AsObject();

    public static JsonElement Output(string tool)
    {
        var spec = Contract["tools"]!.AsArray().First(t => (string)t!["name"]! == tool)!;
        var schema = Inline(spec["output_schema"]!.DeepClone());
        return JsonSerializer.SerializeToElement(schema);
    }

    static JsonNode Inline(JsonNode node)
    {
        if (node is JsonObject o)
        {
            if (o.Count == 1 && o["$ref"] is JsonValue r && ((string)r!).StartsWith("#/definitions/", StringComparison.Ordinal))
                return Inline(Contract["definitions"]![((string)r!).Split('/')[^1]]!.DeepClone());
            var copy = new JsonObject();
            foreach (var kv in o) copy[kv.Key] = kv.Value is null ? null : Inline(kv.Value.DeepClone());
            return copy;
        }
        if (node is JsonArray a) return new JsonArray(a.Select(x => x is null ? null : Inline(x.DeepClone())).ToArray());
        return node;
    }
}
