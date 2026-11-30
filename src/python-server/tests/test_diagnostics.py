"""Episode 3: synthetic diagnostics business logic."""
import pytest

from devops_core import ToolFailure, contracts, diagnostics


def test_health_matches_contract():
    h = diagnostics.get_application_health("orders-api")
    assert h["status"] == "unhealthy" and h["data_source"] == "synthetic"
    contracts.validate_output("get_application_health", h)


@pytest.mark.parametrize("bad", ["orders", "", None, 5, "../etc/passwd", "ORDERS-API"])
def test_health_rejects_unknown_service(bad):
    with pytest.raises(ToolFailure) as e:
        diagnostics.get_application_health(bad)
    assert e.value.code == "INVALID_ARGUMENT"


def test_error_summary_counts_and_window():
    s60 = diagnostics.get_error_summary("orders-api", 60)
    s1440 = diagnostics.get_error_summary("orders-api", 1440)
    contracts.validate_output("get_error_summary", s60)
    assert s60["top_errors"][0]["code"] == "DB_POOL_TIMEOUT"
    assert 0 < s60["total_errors"] < s1440["total_errors"] == 219
    assert diagnostics.get_error_summary("inventory-api")["total_errors"] == 0


@pytest.mark.parametrize("w", [4, 1441, True, "60", 60.0])
def test_error_summary_rejects_bad_window(w):
    with pytest.raises(ToolFailure):
        diagnostics.get_error_summary("orders-api", w)
