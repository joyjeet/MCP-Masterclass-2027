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
_ALL = {f.get_function_name(): json.loads(f.get_function_json())["bindings"] for f in fa.app.get_functions()}
_BINDINGS = {n: b[0] for n, b in _ALL.items() if b[0]["type"] == "mcpToolTrigger"}
_HTTP = {n: b[0] for n, b in _ALL.items() if b[0]["type"] == "httpTrigger"}


def bindings():
    return _BINDINGS


def test_read_only_tools_with_result_schema():
    b = bindings()
    assert set(b) == {"get_application_health", "get_error_summary", "search_project_docs", "get_caller_identity",
                      "propose_work_item", "create_work_item", "get_work_item"}       # Episode 10 capstone adds three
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


def test_capstone_tool_properties_and_no_identity_arguments():
    props = {n: {p["propertyName"]: p["isRequired"] for p in json.loads(b["toolProperties"])} for n, b in bindings().items()}
    assert props["propose_work_item"] == {"title": True, "service": True, "severity": True}
    assert props["create_work_item"] == {"request_id": True, "idempotency_key": True}      # payload comes from the server
    for n in ("propose_work_item", "create_work_item", "get_work_item"):
        assert not set(props[n]) & {"actor", "approver", "approved", "role", "roles", "user"}, n


def test_http_routes_have_no_key_and_rely_on_easy_auth():
    # anonymous at the Functions level ONLY because App Service Authentication is the gate; the handler fails closed
    assert {n: (b["route"], b["authLevel"].upper()) for n, b in _HTTP.items()} == {
        "approve_request": ("approvals/{request_id}", "ANONYMOUS"),
        "rest_health": ("diag/health/{service}", "ANONYMOUS"),
        "rest_errors": ("diag/errors/{service}", "ANONYMOUS")}
    req = fa.func.HttpRequest(method="GET", url="/api/diag/health/orders-api", headers={}, body=b"",
                              route_params={"service": "orders-api"})
    os.environ.pop("WEBSITE_AUTH_ENABLED", None)
    r = fa.rest_health(req)
    assert r.status_code == 401 and json.loads(r.get_body())["error"]["code"] == "UNAUTHENTICATED"
