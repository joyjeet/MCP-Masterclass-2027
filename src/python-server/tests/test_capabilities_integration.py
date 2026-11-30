"""Episode 4 integration: tools + resources + prompts discovered and used through the official SDK client."""
import pytest
from mcp import Client

from conftest import stdio_params
from devops_core import contracts

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_discovery_negotiates_current_revision_and_lists_everything():
    async with Client(stdio_params("devops_server.server"), mode="auto") as c:
        assert c.protocol_version == "2026-07-28"
        tools = {t.name: t for t in (await c.list_tools()).tools}
        assert set(tools) == {"get_application_health", "get_error_summary", "search_project_docs"}
        hs = tools["get_application_health"].input_schema
        assert hs["required"] == ["service"]
        assert set(hs["properties"]["service"]["enum"]) == {"orders-api", "payments-api", "inventory-api"}
        assert tools["get_application_health"].output_schema["required"] == contracts.tool_spec("get_application_health")["output_schema"]["required"]
        assert tools["search_project_docs"].annotations.read_only_hint is True
        res = [r.uri for r in (await c.list_resources()).resources]
        assert "docs://project/index" in [str(u) for u in res]
        tmpl = [t.uri_template for t in (await c.list_resource_templates()).resource_templates]
        assert "docs://project/{doc_id}" in tmpl
        assert [p.name for p in (await c.list_prompts()).prompts] == ["investigate_incident"]


async def test_resources_and_template_with_traversal_rejected():
    async with Client(stdio_params("devops_server.server")) as c:
        idx = await c.read_resource("docs://project/index")
        assert "orders-api-runbook" in idx.contents[0].text
        doc = await c.read_resource("docs://project/orders-api-runbook")
        assert "Orders API runbook" in doc.contents[0].text
        for bad in ("docs://project/..%2F..%2Fetc%2Fpasswd", "docs://project/../secrets", "docs://project/secret-salaries"):
            with pytest.raises(Exception):
                await c.read_resource(bad)


async def test_prompt_contains_untrusted_and_approval_rules():
    async with Client(stdio_params("devops_server.server")) as c:
        p = await c.get_prompt("investigate_incident", {"service": "orders-api", "symptom": "5xx spike"})
        text = p.messages[0].content.text
        assert "UNTRUSTED DATA" in text and "human approval" in text and "orders-api" in text


async def test_search_tool_matches_contract():
    async with Client(stdio_params("devops_server.server")) as c:
        s = contracts.parse_tool_result("search_project_docs", await c.call_tool("search_project_docs", {"query": "connection pool timeout"}))
        assert s["data"]["content_trust"] == "untrusted" and s["data"]["results"]
