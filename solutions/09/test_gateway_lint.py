import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from gateway_lint import lint  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def copy(tmp_path):
    shutil.copytree(ROOT / "infrastructure" / "apim", tmp_path / "infrastructure" / "apim")
    return tmp_path


def edit(root, rel, old, new):
    p = root / "infrastructure" / "apim" / rel
    t = p.read_text()
    assert old in t, (rel, old)
    p.write_text(t.replace(old, new))


def test_course_configuration_is_clean():
    assert lint(ROOT) == []


def test_missing_operation(copy):
    edit(copy, "main.bicep", "operations/get-errors'", "operations/get-deploys'")
    assert any("get-deploys" in p for p in lint(copy))


def test_mcp_without_rate_limit(copy):
    edit(copy, "policies/diagnostics-mcp.xml", "rate-limit-by-key", "set-variable")
    assert any("diagnostics-mcp: no rate-limit" in p for p in lint(copy))


def test_open_api_without_token_validation(copy):
    edit(copy, "policies/approvals-api.xml", "validate-azure-ad-token", "check-header")
    assert any("approvals-api: no subscription key" in p for p in lint(copy))


def test_identity_header_must_be_overwritten(copy):
    edit(copy, "policies/devops-mcp.xml", 'name="X-Course-User" exists-action="override"', 'name="X-Course-User" exists-action="skip"')
    assert any("X-Course-User" in p for p in lint(copy))


def test_backend_must_use_managed_identity(copy):
    p = copy / "infrastructure" / "apim" / "policies" / "devops-mcp.xml"
    import re
    p.write_text(re.sub(r"<authentication-managed-identity[^>]*/>", "", p.read_text()))
    assert any("devops-mcp: backend call" in x for x in lint(copy))
