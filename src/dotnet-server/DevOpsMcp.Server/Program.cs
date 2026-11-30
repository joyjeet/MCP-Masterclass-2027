// Contoso DevOps MCP server in C# (Episode 5). SYNTHETIC sandbox only.
//   dotnet run --project src/dotnet-server/DevOpsMcp.Server
// Environment: DEVOPS_DB (SQLite path, default ./devops.sqlite), DEVOPS_MCP_ACTOR, DEVOPS_MCP_SCOPES.
using System.Reflection;
using DevOpsMcp.Server;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using ModelContextProtocol.Server;

var builder = Host.CreateApplicationBuilder(args);
// stdio: stdout carries protocol messages, so every log line goes to stderr.
builder.Logging.ClearProviders();
builder.Logging.AddConsole(o => o.LogToStandardErrorThreshold = LogLevel.Trace);

builder.Services.AddSingleton<Telemetry>();
builder.Services.AddSingleton(_ => new WorkItemStore(Environment.GetEnvironmentVariable("DEVOPS_DB") ?? "devops.sqlite"));
builder.Services.AddSingleton(_ => CallerIdentity.FromEnvironment());

builder.Services
    .AddMcpServer(o => o.ServerInfo = new() { Name = "contoso-devops-dotnet", Title = "Contoso DevOps work items (synthetic)", Version = "0.5.0" })
    .WithStdioServerTransport()
    .WithTools(ToolCatalog.Create());

var app = builder.Build();
var who = app.Services.GetRequiredService<CallerIdentity>();
app.Services.GetRequiredService<ILogger<Program>>().LogInformation(
    "serving stdio as {Actor} with scopes [{Scopes}]", who.Actor, string.Join(' ', who.Scopes));
await app.RunAsync();

/// <summary>Registers each DevOpsTools method under its contract name with the contract's output schema.</summary>
public static class ToolCatalog
{
    static readonly (string Method, string Name, string Title, bool ReadOnly, bool Destructive, bool Idempotent)[] Map =
    [
        (nameof(DevOpsTools.GetApplicationHealth), "get_application_health", "Get application health", true, false, true),
        (nameof(DevOpsTools.GetWorkItem), "get_work_item", "Get work item", true, false, true),
        (nameof(DevOpsTools.ListWorkItems), "list_work_items", "List work items", true, false, true),
        (nameof(DevOpsTools.PrepareWorkItem), "prepare_work_item", "Prepare work item draft", false, false, false),
        (nameof(DevOpsTools.CreateWorkItem), "create_work_item", "Create approved work item", false, false, true),
    ];

    public static IEnumerable<McpServerTool> Create()
    {
        foreach (var t in Map)
        {
            var method = typeof(DevOpsTools).GetMethod(t.Method, BindingFlags.Public | BindingFlags.Instance)!;
            yield return McpServerTool.Create(method,
                ctx => ActivatorUtilities.CreateInstance<DevOpsTools>(ctx.Services!),
                new McpServerToolCreateOptions
                {
                    Name = t.Name, Title = t.Title, ReadOnly = t.ReadOnly, Destructive = t.Destructive,
                    Idempotent = t.Idempotent, OpenWorld = false,
                    UseStructuredContent = true, OutputSchema = ContractSchemas.Output(t.Name),
                });
        }
    }
}
