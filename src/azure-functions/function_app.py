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
import capstone
from identity import BackendBypass, Unauthenticated, caller_from_context, caller_from_headers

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


# ---------------- Episode 10 capstone: sandbox work items behind an independent human approval ----------------
def _ok(data: dict) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, separators=(",", ":")))], structured_content=data)


def _capstone_tool(name: str, context, fn, *args) -> CallToolResult:
    try:
        caller = caller_from_context(context)
    except Unauthenticated as e:
        code = "BACKEND_BYPASS" if isinstance(e, BackendBypass) else "UNAUTHENTICATED"
        capstone.audit(name, None, code)
        return _error(code, str(e))
    try:
        data = fn(caller, *args)
    except capstone.CapstoneError as e:
        capstone.audit(name, caller, e.code)
        return _error(e.code, e.message)
    capstone.audit(name, caller, "OK", **{k: data[k] for k in ("request_id", "work_item_id", "created") if k in data})
    return _ok(data)


@app.mcp_tool(use_result_schema=True)
@app.mcp_tool_property(arg_name="title", description="Short work item title (5-120 characters)", is_required=True)
@app.mcp_tool_property(arg_name="service", description="Fictional service: orders-api, payments-api or inventory-api", is_required=True)
@app.mcp_tool_property(arg_name="severity", description="sev1, sev2, sev3 or sev4", is_required=True)
def propose_work_item(context: MCPToolContext, title: str, service: str, severity: str) -> CallToolResult:
    """Propose a sandbox work item. Writes NOTHING except a pending request: a human approver must approve it outside MCP.
    Requires the DevOps.Requester role."""
    return _capstone_tool("propose_work_item", context, capstone.propose_work_item, title, service, severity)


@app.mcp_tool(use_result_schema=True)
@app.mcp_tool_property(arg_name="request_id", description="The request id returned by propose_work_item", is_required=True)
@app.mcp_tool_property(arg_name="idempotency_key", description="16-64 letters, digits or hyphens; reuse it ONLY to retry the same call",
                       is_required=True)
def create_work_item(context: MCPToolContext, request_id: str, idempotency_key: str) -> CallToolResult:
    """Create the approved sandbox work item (Azure Table Storage). Fails without a human approval for exactly this payload.
    A retry with the same idempotency_key returns the original item (created: false)."""
    return _capstone_tool("create_work_item", context, capstone.create_work_item, request_id, idempotency_key)


@app.mcp_tool(use_result_schema=True)
@app.mcp_tool_property(arg_name="work_item_id", description="For example WI-2001", is_required=True)
def get_work_item(context: MCPToolContext, work_item_id: str) -> CallToolResult:
    """Read one sandbox work item back from storage."""
    return _capstone_tool("get_work_item", context, capstone.get_work_item, work_item_id)


def _http(name: str, req: func.HttpRequest, fn, *args) -> func.HttpResponse:
    """HTTP routes have no function key (Easy Auth is the gate) and FAIL CLOSED when Easy Auth is not enabled."""
    def resp(status: int, body: dict) -> func.HttpResponse:
        return func.HttpResponse(json.dumps(body, separators=(",", ":")), status_code=status, mimetype="application/json")
    try:
        caller = caller_from_headers(dict(req.headers))
    except Unauthenticated as e:
        code = "BACKEND_BYPASS" if isinstance(e, BackendBypass) else "UNAUTHENTICATED"
        capstone.audit(name, None, code)
        return resp(403 if code == "BACKEND_BYPASS" else 401, {"error": {"code": code, "message": str(e)}})
    try:
        data = fn(caller, *args)
    except (capstone.CapstoneError, ToolFailure) as e:
        capstone.audit(name, caller, e.code)
        status = {"FORBIDDEN": 403, "SELF_APPROVAL": 403, "NOT_FOUND": 404, "ALREADY_APPROVED": 409}.get(e.code, 400)
        return resp(status, {"error": {"code": e.code, "message": e.message}})
    capstone.audit(name, caller, "OK", **{k: data[k] for k in ("request_id",) if k in data})
    return resp(200, data)


@app.route(route="approvals/{request_id}", methods=["POST"], auth_level=func.AuthLevel.ANONYMOUS)
def approve_request(req: func.HttpRequest) -> func.HttpResponse:
    """HUMAN approval endpoint (not an MCP tool): requires DevOps.Approver; the approver must not be the requester."""
    return _http("approve", req, capstone.approve, req.route_params.get("request_id", ""))


def _diag(caller, fn, *args):
    return fn(*args)


@app.route(route="diag/health/{service}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def rest_health(req: func.HttpRequest) -> func.HttpResponse:
    """Episode 9 REST diagnostics API (imported into API Management and exposed as MCP tools there)."""
    return _http("rest_health", req, _diag, diagnostics.get_application_health, req.route_params.get("service", ""))


@app.route(route="diag/errors/{service}", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def rest_errors(req: func.HttpRequest) -> func.HttpResponse:
    try:
        window = int(req.params.get("window_minutes", "60"))
    except ValueError:
        window = -1
    return _http("rest_errors", req, _diag, diagnostics.get_error_summary, req.route_params.get("service", ""), window)
