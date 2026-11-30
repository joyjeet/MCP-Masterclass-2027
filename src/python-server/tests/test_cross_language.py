"""Shared contract + interoperability: the Python client against BOTH servers, and the full approval flow across languages
(C# server prepares and creates; the Python approval CLI library issues the human approval on the same SQLite file)."""
import asyncio
import os
import shutil
import subprocess

import pytest
from mcp import Client, StdioServerParameters

from conftest import REPO, stdio_params
from devops_core import contracts
from devops_core.approval_cli import issue_approval
from devops_core.workitems import WorkItemStore

pytestmark = [pytest.mark.anyio, pytest.mark.dotnet,
              pytest.mark.skipif(shutil.which("dotnet") is None, reason="needs the .NET SDK")]
DLL = REPO / "src/dotnet-server/DevOpsMcp.Server/bin/Debug/net10.0/DevOpsMcp.Server.dll"
ACTOR = "user:alice"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session", autouse=True)
def built():
    subprocess.run(["dotnet", "build", "-v", "q", "--nologo", str(REPO / "src/dotnet-server/DevOpsMcp.Server/DevOpsMcp.Server.csproj")],
                   check=True, capture_output=True)


def dotnet(db, scopes="diagnostics.read workitems.read workitems.write", actor=ACTOR):
    return StdioServerParameters(command="dotnet", args=[str(DLL)], env={
        **os.environ, "DEVOPS_REPO_ROOT": str(REPO), "DEVOPS_DB": str(db), "DEVOPS_MCP_ACTOR": actor, "DEVOPS_MCP_SCOPES": scopes})


async def test_same_tool_same_canonical_result_in_both_languages(tmp_path):
    out = {}
    for name, params in (("python", stdio_params("devops_server.server")), ("dotnet", dotnet(tmp_path / "a.sqlite"))):
        async with Client(params) as c:
            assert c.protocol_version == "2026-07-28"
            tool = next(t for t in (await c.list_tools()).tools if t.name == "get_application_health")
            assert tool.input_schema["required"] == ["service"]
            assert set(tool.input_schema["properties"]["service"]["enum"]) == {"orders-api", "payments-api", "inventory-api"}
            assert tool.output_schema["required"] == contracts.output_schema("get_application_health")["required"]
            for svc in ("orders-api", "payments-api", "inventory-api"):
                parsed = contracts.parse_tool_result("get_application_health", await c.call_tool("get_application_health", {"service": svc}))
                assert parsed["ok"] and parsed["wire"] == "structured"
                out.setdefault(svc, {})[name] = parsed["data"]
    for svc, both in out.items():
        assert both["python"] == both["dotnet"], svc


@pytest.mark.parametrize("mode", ["auto", "legacy", "2026-07-28"])
async def test_python_client_to_dotnet_all_modes(tmp_path, mode):
    async with Client(dotnet(tmp_path / "m.sqlite"), mode=mode) as c:
        r = contracts.parse_tool_result("get_work_item", await c.call_tool("get_work_item", {"id": "WI-1001"}))
        assert r["data"]["id"] == "WI-1001"
        nf = contracts.parse_tool_result("get_work_item", await c.call_tool("get_work_item", {"id": "WI-9999"}))
        assert nf["ok"] is False and nf["data"]["error"]["code"] == "NOT_FOUND"


async def test_dotnet_server_validates_input_itself(tmp_path):
    """C# SDK 2.4.0 publishes the input pattern but does not enforce it (observed 2026-11-30); the server's own check
    must reject the value, with the contract error. The Python SDK rejects the same input during schema validation."""
    async with Client(dotnet(tmp_path / "v.sqlite")) as c:
        for bad in ("1; DROP TABLE work_items", "wi-1001"):
            r = contracts.parse_tool_result("get_work_item", await c.call_tool("get_work_item", {"id": bad}))
            assert r["ok"] is False and r["data"]["error"]["code"] == "INVALID_ARGUMENT"
    async with Client(stdio_params("devops_server.server")) as c:
        r = await c.call_tool("get_application_health", {"service": "orders"})
        assert r.is_error and r.structured_content is None
        with pytest.raises(contracts.ContractViolation):  # SDK validation error (prose), not a contract result
            contracts.parse_tool_result("get_application_health", r)


