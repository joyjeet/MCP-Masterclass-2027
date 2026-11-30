"""Solution 05: contract tests for the C# server, written in Python."""
import asyncio
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from devops_core import contracts
from devops_core.canonical import binding_hash

REPO = Path(__file__).resolve().parents[2]
DLL = REPO / "src/dotnet-server/DevOpsMcp.Server/bin/Debug/net10.0/DevOpsMcp.Server.dll"
pytestmark = pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET SDK")


def params(db, scopes="diagnostics.read workitems.read"):
    return StdioServerParameters(command="dotnet", args=[str(DLL)], env={
        **os.environ, "DEVOPS_REPO_ROOT": str(REPO), "DEVOPS_DB": str(db), "DEVOPS_MCP_ACTOR": "user:alice",
        "DEVOPS_MCP_SCOPES": scopes})


def test_exercise(tmp_path):
    subprocess.run(["dotnet", "build", "-v", "q", "--nologo", str(REPO / "src/dotnet-server/DevOpsMcp.Server")], check=True,
                   capture_output=True)
    payload = {"title": "Exercise five proposal", "description": "synthetic", "service": "payments-api",
               "severity": "sev3", "evidence": ["SLOW_QUERY x18"]}

    async def run():
        async with Client(params(tmp_path / "x.sqlite")) as c:
            resolved = contracts.parse_tool_result("list_work_items", await c.call_tool("list_work_items", {"state": "resolved"}))
            lower = await c.call_tool("get_work_item", {"id": "wi-1001"})
            prep = contracts.parse_tool_result("prepare_work_item", await c.call_tool("prepare_work_item", payload))
            create = contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", {
                "draft_id": prep["data"]["draft_id"], "approval_id": "x", "idempotency_key": "exercise-five-key-01"}))
            return resolved, lower, prep, create

    resolved, lower, prep, create = asyncio.run(run())
    assert [i["id"] for i in resolved["data"]["items"]] == ["WI-1003"]
    # Observed 2026-11-30: the C# SDK 2.4.0 PUBLISHES the pattern but does not enforce it, so the server's own check
    # answers with the contract error (the Python SDK rejects the same input during schema validation instead).
    low = contracts.parse_tool_result("get_work_item", lower)
    assert low["ok"] is False and low["data"]["error"]["code"] == "INVALID_ARGUMENT"
    assert prep["data"]["payload_sha256"] == binding_hash(payload)
    assert create["ok"] is False and create["data"]["error"]["code"] == "FORBIDDEN"
