"""Episode 3 integration: the real server process over stdio (and local Streamable HTTP) through the official SDK client."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time

import pytest
from mcp import Client

from conftest import SERVER_DIR, stdio_params
from devops_core import contracts

pytestmark = pytest.mark.anyio


async def test_episode3_tools_are_listed_with_contract_schemas():
    async with Client(stdio_params("devops_server.server"), mode="auto") as c:
        assert c.protocol_version == "2026-07-28"
        tools = {t.name: t for t in (await c.list_tools()).tools}
        assert {"get_application_health", "get_error_summary"} <= set(tools)
        hs = tools["get_application_health"].input_schema
        assert hs["required"] == ["service"]
        assert set(hs["properties"]["service"]["enum"]) == {"orders-api", "payments-api", "inventory-api"}
        assert tools["get_error_summary"].output_schema["required"] == contracts.tool_spec("get_error_summary")["output_schema"]["required"]


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.parametrize("mode", ["legacy", "2026-07-28"])
async def test_other_connect_modes(mode):
    async with Client(stdio_params("devops_server.server"), mode=mode) as c:
        r = await c.call_tool("get_application_health", {"service": "orders-api"})
        assert contracts.parse_tool_result("get_application_health", r)["data"]["status"] == "unhealthy"
        assert c.protocol_version == ("2026-07-28" if mode == "2026-07-28" else "2025-11-25")


async def test_tool_calls_match_contract():
    async with Client(stdio_params("devops_server.server")) as c:
        h = contracts.parse_tool_result("get_application_health", await c.call_tool("get_application_health", {"service": "orders-api"}))
        e = contracts.parse_tool_result("get_error_summary", await c.call_tool("get_error_summary", {"service": "orders-api", "window_minutes": 60}))
        assert h["ok"] and h["wire"] == "structured"
        assert e["data"]["top_errors"][0]["code"] == "DB_POOL_TIMEOUT"


async def test_invalid_arguments_are_rejected_before_business_logic():
    async with Client(stdio_params("devops_server.server")) as c:
        r = await c.call_tool("get_application_health", {"service": "prod-database"})
        assert r.is_error  # schema validation by the SDK: prose error, NOT a contract result
        with pytest.raises(contracts.ContractViolation):
            contracts.parse_tool_result("get_application_health", r)
        r2 = await c.call_tool("get_error_summary", {"service": "orders-api", "window_minutes": 99999})
        assert r2.is_error


async def test_weather_warmup_server_offline():
    async with Client(stdio_params("weather_server.server")) as c:
        assert {t.name for t in (await c.list_tools()).tools} == {"get_alerts", "get_forecast"}
        r = await c.call_tool("get_alerts", {"state": "WA"})
        assert "Wind Advisory" in r.content[0].text
        r = await c.call_tool("get_forecast", {"latitude": 47.61, "longitude": -122.33})
        assert "Rain likely" in r.content[0].text
        assert (await c.call_tool("get_alerts", {"state": "washington"})).is_error


def test_stdio_stdout_contains_only_protocol_messages():
    """Raw JSON-RPC over stdio: every stdout line must be a JSON-RPC 2.0 message; logs must go to stderr."""
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                                                         "clientInfo": {"name": "raw-test", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_error_summary", "arguments": {"service": "orders-api", "window_minutes": 60}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_application_health", "arguments": {"service": "orders-api"}}},
    ]
    p = subprocess.Popen([sys.executable, "-m", "devops_server.server"], cwd=SERVER_DIR, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})
    out_lines = []
    for m in msgs:
        p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        if "id" in m:
            out_lines.append(p.stdout.readline())
    p.stdin.close()
    rest, err = p.communicate(timeout=20)
    out_lines += [line for line in rest.splitlines() if line.strip()]
    assert len(out_lines) == 4
    for line in out_lines:
        obj = json.loads(line)
        assert obj["jsonrpc"] == "2.0" and ("result" in obj or "error" in obj)
    assert "serving stdio" in err  # logging really went to stderr


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def test_local_streamable_http():
    port = _free_port()
    p = subprocess.Popen([sys.executable, "-m", "devops_server.server", "--http", "--port", str(port)], cwd=SERVER_DIR,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        async with Client(f"http://127.0.0.1:{port}/mcp") as c:
            assert c.protocol_version == "2026-07-28"
            r = await c.call_tool("get_application_health", {"service": "payments-api"})
            assert contracts.parse_tool_result("get_application_health", r)["data"]["status"] == "degraded"
    finally:
        p.terminate()
        p.wait(timeout=10)