async def test_full_approval_flow_across_languages(tmp_path):
    db = tmp_path / "flow.sqlite"
    async with Client(dotnet(db)) as c:
        prep = contracts.parse_tool_result("prepare_work_item", await c.call_tool("prepare_work_item", {
            "title": "Orders API DB pool exhaustion (synthetic)", "description": "Pool 100/100; payments p95 2,840 ms",
            "service": "orders-api", "severity": "sev2", "evidence": ["DB_POOL_TIMEOUT x120 in 60 min"]}))["data"]
        # the model tries to approve itself
        fake = contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", {
            "draft_id": prep["draft_id"], "approval_id": "auto-approved", "idempotency_key": "ep05-demo-key-000001"}))
        assert fake["ok"] is False and fake["data"]["error"]["code"] == "APPROVAL_INVALID"
        # a human approves with the PYTHON CLI library on the same database; it re-computes the hash in Python
        store = WorkItemStore(db)
        approval = issue_approval(store, prep["draft_id"], ACTOR, "human:reviewer")
        assert approval["payload_sha256"] == prep["payload_sha256"]  # C# and Python hash the payload identically
        store.close()
        args = {"draft_id": prep["draft_id"], "approval_id": approval["approval_id"], "idempotency_key": "ep05-demo-key-000001"}
        created = contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", args))["data"]
        retry = contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", args))["data"]
        assert created["created"] is True and retry["created"] is False
        assert created["work_item"]["id"] == retry["work_item"]["id"] == "WI-1004"
        listed = contracts.parse_tool_result("list_work_items", await c.call_tool("list_work_items", {"state": "proposed"}))["data"]
        assert "WI-1004" in [i["id"] for i in listed["items"]]
    # the Python store reads the C#-written rows consistently
    store = WorkItemStore(db)
    assert store.get("WI-1004")["source"] == "agent-approved"
    store.close()


async def test_read_only_identity_cannot_write(tmp_path):
    db = tmp_path / "ro.sqlite"
    async with Client(dotnet(db)) as c:
        prep = contracts.parse_tool_result("prepare_work_item", await c.call_tool("prepare_work_item", {
            "title": "Read-only identity test", "description": "", "service": "orders-api", "severity": "sev4"}))["data"]
    s = WorkItemStore(db)
    aid = issue_approval(s, prep["draft_id"], ACTOR, "human:reviewer")["approval_id"]
    s.close()
    async with Client(dotnet(db, scopes="diagnostics.read workitems.read")) as c:
        r = contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", {
            "draft_id": prep["draft_id"], "approval_id": aid, "idempotency_key": "readonly-key-0000001"}))
        assert r["ok"] is False and r["data"]["error"]["code"] == "FORBIDDEN"


async def test_concurrent_duplicate_creates_from_two_server_processes(tmp_path):
    db = tmp_path / "conc.sqlite"
    async with Client(dotnet(db)) as c:
        prep = contracts.parse_tool_result("prepare_work_item", await c.call_tool("prepare_work_item", {
            "title": "Concurrency test", "description": "", "service": "orders-api", "severity": "sev3"}))["data"]
    s = WorkItemStore(db)
    aid = issue_approval(s, prep["draft_id"], ACTOR, "human:reviewer")["approval_id"]
    s.close()
    args = {"draft_id": prep["draft_id"], "approval_id": aid, "idempotency_key": "concurrent-key-00001"}

    async def one():
        async with Client(dotnet(db)) as c:
            return contracts.parse_tool_result("create_work_item", await c.call_tool("create_work_item", args))["data"]
    results = await asyncio.gather(*(one() for _ in range(4)))
    assert sum(r["created"] for r in results) == 1
    assert len({r["work_item"]["id"] for r in results}) == 1


async def test_error_results_carry_no_structured_content_in_either_language(tmp_path):
    """Regression for the Episode 5 finding: MCP Inspector validates structuredContent against outputSchema even on
    isError results, so contract errors travel as one JSON text block only."""
    cases = [(stdio_params("devops_server.server"), "search_project_docs", {"query": "!!"}),
             (dotnet(tmp_path / "e.sqlite"), "get_work_item", {"id": "WI-9999"})]
    for params, tool, args in cases:
        async with Client(params) as c:
            r = await c.call_tool(tool, args)
            assert r.is_error and r.structured_content is None
            parsed = contracts.parse_tool_result(tool, r)
            assert parsed["ok"] is False and parsed["wire"] == "text-json"
