using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Text.Json;
using System.Text.Json.Nodes;
using Microsoft.Extensions.Logging;
using ModelContextProtocol.Protocol;

namespace DevOpsMcp.Server;

/// <summary>
/// MCP tools. Every result has the contract shape: structuredContent AND one text block with the same compact JSON.
/// Expected failures return isError=true with ONE text block {"error":{"code","message"}} and no structuredContent.
/// </summary>
public sealed class DevOpsTools(Telemetry telemetry, WorkItemStore store, CallerIdentity caller, ILogger<DevOpsTools> log)
{
    [Description("Current health checks for one fictional Contoso service (synthetic telemetry).")]
    public CallToolResult GetApplicationHealth(
        [Description("Fictional service name"), AllowedValues("orders-api", "payments-api", "inventory-api")] string service)
        => Run("get_application_health", () => telemetry.GetApplicationHealth(service));

    [Description("Read one sandbox work item by id (e.g. WI-1001).")]
    public CallToolResult GetWorkItem([Description("Work item id"), RegularExpression("^WI-[0-9]{4,8}$")] string id)
        => Run("get_work_item", () => store.Get(id));

    [Description("List sandbox work items, optionally filtered by state and service.")]
    public CallToolResult ListWorkItems(
        [AllowedValues("proposed", "active", "resolved", "closed", null)] string? state = null,
        [AllowedValues("orders-api", "payments-api", "inventory-api", null)] string? service = null,
        [Range(1, 50)] int limit = 20)
        => Run("list_work_items", () => store.List(state, service, limit));

    [Description("Prepare a PROPOSED work item draft. Creates no work item: a human must approve the draft out-of-band.")]
    public CallToolResult PrepareWorkItem(
        [StringLength(120, MinimumLength = 5)] string title,
        [StringLength(4000)] string description,
        [AllowedValues("orders-api", "payments-api", "inventory-api")] string service,
        [AllowedValues("sev1", "sev2", "sev3", "sev4")] string severity,
        [Description("Evidence lines (max 10, 300 chars each)")] string[]? evidence = null)
        => Run("prepare_work_item", () => store.Prepare(caller.Actor, title, description, service, severity, evidence));

    [Description("WRITE: create the approved draft as a sandbox work item. Needs workitems.write, a human-issued approval_id and an idempotency_key. Retrying with the same key returns the original item.")]
    public CallToolResult CreateWorkItem(
        string draft_id,
        [Description("Approval id issued by the human approval CLI. Never invent one.")] string approval_id,
        [Description("Client-generated retry key, 16-64 chars"), RegularExpression("^[A-Za-z0-9-]{16,64}$")] string idempotency_key)
        => Run("create_work_item", () => store.Create(caller, draft_id, approval_id, idempotency_key));

    CallToolResult Run(string tool, Func<JsonObject> body)
    {
        try
        {
            return Ok(body());
        }
        catch (ToolFailure e)
        {
            log.LogInformation("tool {Tool} rejected: {Code}", tool, e.Code);
            return Error(e.Code, e.Detail);
        }
    }

    internal static CallToolResult Ok(JsonObject data) => new()
    {
        StructuredContent = JsonSerializer.SerializeToElement(data),
        Content = [new TextContentBlock { Text = data.ToJsonString() }],
    };

    internal static CallToolResult Error(string code, string message)
    {
        var err = new JsonObject { ["error"] = new JsonObject { ["code"] = code, ["message"] = message } };
        // No StructuredContent on errors: strict clients (e.g. MCP Inspector) validate structuredContent against the
        // tool's outputSchema even when isError is true, and an error object does not match a success schema.
        return new CallToolResult { IsError = true, Content = [new TextContentBlock { Text = err.ToJsonString() }] };
    }
}
