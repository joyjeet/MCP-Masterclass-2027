using DevOpsMcp.Server;

namespace DevOpsMcp.Tests;

/// <summary>Controllable clock for expiry tests.</summary>
public sealed class FakeClock(DateTimeOffset start) : TimeProvider
{
    public DateTimeOffset Now { get; set; } = start;
    public override DateTimeOffset GetUtcNow() => Now;
}

/// <summary>Stands in for the human approval CLI (same INSERT the Python approval_cli performs).</summary>
public static class HumanApprover
{
    public static string Approve(WorkItemStore store, string draftId, string requester, DateTimeOffset now, TimeSpan? ttl = null)
    {
        var c = store.Connection;
        using var read = c.CreateCommand();
        read.CommandText = "SELECT payload_sha256 FROM drafts WHERE draft_id=$d";
        read.Parameters.AddWithValue("$d", draftId);
        var sha = (string)read.ExecuteScalar()!;
        var id = "APR-" + Guid.NewGuid().ToString("N")[..16];
        using var cmd = c.CreateCommand();
        cmd.CommandText = "INSERT INTO approvals VALUES ($a,$d,'create_work_item','sandbox:workitems',$s,$r,'human:reviewer',$t,$e,NULL,NULL)";
        cmd.Parameters.AddWithValue("$a", id);
        cmd.Parameters.AddWithValue("$d", draftId);
        cmd.Parameters.AddWithValue("$s", sha);
        cmd.Parameters.AddWithValue("$r", requester);
        cmd.Parameters.AddWithValue("$t", now.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'"));
        cmd.Parameters.AddWithValue("$e", (now + (ttl ?? TimeSpan.FromMinutes(15))).UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'"));
        cmd.ExecuteNonQuery();
        return id;
    }
}
