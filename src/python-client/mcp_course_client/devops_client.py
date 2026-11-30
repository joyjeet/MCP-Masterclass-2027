"""Minimal MCP client for the DevOps servers (Episode 4; reused against the C# server in Episode 5).

    uv run python -m mcp_course_client.devops_client python          # Python server over stdio
    uv run python -m mcp_course_client.devops_client dotnet          # C# server over stdio (builds first)
    uv run python -m mcp_course_client.devops_client url http://127.0.0.1:8765/mcp

It discovers what the server supports, then only uses what is advertised: not every server or host implements every
capability (the C# server has no resources or prompts; some hosts ignore prompts entirely). Every tool result goes through
the shared strict parser (devops_core.contracts.parse_tool_result), so prose or malformed results are rejected.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from devops_core.contracts import ContractViolation, parse_tool_result
from mcp import Client, StdioServerParameters

from .redact import install as install_logging, redact

REPO = Path(__file__).resolve().parents[3]


def target(kind: str, url: str | None = None):
    if kind == "url":
        return url
    if kind == "python":
        srv = REPO / "src" / "python-server"
        return StdioServerParameters(command=str(srv / ".venv" / "bin" / "python"), args=["-m", "devops_server.server"],
                                     cwd=str(srv), env={**os.environ, "PYTHONPATH": str(srv)})
    if kind == "dotnet":
        dll = REPO / "src/dotnet-server/DevOpsMcp.Server/bin/Debug/net10.0/DevOpsMcp.Server.dll"
        return StdioServerParameters(command="dotnet", args=[str(dll)],
                                     env={**os.environ, "DEVOPS_REPO_ROOT": str(REPO)})
    raise ValueError(kind)


async def discover(c: Client) -> dict:
    caps = c.server_capabilities
    out = {"protocol_version": c.protocol_version,
           "capabilities": {k: getattr(caps, k) is not None for k in ("tools", "resources", "prompts")} if caps else {}}
    out["tools"] = [t.name for t in (await c.list_tools()).tools]
    if out["capabilities"].get("resources"):
        out["resources"] = [str(r.uri) for r in (await c.list_resources()).resources]
        out["resource_templates"] = [t.uri_template for t in (await c.list_resource_templates()).resource_templates]
    if out["capabilities"].get("prompts"):
        out["prompts"] = [p.name for p in (await c.list_prompts()).prompts]
    return out


async def call(c: Client, name: str, args: dict) -> dict:
    r = await c.call_tool(name, args)
    try:
        return parse_tool_result(name, r)
    except ContractViolation as e:
        return {"ok": False, "contract_violation": str(e), "raw_is_error": r.is_error}


async def investigate(c: Client, service: str = "orders-api") -> dict:
    info = await discover(c)
    report = {"discovery": info, "steps": []}
    tools = set(info["tools"])
    for name, args in (("get_application_health", {"service": service}),
                       ("get_error_summary", {"service": service, "window_minutes": 60}),
                       ("search_project_docs", {"query": "db pool timeout payments", "max_results": 3}),
                       ("list_work_items", {"service": service})):
        if name in tools:  # only call what the server advertises
            report["steps"].append({"tool": name, "args": args, "result": await call(c, name, args)})
    if "docs://project/{doc_id}" in info.get("resource_templates", []):
        doc = await c.read_resource("docs://project/orders-api-runbook")
        report["steps"].append({"resource": "docs://project/orders-api-runbook", "chars": len(doc.contents[0].text),
                                "first_line": doc.contents[0].text.splitlines()[0]})
    if "investigate_incident" in info.get("prompts", []):
        p = await c.get_prompt("investigate_incident", {"service": service})
        report["steps"].append({"prompt": "investigate_incident", "messages": len(p.messages),
                                "first_line": p.messages[0].content.text.splitlines()[0]})
    return report


async def amain(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["python", "dotnet", "url"])
    ap.add_argument("url", nargs="?")
    ap.add_argument("--service", default="orders-api")
    ap.add_argument("--mode", default="auto")
    a = ap.parse_args(argv)
    install_logging()
    async with Client(target(a.kind, a.url), mode=a.mode) as c:
        report = await investigate(c, a.service)
    print(redact(json.dumps(report, indent=2)))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(amain()))
