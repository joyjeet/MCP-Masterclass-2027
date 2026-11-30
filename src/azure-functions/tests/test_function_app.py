"""Offline checks of the Functions app: generated MCP bindings + the shared result helper (no Azure, no host)."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "src" / "python-server")]
os.environ.setdefault("DEVOPS_SAMPLE_DATA", str(REPO / "sample-data"))

import function_app as fa  # noqa: E402


# FunctionApp.get_functions() may be called only once per app object (a second call reports duplicate names)
_BINDINGS = {f.get_function_name(): json.loads(f.get_function_json())["bindings"][0] for f in fa.app.get_functions()}


def bindings():
    return _BINDINGS


def test_read_only_tools_with_result_schema():
    b = bindings()
    assert set(b) == {"get_application_health", "get_error_summary", "search_project_docs", "get_caller_identity"}
    for name, binding in b.items():
        assert binding["type"] == "mcpToolTrigger"
        # Regression: without useResultSchema the extension returns str(CallToolResult) as plain text
        assert binding.get("useResultSchema") is True, name


def test_required_properties_match_contract():
    props = {n: {p["propertyName"]: p["isRequired"] for p in json.loads(b["toolProperties"])} for n, b in bindings().items()}
    assert props["get_error_summary"] == {"service": True, "window_minutes": False}
    assert props["search_project_docs"] == {"query": True, "max_results": False}


def test_success_has_structured_content_and_identical_text():
    r = fa._result("get_application_health", fa.diagnostics.get_application_health, "orders-api")
    assert not r.is_error and json.loads(r.content[0].text) == r.structured_content


def test_error_is_json_text_only():
    r = fa._result("get_application_health", fa.diagnostics.get_application_health, "billing-api")
    assert r.is_error and r.structured_content is None
    assert json.loads(r.content[0].text)["error"]["code"] == "INVALID_ARGUMENT"


def test_identity_tool_takes_no_caller_arguments():
    # identity must never be an argument the model or client can fill in
    assert json.loads(bindings()["get_caller_identity"]["toolProperties"]) == []
