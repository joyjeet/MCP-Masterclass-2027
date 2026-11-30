"""Episode 7 identity rules, offline. Each spoofing attempt below is also run against the live endpoint (evidence)."""
import base64
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from identity import Unauthenticated, caller_from_context  # noqa: E402

ON = {"WEBSITE_AUTH_ENABLED": "True"}
TID, OID = "11111111-2222-3333-4444-555555555555", "99999999-8888-7777-6666-000000000000"


def principal(claims: dict, idp="aad") -> dict:
    enc = base64.b64encode(json.dumps({"auth_typ": "aad", "claims": [{"typ": k, "val": v} for k, vs in claims.items()
                                                                      for v in (vs if isinstance(vs, list) else [vs])]}).encode()).decode()
    return {"transport": {"properties": {"headers": {"X-MS-CLIENT-PRINCIPAL": enc, "X-MS-CLIENT-PRINCIPAL-IDP": idp}}}}


GOOD = {"http://schemas.microsoft.com/identity/claims/objectidentifier": OID,
        "http://schemas.microsoft.com/identity/claims/tenantid": TID, "azp": "04b07795-8ddb-461a-bbee-02f9e1bf7b46"}


def test_validated_principal_gives_pseudonymous_actor():
    c = caller_from_context(principal(GOOD), ON)
    assert c.actor.startswith("entra:") and OID not in c.actor and TID not in json.dumps(c.to_dict())
    assert c.client_app == "04b07795-8ddb-461a-bbee-02f9e1bf7b46" and c.roles == ()


def test_roles_come_only_from_the_principal():
    c = caller_from_context(principal({**GOOD, "roles": ["DevOps.Approver"]}), ON)
    assert c.has_role("DevOps.Approver")


def test_header_is_ignored_when_platform_auth_is_off():
    # without App Service Authentication anyone can send X-MS-CLIENT-PRINCIPAL: it must not be trusted
    with pytest.raises(Unauthenticated):
        caller_from_context(principal({**GOOD, "roles": ["DevOps.Approver"]}), {})


@pytest.mark.parametrize("ctx", [
    None,
    {},
    {"transport": {"properties": {"headers": {}}}},
    {"transport": {"properties": {"headers": {"x-functions-key": "k"}}}},       # a key is not an identity
    {"transport": {"properties": {"headers": {"X-MS-CLIENT-PRINCIPAL": "not base64 json"}}}},
    {"transport": {"properties": {"headers": {"Authorization": "Bearer x", "X-User": "admin", "X-Roles": "Approver"}}}},
])
def test_fail_closed(ctx):
    with pytest.raises(Unauthenticated):
        caller_from_context(ctx, ON)


def test_other_identity_provider_refused():
    with pytest.raises(Unauthenticated):
        caller_from_context(principal(GOOD, idp="github"), ON)


def test_missing_object_or_tenant_refused():
    with pytest.raises(Unauthenticated):
        caller_from_context(principal({"azp": "x"}), ON)


def test_tenant_pinning():
    assert caller_from_context(principal(GOOD), {**ON, "COURSE_ALLOWED_TENANT": TID.upper()})
    with pytest.raises(Unauthenticated):
        caller_from_context(principal(GOOD), {**ON, "COURSE_ALLOWED_TENANT": "00000000-0000-0000-0000-000000000000"})


def test_header_names_are_case_insensitive_and_lists_accepted():
    ctx = principal(GOOD)
    h = ctx["transport"]["properties"]["headers"]
    ctx["transport"]["properties"]["headers"] = {k.lower(): [v] for k, v in h.items()}
    assert caller_from_context(ctx, ON).actor.startswith("entra:")
