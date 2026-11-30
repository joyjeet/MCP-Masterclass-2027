using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.RegularExpressions;
using Microsoft.Data.Sqlite;

namespace DevOpsMcp.Server;

/// <summary>
/// Sandbox work items in SQLite, schema contracts/workitems-schema.v1.sql (shared with Python devops_core and the
/// Python approval CLI). create_work_item check order (prompt §34):
/// 1 authenticated actor + workitems.write; 2 in ONE immediate transaction: idempotency record first (identical retry
/// returns the original; different actor/payload = IDEMPOTENCY_CONFLICT), then the human approval (draft, operation,
/// target, payload hash, requester, unused, unexpired), then consume approval + insert item + idempotency + audit; COMMIT.
/// </summary>
public sealed partial class WorkItemStore : IDisposable
{
    public static readonly string[] Severities = ["sev1", "sev2", "sev3", "sev4"];
    public static readonly string[] States = ["proposed", "active", "resolved", "closed"];
    static readonly TimeSpan DraftTtl = TimeSpan.FromMinutes(30);

    [GeneratedRegex("^WI-[0-9]{4,8}$")] private static partial Regex WorkItemId();
    [GeneratedRegex("^[A-Za-z0-9-]{16,64}$")] private static partial Regex IdempotencyKey();

    readonly SqliteConnection _db;
    readonly TimeProvider _clock;
    readonly Lock _gate = new();

