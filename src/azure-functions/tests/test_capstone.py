"""Offline tests: gateway-mode identity + the capstone approval/work-item flow on FakeTables (a model of Table Storage).
Live behaviour is shown only by the Episode 10 capstone captures against real Azure."""
import base64
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "python-server"), str(HERE.parents[0] / "table-store")]
import capstone  # noqa: E402
from identity import BackendBypass, Unauthenticated, caller_from_headers  # noqa: E402
from workitem_store.backend import FakeTables  # noqa: E402

TID, GW = "11111111-1111-1111-1111-111111111111", "99999999-0000-0000-0000-000000000001"
ENV = {"WEBSITE_AUTH_ENABLED": "True", "COURSE_ALLOWED_TENANT": TID, "COURSE_GATEWAY_CLIENT_ID": GW}


def principal(oid, azp, roles=()):
    claims = [{"typ": "oid", "val": oid}, {"typ": "tid", "val": TID}, {"typ": "azp", "val": azp}] + [{"typ": "roles", "val": r} for r in roles]
    return base64.b64encode(json.dumps({"auth_typ": "aad", "claims": claims}).encode()).decode()


def user(oid, roles=(), azp="agent-app"):
    return base64.b64encode(json.dumps({"oid": oid, "tid": TID, "azp": azp, "roles": list(roles)}).encode()).decode()


def via_gateway(oid, roles=()):
    return caller_from_headers({"X-MS-CLIENT-PRINCIPAL": principal("gw-oid", GW), "X-Course-User": user(oid, roles)}, ENV)


def test_gateway_user_identity_and_roles():
    c = via_gateway("agent-oid", ["DevOps.Requester"])
    assert c.actor.startswith("entra:") and c.roles == ("DevOps.Requester",) and c.source == "api-management-validated-token"


def test_direct_call_is_backend_bypass_even_with_forged_user_header():
    with pytest.raises(BackendBypass):
        caller_from_headers({"X-MS-CLIENT-PRINCIPAL": principal("me", "04b07795-8ddb-461a-bbee-02f9e1bf7b46", ["DevOps.Approver"]),
                             "X-Course-User": user("someone-else", ["DevOps.Approver"])}, ENV)


def test_gateway_without_user_assertion_or_wrong_tenant_refused():
    with pytest.raises(Unauthenticated):
        caller_from_headers({"X-MS-CLIENT-PRINCIPAL": principal("gw-oid", GW)}, ENV)
    bad = base64.b64encode(json.dumps({"oid": "x", "tid": "22222222-2222-2222-2222-222222222222"}).encode()).decode()
    with pytest.raises(Unauthenticated):
        caller_from_headers({"X-MS-CLIENT-PRINCIPAL": principal("gw-oid", GW), "X-Course-User": bad}, ENV)


def test_no_easy_auth_means_no_identity():
    with pytest.raises(Unauthenticated):
        caller_from_headers({"X-MS-CLIENT-PRINCIPAL": principal("gw-oid", GW), "X-Course-User": user("a")}, {"WEBSITE_AUTH_ENABLED": "false"})


@pytest.fixture
def flow():
    capstone.set_table(FakeTables())
    agent, human = via_gateway("agent-oid", ["DevOps.Requester"]), via_gateway("human-oid", ["DevOps.Approver"])
    return agent, human


def test_full_flow_idempotent_and_persisted(flow):
    agent, human = flow
    rid = capstone.propose_work_item(agent, "Payments latency spike", "payments-api", "sev2")["request_id"]
    with pytest.raises(capstone.CapstoneError) as e:
        capstone.create_work_item(agent, rid, "idem-0000000000000001")
    assert e.value.code == "APPROVAL_INVALID"                      # not approved yet: nothing written
    assert capstone.approve(human, rid)["approved"] is True
    first = capstone.create_work_item(agent, rid, "idem-0000000000000001")
    again = capstone.create_work_item(agent, rid, "idem-0000000000000001")
    assert first["created"] is True and again == {**first, "created": False}
    with pytest.raises(capstone.CapstoneError) as e:                 # duplicate write with a NEW key: approval consumed
        capstone.create_work_item(agent, rid, "idem-0000000000000002")
    assert e.value.code == "APPROVAL_INVALID"
    wi = capstone.get_work_item(human, first["work_item_id"])
    assert wi["created_by"] == agent.actor and wi["approved_by"] == human.actor


def test_permissions_and_self_approval(flow):
    agent, human = flow
    with pytest.raises(capstone.CapstoneError) as e:
        capstone.propose_work_item(human, "Payments latency spike", "payments-api", "sev2")
    assert e.value.code == "FORBIDDEN"                               # approver is not a requester
    rid = capstone.propose_work_item(agent, "Payments latency spike", "payments-api", "sev2")["request_id"]
    with pytest.raises(capstone.CapstoneError) as e:
        capstone.approve(agent, rid)
    assert e.value.code == "FORBIDDEN"                               # agent lacks DevOps.Approver
    both = via_gateway("agent-oid", ["DevOps.Requester", "DevOps.Approver"])
    with pytest.raises(capstone.CapstoneError) as e:
        capstone.approve(both, rid)
    assert e.value.code == "SELF_APPROVAL"
    capstone.approve(human, rid)
    with pytest.raises(capstone.CapstoneError) as e:
        capstone.approve(human, rid)
    assert e.value.code == "ALREADY_APPROVED"


def test_invalid_arguments(flow):
    agent, _ = flow
    for args in (("x", "payments-api", "sev2"), ("Payments latency", "billing", "sev2"), ("Payments latency", "payments-api", "high")):
        with pytest.raises(capstone.CapstoneError) as e:
            capstone.propose_work_item(agent, *args)
        assert e.value.code == "INVALID_ARGUMENT"
