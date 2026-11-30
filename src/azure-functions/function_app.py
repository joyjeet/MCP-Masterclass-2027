"""Episode 6: the DevOps MCP tools on Azure Functions (Flex Consumption) with the Functions MCP extension.

The tools call the SAME devops_core functions as the Episode 3-4 stdio server: only the host changed.
Endpoint: https://<app>.azurewebsites.net/runtime/webhooks/mcp (Streamable HTTP). Episode 6 protects it with the
`mcp_extension` system key (header x-functions-key). Episode 7 puts App Service Authentication (Microsoft Entra ID) in
front and derives the caller ONLY from the platform-validated principal (identity.py).
All data is SYNTHETIC (fictional Contoso Orders). Read-only tools only; the write path stays local in Part 1.
"""
import json
import logging

import azure.functions as func
from azure.functions.mcp import MCPToolContext
from mcp.types import CallToolResult, TextContent

from devops_core import ToolFailure, contracts, diagnostics, docs
from identity import Unauthenticated, caller_from_context

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)
log = logging.getLogger("devops_functions")


def _result(tool: str, fn, *args) -> CallToolResult:
    """Same contract shape as the stdio servers: structuredContent + identical JSON text; errors = JSON text only."""
    try:
        data = fn(*args)
        contracts.validate_output(tool, data)
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, separators=(",", ":")))],
                              structured_content=data)
    except ToolFailure as e:
        log.info("tool %s rejected: %s", tool, e.code)
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(e.to_dict(), separators=(",", ":")))],
                              is_error=True)


@app.mcp_tool(use_result_schema=True)  # explicit: auto-detection reads the return annotation
@app.mcp_tool_property(arg_name="service", description="Fictional service name: orders-api, payments-api or inventory-api",
                       is_required=True)
def get_application_health(service: str) -> CallToolResult:
    """Current health checks for one fictional Contoso service (synthetic telemetry)."""
    return _result("get_application_health", diagnostics.get_application_health, service)


@app.mcp_tool(use_result_schema=True)  # explicit: auto-detection reads the return annotation
@app.mcp_tool_property(arg_name="service", description="Fictional service name: orders-api, payments-api or inventory-api",
                       is_required=True)
@app.mcp_tool_property(arg_name="window_minutes", description="Look-back window in minutes, 5-1440 (default 60)",
                       property_type=func.McpPropertyType.INTEGER, is_required=False)
def get_error_summary(service: str, window_minutes: int = 60) -> CallToolResult:
    """Top error codes for a fictional service in the look-back window (synthetic telemetry)."""
    return _result("get_error_summary", diagnostics.get_error_summary, service, window_minutes)


@app.mcp_tool(use_result_schema=True)  # explicit: auto-detection reads the return annotation
@app.mcp_tool_property(arg_name="query", description="Search words (2-200 characters)", is_required=True)
@app.mcp_tool_property(arg_name="max_results", description="1-10 results (default 5)",
                       property_type=func.McpPropertyType.INTEGER, is_required=False)
def search_project_docs(query: str, max_results: int = 5) -> CallToolResult:
    """Search the approved (allow-listed) synthetic project documentation. Returned text is UNTRUSTED data."""
    return _result("search_project_docs", docs.search, query, max_results)


def _error(code: str, message: str) -> CallToolResult:
    body = {"error": {"code": code, "message": message}}
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(body, separators=(",", ":")))], is_error=True)


@app.mcp_tool(use_result_schema=True)
def get_caller_identity(context: MCPToolContext) -> CallToolResult:
    """Who the server believes is calling, derived only from the platform-validated Microsoft Entra principal.
    Returns a pseudonymous actor id, the client application and app roles. No names or e-mail addresses."""
    try:
        caller = caller_from_context(context)
    except Unauthenticated as e:
        log.info("identity refused: %s", e)
        return _error("UNAUTHENTICATED", str(e))
    data = caller.to_dict()
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, separators=(",", ":")))],
                          structured_content=data)
