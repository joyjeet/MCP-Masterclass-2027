"""Episode 10 capstone: sandbox work items in Azure Table Storage behind an independent human approval.

Flow (each step is a separate, audited call):
1. an agent (role DevOps.Requester) calls the MCP tool propose_work_item -> a pending request bound to the payload hash;
2. a HUMAN with role DevOps.Approver calls the HTTP endpoint POST /api/approvals/{request_id} through API Management
   (never an MCP tool, so a model cannot approve) -> an APPROVAL row; the approver must not be the requester;
3. the agent calls create_work_item(request_id, idempotency_key) -> ONE single-partition transaction (Episode 10 store):
   approval consumed + counter + work item + idempotency record + outbox event; retries return the original result.
The payload is always read back from the server-side request row, never from the model's arguments at step 3.
"""
from __future__ import annotations

import json
import logging
import os
import re
import uuid
from datetime import UTC, datetime

from devops_core.canonical import binding_hash
from devops_core.data import SERVICES
from identity import Caller
from workitem_store import store
from workitem_store.backend import AlreadyExists, Op

SEVERITIES = ("sev1", "sev2", "sev3", "sev4")
IDEM = re.compile(r"^[A-Za-z0-9-]{16,64}$")
REQ_ID = re.compile(r"^req-[0-9a-f]{12}$")
WI_ID = re.compile(r"^WI-[0-9]{4,8}$")
REQUESTER, APPROVER = "DevOps.Requester", "DevOps.Approver"
audit_log = logging.getLogger("course.audit")


class CapstoneError(Exception):
    """Expected, client-visible refusal with a stable code (FORBIDDEN, SELF_APPROVAL, APPROVAL_INVALID, ...)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code, self.message = code, message

    def to_dict(self) -> dict:
        return {"error": {"code": self.code, "message": self.message}}
_table = None


def set_table(t) -> None:          # tests inject FakeTables
    global _table
    _table = t


def table():
    global _table
    if _table is None:
        from azure.identity import ManagedIdentityCredential
        from workitem_store.backend import AzureTables
        _table = AzureTables(os.environ["COURSE_TABLE_ENDPOINT"], os.environ.get("COURSE_TABLE_NAME", "workitems"),
                             ManagedIdentityCredential(client_id=os.environ["AZURE_CLIENT_ID"]))
    store.init_counter(_table)
    return _table


def audit(event: str, caller: Caller | None, outcome: str, **extra) -> None:
    """One structured line per decision: pseudonymous actor, no names, no e-mail, no tokens, no payload text."""
    rec = {"audit": event, "outcome": outcome, "actor": caller.actor if caller else None,
           "client_app": caller.client_app if caller else None, "identity_source": caller.source if caller else None, **extra}
    audit_log.warning(json.dumps(rec, separators=(",", ":"), sort_keys=True))


def _need(caller: Caller, role: str) -> None:
    if not caller.has_role(role):
        raise CapstoneError("FORBIDDEN", f"requires the {role} app role (assigned in Microsoft Entra ID)")


def propose_work_item(caller: Caller, title: str, service: str, severity: str) -> dict:
    _need(caller, REQUESTER)
    title = (title or "").strip()
    if not 5 <= len(title) <= 120:
        raise CapstoneError("INVALID_ARGUMENT", "title must be 5-120 characters")
    if service not in SERVICES:
        raise CapstoneError("INVALID_ARGUMENT", f"service must be one of {', '.join(SERVICES)}")
    if severity not in SEVERITIES:
        raise CapstoneError("INVALID_ARGUMENT", f"severity must be one of {', '.join(SEVERITIES)}")
    payload = {"title": title, "service": service, "severity": severity}
    rid = "req-" + uuid.uuid4().hex[:12]
    table().transact([Op("create", {"PartitionKey": store.PK, "RowKey": f"REQ|{rid}", "payload": json.dumps(payload, sort_keys=True),
                                    "payload_sha256": binding_hash(payload), "requester": caller.actor, "state": "pending",
                                    "created_utc": datetime.now(UTC).isoformat()})])
    return {"request_id": rid, "status": "approval_required", "payload_sha256": binding_hash(payload),
            "next_step": "A human with the DevOps.Approver role must approve this request outside MCP; then call "
                         "create_work_item with the request_id and a new idempotency_key."}


def _request(rid: str) -> tuple[dict, dict]:
    if not REQ_ID.fullmatch(rid or ""):
        raise CapstoneError("INVALID_ARGUMENT", "request_id must look like req-<12 hex>")
    got = table().get(store.PK, f"REQ|{rid}")
    if not got:
        raise CapstoneError("NOT_FOUND", "no such request")
    return got[0], json.loads(got[0]["payload"])


def approve(caller: Caller, rid: str) -> dict:
    """HUMAN endpoint (HTTP, not MCP)."""
    _need(caller, APPROVER)
    req, payload = _request(rid)
    if req["requester"] == caller.actor:
        raise CapstoneError("SELF_APPROVAL", "the requester cannot approve their own change")
    try:
        out = store.issue_approval(table(), rid, payload, caller.actor)
    except AlreadyExists:
        raise CapstoneError("ALREADY_APPROVED", "this request already has an approval") from None
    return {"request_id": rid, "approved": True, "payload_sha256": out["payload_sha256"], "expires_utc": out["expires_utc"]}


def create_work_item(caller: Caller, rid: str, idempotency_key: str) -> dict:
    _need(caller, REQUESTER)
    if not IDEM.fullmatch(idempotency_key or ""):
        raise CapstoneError("INVALID_ARGUMENT", "idempotency_key must be 16-64 letters, digits or hyphens")
    req, payload = _request(rid)
    if req["requester"] != caller.actor:
        raise CapstoneError("FORBIDDEN", "only the requester can execute this request")
    try:
        return store.create_work_item(table(), caller.actor, payload, rid, idempotency_key)
    except store.StoreError as e:
        raise CapstoneError(e.code, str(e)) from None


def get_work_item(caller: Caller, wid: str) -> dict:
    if not (caller.has_role(REQUESTER) or caller.has_role(APPROVER)):
        raise CapstoneError("FORBIDDEN", "requires DevOps.Requester or DevOps.Approver")
    if not WI_ID.fullmatch(wid or ""):
        raise CapstoneError("INVALID_ARGUMENT", "work_item_id must look like WI-2001")
    got = table().get(store.PK, f"WI|{wid}")
    if not got:
        raise CapstoneError("NOT_FOUND", "no such work item")
    e = got[0]
    return {"work_item_id": wid, "title": e["title"], "service": e["service"], "severity": e["severity"],
            "created_by": e["created_by"], "approved_by": e["approved_by"]}
