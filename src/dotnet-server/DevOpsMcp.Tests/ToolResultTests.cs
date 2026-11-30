using System.Text.Json;
using DevOpsMcp.Server;
using ModelContextProtocol.Protocol;

namespace DevOpsMcp.Tests;

public class ToolResultTests
{
    [Fact]
    public void SuccessHasStructuredContentAndIdenticalJsonText()
    {
        var r = DevOpsTools.Ok(new Telemetry().GetApplicationHealth("orders-api"));
        Assert.NotEqual(true, r.IsError);
        var text = Assert.IsType<TextContentBlock>(Assert.Single(r.Content)).Text;
        Assert.Equal(JsonSerializer.Serialize(r.StructuredContent), JsonSerializer.Serialize(JsonDocument.Parse(text).RootElement));
        Assert.Equal("synthetic", r.StructuredContent!.Value.GetProperty("data_source").GetString());
        Assert.True(r.StructuredContent.Value.TryGetProperty("observed_at", out _)); // snake_case, not observedAt
    }

    [Fact]
    public void ErrorUsesContractShape()
    {
        var r = DevOpsTools.Error("NOT_FOUND", "x");
        Assert.True(r.IsError);
        Assert.Null(r.StructuredContent); // would violate the success outputSchema in strict clients
        var text = Assert.IsType<TextContentBlock>(Assert.Single(r.Content)).Text;
        Assert.Equal("NOT_FOUND", JsonDocument.Parse(text).RootElement.GetProperty("error").GetProperty("code").GetString());
    }

    [Fact]
    public void OutputSchemasComeFromContract()
    {
        var s = ContractSchemas.Output("get_work_item");
        Assert.Contains("created_by", s.GetProperty("required").EnumerateArray().Select(e => e.GetString()));
        Assert.False(s.ToString().Contains("$ref", StringComparison.Ordinal));
    }
}
