"""Solution 07: role authorization from the platform-validated principal only (offline; run from src/azure-functions)."""
import base64
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "azure-functions"))
from identity import Caller, Unauthenticated, caller_from_context  # noqa: E402

ON = {"WEBSITE_AUTH_ENABLED": "True"}
TID, OID = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-000000000000"


class Forbidden(Exception):
    pass


def authorize(context, role: str, env=None) -> Caller:
    caller = caller_from_context(context, env)          # raises Unauthenticated (fail closed)
    if not caller.has_role(role):
        raise Forbidden(f"{caller.actor} lacks the role {role}")
    return caller


def tool_error(exc: Exception) -> dict:
    code = "FORBIDDEN" if isinstance(exc, Forbidden) else "UNAUTHENTICATED"
    return {"error": {"code": code, "message": str(exc)}}


def ctx(roles=(), extra=None):
    claims = [{"typ": "http://schemas.microsoft.com/identity/claims/objectidentifier", "val": OID},
              {"typ": "http://schemas.microsoft.com/identity/claims/tenantid", "val": TID}]
    claims += [{"typ": "roles", "val": r} for r in roles]
    headers = {"X-MS-CLIENT-PRINCIPAL": base64.b64encode(json.dumps({"claims": claims}).encode()).decode(),
               "X-MS-CLIENT-PRINCIPAL-IDP": "aad", **(extra or {})}
    return {"transport": {"properties": {"headers": headers}}, "arguments": {"roles": ["DevOps.Approver"]}}


def test_role_from_principal_allowed():
    assert authorize(ctx(["DevOps.Approver"]), "DevOps.Approver", ON).has_role("DevOps.Approver")


def test_missing_role_forbidden_and_no_ids_leak():
    with pytest.raises(Forbidden) as e:
        authorize(ctx(extra={"X-Roles": "DevOps.Approver", "X-User": "admin"}), "DevOps.Approver", ON)
    body = json.dumps(tool_error(e.value))
    assert '"FORBIDDEN"' in body and OID not in body and TID not in body


def test_platform_auth_off_is_unauthenticated():
    with pytest.raises(Unauthenticated) as e:
        authorize(ctx(["DevOps.Approver"]), "DevOps.Approver", {})
    assert tool_error(e.value)["error"]["code"] == "UNAUTHENTICATED"
