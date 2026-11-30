"""DevOps diagnostics MCP server (Episode 3). SYNTHETIC data only (fictional Contoso Orders).

    uv run python -m devops_server.server                    # stdio (Inspector, VS Code, the Python client)
    uv run python -m devops_server.server --http --port 8765 # local Streamable HTTP on 127.0.0.1 only

stdout belongs to the MCP protocol on stdio: all logging goes to stderr (never print()).
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from devops_core import ToolFailure, contracts, diagnostics

log = logging.getLogger("devops_server")
Service = Literal["orders-api", "payments-api", "inventory-api"]
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

mcp = MCPServer(
    name="contoso-devops-diagnostics",
    title="Contoso DevOps diagnostics (synthetic)",
    version="0.3.0",
    instructions="Diagnostics for the FICTIONAL Contoso Orders platform. All data is synthetic.",
)


def _result(tool: str, fn, *args) -> CallToolResult:
    """Run business logic and return the contract shape: structuredContent + the same JSON as one text block."""
    try:
        data = fn(*args)
        contracts.validate_output(tool, data)  # the server checks its own output against the shared contract
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, separators=(",", ":")))],
                              structured_content=data)
    except ToolFailure as e:
        log.info("tool %s rejected: %s", tool, e.code)
        # No structuredContent on errors: strict clients (e.g. MCP Inspector) validate structuredContent against the
        # tool's outputSchema even when isError is true, and an error object does not match a success schema.
        err = e.to_dict()
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(err, separators=(",", ":")))], is_error=True)


@mcp.tool(title="Get application health", annotations=READ_ONLY)
def get_application_health(service: Annotated[Service, Field(description="Fictional service name")]) -> CallToolResult:
    """Current health checks for one fictional Contoso service (synthetic telemetry)."""
    return _result("get_application_health", diagnostics.get_application_health, service)


@mcp.tool(title="Get error summary", annotations=READ_ONLY)
def get_error_summary(
    service: Annotated[Service, Field(description="Fictional service name")],
    window_minutes: Annotated[int, Field(ge=5, le=1440, description="Look-back window in minutes")] = 60,
) -> CallToolResult:
    """Top error codes for a fictional service in the look-back window (synthetic telemetry)."""
    return _result("get_error_summary", diagnostics.get_error_summary, service, window_minutes)


# publish the contract's output schemas on tools/list (the SDK cannot derive them from a CallToolResult return type)
for _name in ("get_application_health", "get_error_summary"):
    mcp._tool_manager.get_tool(_name).fn_metadata.output_schema = contracts.output_schema(_name)


def main(argv=None) -> None:
    from mcp_course_logging import install_logging
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", action="store_true", help="serve Streamable HTTP on 127.0.0.1 instead of stdio")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    install_logging()
    if args.http:
        import uvicorn
        log.info("serving Streamable HTTP on http://127.0.0.1:%d/mcp (local only)", args.port)
        uvicorn.run(mcp.streamable_http_app(host="127.0.0.1"), host="127.0.0.1", port=args.port, log_level="warning")
    else:
        log.info("serving stdio")
        mcp.run("stdio")


if __name__ == "__main__":
    main(sys.argv[1:])
