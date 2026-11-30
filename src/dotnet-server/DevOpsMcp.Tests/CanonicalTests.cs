using System.Text.Json.Nodes;
using DevOpsMcp.Server;

namespace DevOpsMcp.Tests;

public class CanonicalTests
{
    [Fact]
    public void MatchesSharedVectorsProducedByPython()
    {
        var doc = JsonNode.Parse(File.ReadAllText(CoursePaths.Contracts("canonical-vectors.v1.json")))!;
        var n = 0;
        foreach (var v in doc["vectors"]!.AsArray())
        {
            Assert.Equal((string)v!["canonical"]!, Canonical.Json(v["value"]));
            if (v["binding_sha256"] is JsonNode h)
                Assert.Equal((string)h!, Canonical.BindingHash(v["value"]!.AsObject()));
            n++;
        }
        Assert.True(n >= 6);
    }

    [Fact]
    public void RejectsNumbers() =>
        Assert.Throws<ArgumentException>(() => Canonical.Json(new JsonObject { ["n"] = 1 }));
}