    public WorkItemStore(string path, TimeProvider? clock = null)
    {
        _clock = clock ?? TimeProvider.System;
        _db = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, DefaultTimeout = 10 }.ToString());
        _db.Open();
        Exec("PRAGMA busy_timeout = 10000");
        Exec(File.ReadAllText(CoursePaths.Contracts("workitems-schema.v1.sql")));
        if (Scalar<long>("SELECT COUNT(*) FROM schema_info") == 0) Seed();
    }

    public void Dispose() => _db.Dispose();

    static string Iso(DateTimeOffset t) => t.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'");
    static DateTimeOffset Parse(string s) => DateTimeOffset.Parse(s, null, System.Globalization.DateTimeStyles.AssumeUniversal);
    DateTimeOffset Now => new(_clock.GetUtcNow().UtcDateTime.AddTicks(-(_clock.GetUtcNow().UtcDateTime.Ticks % TimeSpan.TicksPerSecond)), TimeSpan.Zero);

    void Seed()
    {
        using var tx = _db.BeginTransaction();
        Exec("INSERT INTO schema_info(version) VALUES (1)", tx);
        (string, string, string, string, string, string)[] seed =
        [
            ("WI-1001", "Orders API: add alert on DB pool saturation", "orders-api", "sev3", "active", "Alert when db-connection-pool usage > 90% for 5 minutes."),
            ("WI-1002", "Orders API: release DB connection before calling payments", "orders-api", "sev3", "proposed", "Design debt: a connection is held for the full payments call."),
            ("WI-1003", "Inventory API: upgrade client library", "inventory-api", "sev4", "resolved", "Routine upgrade."),
        ];
        foreach (var (id, title, svc, sev, state, desc) in seed)
            Exec("INSERT INTO work_items VALUES ($1,$2,$3,$4,$5,$6,'2027-01-05T10:00:00Z','seed','seed')", tx, id, title, svc, sev, state, desc);
        tx.Commit();
    }

    // ---------- reads ----------
    public JsonObject Get(string? id)
    {
        if (id is null || !WorkItemId().IsMatch(id)) throw new ToolFailure("INVALID_ARGUMENT", "id must match ^WI-[0-9]{4,8}$");
        lock (_gate)
            return ReadItem(id) ?? throw new ToolFailure("NOT_FOUND", $"work item {id} not found");
    }

    public JsonObject List(string? state, string? service, int limit)
    {
        if (state is not null && !States.Contains(state)) throw new ToolFailure("INVALID_ARGUMENT", $"state must be one of {string.Join(", ", States)}");
        if (service is not null && !Telemetry.Services.Contains(service)) throw new ToolFailure("INVALID_ARGUMENT", $"service must be one of {string.Join(", ", Telemetry.Services)}");
        if (limit is < 1 or > 50) throw new ToolFailure("INVALID_ARGUMENT", "limit must be an integer between 1 and 50");
        lock (_gate)
        {
            using var cmd = _db.CreateCommand();
            cmd.CommandText = "SELECT * FROM work_items WHERE ($s IS NULL OR state=$s) AND ($v IS NULL OR service=$v) ORDER BY id LIMIT $l";
            cmd.Parameters.AddWithValue("$s", (object?)state ?? DBNull.Value);
            cmd.Parameters.AddWithValue("$v", (object?)service ?? DBNull.Value);
            cmd.Parameters.AddWithValue("$l", limit);
            var items = new JsonArray();
            using var r = cmd.ExecuteReader();
            while (r.Read()) items.Add(Item(r));
            return new JsonObject { ["items"] = items };
        }
    }

    // ---------- prepare ----------
    public static JsonObject ValidatePayload(string? title, string? description, string? service, string? severity, IReadOnlyList<string>? evidence)
    {
        if (title is null || title.Length is < 5 or > 120) throw new ToolFailure("INVALID_ARGUMENT", "title must be 5-120 characters");
        if (description is null || description.Length > 4000) throw new ToolFailure("INVALID_ARGUMENT", "description must be a string of at most 4000 characters");
        if (service is null || !Telemetry.Services.Contains(service)) throw new ToolFailure("INVALID_ARGUMENT", $"service must be one of {string.Join(", ", Telemetry.Services)}");
        if (severity is null || !Severities.Contains(severity)) throw new ToolFailure("INVALID_ARGUMENT", $"severity must be one of {string.Join(", ", Severities)}");
        evidence ??= [];
        if (evidence.Count > 10 || evidence.Any(e => e is null || e.Length > 300)) throw new ToolFailure("INVALID_ARGUMENT", "evidence must be at most 10 strings of at most 300 characters");
        return new JsonObject
        {
            ["title"] = title, ["description"] = description, ["service"] = service, ["severity"] = severity,
            ["evidence"] = new JsonArray(evidence.Select(e => (JsonNode?)JsonValue.Create(e)).ToArray()),
        };
    }

    public JsonObject Prepare(string actor, string? title, string? description, string? service, string? severity, IReadOnlyList<string>? evidence)
    {
        var payload = ValidatePayload(title, description, service, severity, evidence);
        var draftId = "DRAFT-" + Guid.NewGuid().ToString("N")[..12];
        var sha = Canonical.BindingHash(payload);
        var now = Now;
        var expires = Iso(now + DraftTtl);
        lock (_gate)
            Exec("INSERT INTO drafts VALUES ($1,$2,$3,$4,$5,$6)", null, draftId, actor, Canonical.Json(payload), sha, Iso(now), expires);
        return new JsonObject
        {
            ["draft_id"] = draftId, ["payload_sha256"] = sha, ["expires_at"] = expires,
            ["next_step"] = "A human must approve this draft out-of-band before create_work_item will accept it.",
        };
    }

    // ---------- create (the only write) ----------
    public JsonObject Create(CallerIdentity caller, string? draftId, string? approvalId, string? idempotencyKey)
    {
        if (string.IsNullOrEmpty(caller.Actor)) throw new ToolFailure("FORBIDDEN", "caller is not authenticated");
        if (!caller.Scopes.Contains("workitems.write"))
        {
            AuditStandalone(caller.Actor, "DENIED_SCOPE", new JsonObject { ["draft_id"] = draftId });
            throw new ToolFailure("FORBIDDEN", "caller lacks the workitems.write permission");
        }
        if (idempotencyKey is null || !IdempotencyKey().IsMatch(idempotencyKey)) throw new ToolFailure("INVALID_ARGUMENT", "idempotency_key must match ^[A-Za-z0-9-]{16,64}$");
        if (string.IsNullOrEmpty(draftId) || string.IsNullOrEmpty(approvalId)) throw new ToolFailure("APPROVAL_REQUIRED", "draft_id and a human-issued approval_id are required");

        lock (_gate)
        {
            var now = Now;
            using var tx = _db.BeginTransaction(deferred: false); // BEGIN IMMEDIATE: serialises concurrent duplicates across processes
            try
            {
                var draft = Row("SELECT * FROM drafts WHERE draft_id=$1", tx, draftId) ?? throw new ToolFailure("NOT_FOUND", $"draft {draftId} not found");
                var payload = JsonNode.Parse(draft["payload_json"]!)!.AsObject();
                var sha = Canonical.BindingHash(payload); // recomputed from the stored draft, never taken from the caller

                var op = Row("SELECT * FROM operations WHERE idempotency_key=$1", tx, idempotencyKey);
                if (op is not null)
                {
                    if (op["actor"] == caller.Actor && op["operation"] == Canonical.Operation && op["target"] == Canonical.Target && op["payload_sha256"] == sha)
                    {
                        var original = ReadItem(op["work_item_id"]!, tx)!;
                        Audit(caller.Actor, "IDEMPOTENT_REPLAY", new JsonObject { ["idempotency_key"] = idempotencyKey, ["work_item_id"] = op["work_item_id"] }, now, null, tx);
                        tx.Commit();
                        return new JsonObject { ["work_item"] = original, ["created"] = false, ["audit_id"] = op["audit_id"] };
                    }
                    throw new ToolFailure("IDEMPOTENCY_CONFLICT", "idempotency_key was already used with a different caller or payload");
                }

                var appr = Row("SELECT * FROM approvals WHERE approval_id=$1", tx, approvalId);
                string? problem =
                    appr is null ? "approval not found (approvals are issued only by the human approval CLI)"
                    : appr["draft_id"] != draftId || appr["operation"] != Canonical.Operation || appr["target"] != Canonical.Target ? "approval was issued for a different operation or draft"
                    : appr["payload_sha256"] != sha || draft["payload_sha256"] != sha ? "payload changed after approval"
                    : appr["requester"] != caller.Actor ? "approval was issued for a different requester"
                    : appr["used_at"] is not null ? "approval was already used"
                    : Parse(appr["expires_at"]!) <= now ? "approval expired"
                    : null;
                if (problem is not null) throw new ToolFailure("APPROVAL_INVALID", problem);

                var last = Scalar<long?>("SELECT MAX(CAST(SUBSTR(id,4) AS INTEGER)) FROM work_items", tx) ?? 1000;
                var id = $"WI-{last + 1}";
                var auditId = "AUD-" + Guid.NewGuid().ToString("N")[..12];
                if (Exec("UPDATE approvals SET used_at=$1, used_by_operation=$2 WHERE approval_id=$3 AND used_at IS NULL", tx, Iso(now), idempotencyKey, approvalId) != 1)
                    throw new ToolFailure("APPROVAL_INVALID", "approval was already used");
                Exec("INSERT INTO work_items VALUES ($1,$2,$3,$4,'proposed',$5,$6,$7,'agent-approved')", tx,
                    id, (string)payload["title"]!, (string)payload["service"]!, (string)payload["severity"]!, (string)payload["description"]!, Iso(now), caller.Actor);
                Exec("INSERT INTO operations VALUES ($1,$2,$3,$4,$5,$6,$7,$8)", tx,
                    idempotencyKey, caller.Actor, Canonical.Operation, Canonical.Target, sha, id, auditId, Iso(now));
                Audit(caller.Actor, "CREATED", new JsonObject { ["work_item_id"] = id, ["approval_id"] = approvalId, ["approved_by"] = appr!["approved_by"], ["payload_sha256"] = sha }, now, auditId, tx);
                tx.Commit();
                return new JsonObject { ["work_item"] = ReadItem(id)!, ["created"] = true, ["audit_id"] = auditId };
            }
            catch (ToolFailure e)
            {
                tx.Rollback();
                AuditStandalone(caller.Actor, $"REJECTED_{e.Code}", new JsonObject { ["reason"] = e.Detail });
                throw;
            }
        }
    }

    public List<(string Outcome, string Actor)> AuditLog()
    {
        lock (_gate)
        {
            using var cmd = _db.CreateCommand();
            cmd.CommandText = "SELECT outcome, actor FROM audit ORDER BY at, audit_id";
            using var r = cmd.ExecuteReader();
            var list = new List<(string, string)>();
            while (r.Read()) list.Add((r.GetString(0), r.GetString(1)));
            return list;
        }
    }

    // ---------- helpers ----------
    void Audit(string actor, string outcome, JsonObject detail, DateTimeOffset now, string? auditId, SqliteTransaction? tx) =>
        Exec("INSERT INTO audit VALUES ($1,$2,$3,'create_work_item',$4,$5)", tx,
            auditId ?? "AUD-" + Guid.NewGuid().ToString("N")[..12], Iso(now), actor, outcome, detail.ToJsonString());

    void AuditStandalone(string actor, string outcome, JsonObject detail)
    {
        using var tx = _db.BeginTransaction(deferred: false);
        Audit(actor, outcome, detail, Now, null, tx);
        tx.Commit();
    }

    JsonObject? ReadItem(string id, SqliteTransaction? tx = null)
    {
        using var cmd = Cmd("SELECT * FROM work_items WHERE id=$1", tx, id);
        using var r = cmd.ExecuteReader();
        return r.Read() ? Item(r) : null;
    }

    static JsonObject Item(SqliteDataReader r)
    {
        var o = new JsonObject();
        foreach (var k in new[] { "id", "title", "service", "severity", "state", "created_at", "created_by", "source" })
            o[k] = r.GetString(r.GetOrdinal(k));
        return o;
    }

    Dictionary<string, string?>? Row(string sql, SqliteTransaction? tx, params object?[] args)
    {
        using var cmd = Cmd(sql, tx, args);
        using var r = cmd.ExecuteReader();
        if (!r.Read()) return null;
        var d = new Dictionary<string, string?>();
        for (var i = 0; i < r.FieldCount; i++) d[r.GetName(i)] = r.IsDBNull(i) ? null : r.GetValue(i).ToString();
        return d;
    }

    SqliteCommand Cmd(string sql, SqliteTransaction? tx, params object?[] args)
    {
        var cmd = _db.CreateCommand();
        cmd.CommandText = sql;
        cmd.Transaction = tx;
        for (var i = 0; i < args.Length; i++) cmd.Parameters.AddWithValue($"${i + 1}", args[i] ?? DBNull.Value);
        return cmd;
    }

    int Exec(string sql, SqliteTransaction? tx = null, params object?[] args)
    {
        using var cmd = Cmd(sql, tx, args);
        return cmd.ExecuteNonQuery();
    }

    T? Scalar<T>(string sql, SqliteTransaction? tx = null)
    {
        using var cmd = Cmd(sql, tx);
        var v = cmd.ExecuteScalar();
        if (v is null or DBNull) return default;
        var target = Nullable.GetUnderlyingType(typeof(T)) ?? typeof(T);
        return (T)Convert.ChangeType(v, target);
    }

    internal SqliteConnection Connection => _db; // tests only
}
