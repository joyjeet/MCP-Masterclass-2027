"""Episode 1 tests. Unit tests run offline; the `live` test calls the public Microsoft Learn MCP server."""
import json
import os
import pathlib
from types import SimpleNamespace as NS

import pytest

from mcp_course_client.learn_probe import LEARN_MCP_URL, SEARCH_TOOL, main, summarize_result, summarize_tools

ROOT = pathlib.Path(__file__).resolve().parents[3]


def test_summarize_tools_extracts_inputs_and_required():
    tools = [NS(name="b_tool", description="Second.\nmore", input_schema={"properties": {"q": {"type": "string"}}, "required": ["q"]}),
             NS(name="a_tool", description=None, input_schema={})]
    s = summarize_tools(tools)
    assert [t["name"] for t in s] == ["a_tool", "b_tool"]
    assert s[1] == {"name": "b_tool", "description": "Second.", "inputs": {"q": "string"}, "required": ["q"]}


def test_summarize_result_bounds_excerpt_and_flags_errors():
    r = NS(content=[NS(type="text", text="x" * 1000)], is_error=True, structured_content=None)
    s = summarize_result(r, max_chars=50)
    assert s["is_error"] is True and s["text_chars"] == 1000 and len(s["excerpt"]) == 50
    assert s["content_types"] == ["text"] and s["has_structured_content"] is False


def test_workspace_mcp_json_points_at_learn_server():
    cfg = json.loads((ROOT / ".vscode" / "mcp.json").read_text(encoding="utf-8"))
    assert cfg["servers"]["microsoft-learn"] == {"type": "http", "url": LEARN_MCP_URL}


def test_no_secrets_in_workspace_config():
    text = (ROOT / ".vscode" / "mcp.json").read_text(encoding="utf-8").lower()
    for word in ("key", "token", "secret", "password"):
        assert word not in text


@pytest.mark.live
@pytest.mark.skipif(os.environ.get("MCP_COURSE_OFFLINE") == "1", reason="offline run requested")
def test_live_learn_server_search(tmp_path):
    out = tmp_path / "evidence.json"
    assert main(["Azure Functions MCP", "--out", str(out)]) == 0
    ev = json.loads(out.read_text(encoding="utf-8"))
    assert ev["kind"] == "ACTUAL_EXECUTION"
    assert SEARCH_TOOL in {t["name"] for t in ev["tools"]}
    assert ev["result"]["is_error"] is False and ev["result"]["text_chars"] > 0
    assert ev["negotiated_protocol_version"]  # recorded, not assumed
