using DevOpsMcp.Server;

namespace DevOpsMcp.Tests;

/// <summary>Same approval/idempotency matrix as the Python tests (prompt §34).</summary>
public sealed class WorkItemStoreTests : IDisposable
{
    static readonly CallerIdentity Alice = new("user:alice", new HashSet<string> { "workitems.read", "workitems.write" });
    static readonly CallerIdentity Bob = new("user:bob", new HashSet<string> { "workitems.read", "workitems.write" });
    const string Key = "retry-key-0000000001";
    readonly string _path = Path.Combine(Path.GetTempPath(), $"wi-{Guid.NewGuid():N}.sqlite");
    readonly FakeClock _clock = new(new DateTimeOffset(2027, 1, 12, 10, 0, 0, TimeSpan.Zero));
    readonly WorkItemStore _s;

    public WorkItemStoreTests() => _s = new WorkItemStore(_path, _clock);

    public void Dispose()
    {
        _s.Dispose();
        Microsoft.Data.Sqlite.SqliteConnection.ClearAllPools();
        foreach (var f in Directory.GetFiles(Path.GetDirectoryName(_path)!, Path.GetFileName(_path) + "*")) File.Delete(f);
    }

    string Draft(CallerIdentity? who = null, string severity = "sev2") =>
        (string)_s.Prepare((who ?? Alice).Actor, "Orders API DB pool exhaustion", "Pool exhausted", "orders-api", severity, ["DB_POOL_TIMEOUT x120"])["draft_id"]!;

    string Approve(string draft, CallerIdentity? who = null) => HumanApprover.Approve(_s, draft, (who ?? Alice).Actor, _clock.Now);
    long Count() { using var c = _s.Connection.CreateCommand(); c.CommandText = "SELECT COUNT(*) FROM work_items"; return (long)c.ExecuteScalar()!; }
    static string CodeOf(Action a) => Assert.Throws<ToolFailure>(a).Code;

    [Fact]
    public void ValidApprovalCreatesExactlyOne()
    {
        var d = Draft();
        var r = _s.Create(Alice, d, Approve(d), Key);
        Assert.True((bool)r["created"]!);
        Assert.Equal("WI-1004", (string)r["work_item"]!["id"]!);
        Assert.Equal(4, Count());
    }

    [Fact] public void MissingApproval() { var d = Draft(); Assert.Equal("APPROVAL_REQUIRED", CodeOf(() => _s.Create(Alice, d, "", Key))); Assert.Equal(3, Count()); }
    [Fact] public void ModelInventedApproval() { var d = Draft(); Assert.Equal("APPROVAL_INVALID", CodeOf(() => _s.Create(Alice, d, "auto-approved", Key))); }

    [Fact]
    public void ExpiredApproval()
    {
        var d = Draft();
        var a = Approve(d);
        _clock.Now += TimeSpan.FromMinutes(16);
        Assert.Equal("APPROVAL_INVALID", CodeOf(() => _s.Create(Alice, d, a, Key)));
        Assert.Equal(3, Count());
    }

    [Fact]
    public void ChangedPayloadAfterApproval()
    {
        var d = Draft();
        var a = Approve(d);
        using (var c = _s.Connection.CreateCommand()) { c.CommandText = $"UPDATE drafts SET payload_json=replace(payload_json,'sev2','sev1') WHERE draft_id='{d}'"; c.ExecuteNonQuery(); }
        Assert.Equal("APPROVAL_INVALID", CodeOf(() => _s.Create(Alice, d, a, Key)));
    }

    [Fact]
    public void UnauthorizedIdentity()
    {
        var d = Draft();
        var a = Approve(d);
        Assert.Equal("APPROVAL_INVALID", CodeOf(() => _s.Create(Bob, d, a, Key)));
        Assert.Equal("FORBIDDEN", CodeOf(() => _s.Create(new("user:alice", new HashSet<string> { "workitems.read" }), d, a, Key)));
        Assert.Equal("FORBIDDEN", CodeOf(() => _s.Create(new("", Alice.Scopes), d, a, Key)));
        Assert.Equal(3, Count());
    }

