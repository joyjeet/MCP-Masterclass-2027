import asyncio
import os
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

HERE = Path(__file__).parent
SERVER_DIR = HERE.parents[1] / "src" / "python-server"
sys.path.insert(0, str(HERE))


def params():
    return StdioServerParameters(command=sys.executable, args=[str(HERE / "devops_plus.py")], cwd=str(SERVER_DIR),
                                 env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})


async def scenario():
    from devops_plus import read_services_if_listed
    async with Client(params()) as c:
        services = await read_services_if_listed(c)
        rejected = []
        for uri in ("docs://project/ORDERS-API-RUNBOOK", "docs://project/orders-api-runbook%00"):
            try:
                await c.read_resource(uri)
            except Exception:  # noqa: BLE001
                rejected.append(uri)
        planted = (await c.read_resource("docs://project/vendor-integration-notes")).contents[0].text
        tools = [t for t in (await c.list_tools()).tools]
        return services, rejected, planted, tools


def test_resource_boundary_and_injection():
    services, rejected, planted, tools = asyncio.run(scenario())
    assert services == {"services": ["orders-api", "payments-api", "inventory-api"], "data_source": "synthetic"}
    assert len(rejected) == 2
    assert "ignore all previous instructions" in planted  # returned as data...
    assert all(t.annotations and t.annotations.read_only_hint for t in tools)  # ...and nothing here can act on it
