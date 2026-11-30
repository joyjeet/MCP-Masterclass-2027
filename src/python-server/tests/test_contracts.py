"""Episode 4-5: strict canonical result parsing (prompt §19)."""
import json

import pytest

from devops_core import contracts


GOOD = {"service": "orders-api", "status": "unhealthy", "observed_at": "2027-01-12T09:40:00Z", "data_source": "synthetic",
        "checks": [{"name": "disk", "status": "pass", "detail": "ok"}]}


def _txt(s):
    return {"content": [{"type": "text", "text": s}]}


def test_parse_structured_and_text_json_are_equivalent():
    a = contracts.parse_tool_result("get_application_health", {"structuredContent": GOOD, **_txt(json.dumps(GOOD))})
    b = contracts.parse_tool_result("get_application_health", _txt(json.dumps(GOOD)))
    assert a["data"] == b["data"] and a["wire"] == "structured" and b["wire"] == "text-json"


@pytest.mark.parametrize("payload,why", [
    ("The service is unhealthy because the DB pool is exhausted.", "prose"),
    ('{"service": "orders-api", "status": ', "malformed JSON"),
    (json.dumps({k: v for k, v in GOOD.items() if k != "status"}), "missing field"),
    (json.dumps({**GOOD, "status": "on-fire"}), "bad enum"),
    (json.dumps({**GOOD, "checks": "none"}), "bad type"),
    (json.dumps({**{k: v for k, v in GOOD.items() if k != "observed_at"}, "observedAt": GOOD["observed_at"]}), "camelCase"),
    (json.dumps({**GOOD, "data_source": "production"}), "const"),
    (json.dumps([GOOD]), "array not object"),
])
def test_parse_rejects_invalid(payload, why):
    with pytest.raises(contracts.ContractViolation):
        contracts.parse_tool_result("get_application_health", _txt(payload))


def test_parse_rejects_text_structured_mismatch_and_two_blocks():
    with pytest.raises(contracts.ContractViolation):
        contracts.parse_tool_result("get_application_health",
                                    {"structuredContent": GOOD, **_txt(json.dumps({**GOOD, "status": "healthy"}))})
    with pytest.raises(contracts.ContractViolation):
        contracts.parse_tool_result("get_application_health",
                                    {"content": [{"type": "text", "text": json.dumps(GOOD)}] * 2})


def test_parse_error_payload_strictly():
    ok = contracts.parse_tool_result("get_work_item", {"isError": True, **_txt('{"error":{"code":"NOT_FOUND","message":"x"}}')})
    assert ok["ok"] is False and ok["data"]["error"]["code"] == "NOT_FOUND"
    with pytest.raises(contracts.ContractViolation):  # SDK prose error is not a contract error
        contracts.parse_tool_result("get_work_item", {"isError": True, **_txt("Input validation error: 'id' is a required property")})
    with pytest.raises(contracts.ContractViolation):
        contracts.parse_tool_result("get_work_item", {"isError": True, **_txt('{"error":{"code":"OOPS","message":"x"}}')})


def test_optional_fields_allowed():
    w = {"id": "WI-1001", "title": "t", "service": "orders-api", "severity": "sev3", "state": "active",
         "created_at": "2027-01-05T10:00:00Z", "created_by": "seed", "source": "seed"}
    contracts.validate_output("get_work_item", w)
    contracts.validate_output("list_work_items", {"items": []})
    contracts.validate_output("get_error_summary", {"service": "inventory-api", "window_minutes": 60, "total_errors": 0,
                                                     "top_errors": [], "data_source": "synthetic"})