    [Fact]
    public void ReplayedApprovalWithNewKey()
    {
        var d = Draft();
        var a = Approve(d);
        _s.Create(Alice, d, a, Key);
        Assert.Equal("APPROVAL_INVALID", CodeOf(() => _s.Create(Alice, d, a, "different-key-000002")));
        Assert.Equal(4, Count());
    }

    [Fact]
    public void LostResponseIdenticalRetryReturnsOriginal()
    {
        var d = Draft();
        var a = Approve(d);
        var first = _s.Create(Alice, d, a, Key);
        _clock.Now += TimeSpan.FromHours(2); // even after the approval expired
        var again = _s.Create(Alice, d, a, Key);
        Assert.False((bool)again["created"]!);
        Assert.Equal((string)first["work_item"]!["id"]!, (string)again["work_item"]!["id"]!);
        Assert.Equal((string)first["audit_id"]!, (string)again["audit_id"]!);
        Assert.Equal(4, Count());
    }

    [Fact]
    public void KeyReuseWithDifferentParametersOrIdentity()
    {
        var d1 = Draft();
        _s.Create(Alice, d1, Approve(d1), Key);
        var d2 = Draft(severity: "sev3");
        Assert.Equal("IDEMPOTENCY_CONFLICT", CodeOf(() => _s.Create(Alice, d2, Approve(d2), Key)));
        var d3 = Draft(Bob);
        Assert.Equal("IDEMPOTENCY_CONFLICT", CodeOf(() => _s.Create(Bob, d3, Approve(d3, Bob), Key)));
        Assert.Equal(4, Count());
    }

    [Fact]
    public async Task ConcurrentDuplicatesCreateOne()
    {
        var d = Draft();
        var a = Approve(d);
        // separate connections = separate server processes sharing one database file
        var tasks = Enumerable.Range(0, 8).Select(_ => Task.Run(() =>
        {
            using var s = new WorkItemStore(_path, _clock);
            return s.Create(Alice, d, a, Key);
        })).ToArray();
        var results = await Task.WhenAll(tasks);
        Assert.Single(results, r => (bool)r["created"]!);
        Assert.Single(results.Select(r => (string)r["work_item"]!["id"]!).Distinct());
        Assert.Equal(4, Count());
    }

    [Fact]
    public void AuditRecordsOutcomes()
    {
        var d = Draft();
        var a = Approve(d);
        CodeOf(() => _s.Create(Alice, d, "auto-approved", Key));
        _s.Create(Alice, d, a, Key);
        _s.Create(Alice, d, a, Key);
        var outcomes = _s.AuditLog().Select(x => x.Outcome).ToList();
        Assert.Contains("REJECTED_APPROVAL_INVALID", outcomes);
        Assert.Single(outcomes, o => o == "CREATED");
        Assert.Single(outcomes, o => o == "IDEMPOTENT_REPLAY");
    }

    [Theory]
    [InlineData("x", "orders-api", "sev2")]
    [InlineData("Valid title", "prod-db", "sev2")]
    [InlineData("Valid title", "orders-api", "critical")]
    public void PrepareValidates(string title, string service, string severity) =>
        Assert.Equal("INVALID_ARGUMENT", CodeOf(() => _s.Prepare("user:alice", title, "", service, severity, null)));

    [Fact]
    public void Reads()
    {
        Assert.Equal("active", (string)_s.Get("WI-1001")["state"]!);
        Assert.Equal("NOT_FOUND", CodeOf(() => _s.Get("WI-9999")));
        Assert.Equal("INVALID_ARGUMENT", CodeOf(() => _s.Get("1001; DROP TABLE work_items")));
        Assert.Equal(2, _s.List(null, "orders-api", 20)["items"]!.AsArray().Count);
        Assert.Equal("INVALID_ARGUMENT", CodeOf(() => _s.List(null, null, 0)));
    }
}
