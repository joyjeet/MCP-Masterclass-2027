"""Solution 06: the Azure Functions host keeps the Episode 3 contract (offline; run from src/azure-functions)."""
import json
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src" / "azure-functions"), str(REPO / "src" / "python-server"), str(REPO / "src" / "table-store")]

import function_app as fa  # noqa: E402
from devops_core import contracts, diagnostics, docs  # noqa: E402

CASES = [
    ("get_application_health", diagnostics.get_application_health, ("orders-api",)),
    ("get_error_summary", diagnostics.get_error_summary, ("payments-api", 30)),
    ("search_project_docs", docs.search, ("connection pool", 3)),
]


def as_dict(r):
    return {"content": [c.model_dump() for c in r.content], "structuredContent": r.structured_content, "isError": r.is_error}


@pytest.mark.parametrize("tool,fn,args", CASES)
def test_same_result_as_stdio_core(tool, fn, args):
    parsed = contracts.parse_tool_result(tool, as_dict(fa._result(tool, fn, *args)))
    assert parsed["ok"] and parsed["wire"] == "structured"
    assert parsed["data"] == fn(*args)


def test_invalid_service_is_json_text_error_only():
    r = fa._result("get_application_health", diagnostics.get_application_health, "billing-api")
    assert r.is_error and r.structured_content is None
    assert json.loads(r.content[0].text)["error"]["code"] == "INVALID_ARGUMENT"


def test_package_is_safe():
    subprocess.run([sys.executable, str(REPO / "scripts/azure/package_functions.py")], check=True, capture_output=True)
    z = zipfile.ZipFile(REPO / "dist/functions.zip")
    for info in z.infolist():
        mode = info.external_attr >> 16
        assert stat.S_ISREG(mode) and mode & 0o444 == 0o444, info.filename
    assert "devops_core/approval_cli.py" not in z.namelist()
    assert json.loads(z.read("host.json"))["extensions"]["mcp"]["system"]["webhookAuthorizationLevel"] == "System"
