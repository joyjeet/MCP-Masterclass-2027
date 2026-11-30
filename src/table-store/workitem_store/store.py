"""Episode 10: durable approvals, idempotency and an outbox on Azure Table Storage.

One partition per project ("contoso-orders"). Row keys:
  APPROVAL|<id>   issued by a human outside MCP; bound to the payload hash (devops_core.canonical.binding_hash)
  IDEM|<key>      idempotency record: which work item a key produced, for which actor and payload hash
  COUNTER|wi      next work-item number (ETag-guarded)
  WI|<id>         the work item
  OUTBOX|<n>      an event to publish after commit (at-least-once; consumers dedupe by event id)

create_work_item() reads, then commits ONE entity group transaction in that partition:
  replace APPROVAL (If-Match) + replace COUNTER (If-Match) + create WI + create IDEM + create OUTBOX.
Either all five happen or none. If another writer changed the approval or the counter first, the service answers 412 and
nothing is written; the caller re-reads: a retry with the same key then finds IDEM and returns the original item.
Atomicity exists ONLY inside one partition: nothing here claims a transaction across partitions or tables.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from devops_core.canonical import binding_hash

from .backend import AlreadyExists, Op, PreconditionFailed

PK = "contoso-orders"
MAX_ATTEMPTS = 3


class StoreError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code

    def to_dict(self) -> dict:
        return {"error": {"code": self.code, "message": str(self)}}


def _now() -> datetime:
    return datetime.now(UTC)


def issue_approval(table, approval_id: str, payload: dict, approver: str, minutes: int = 15) -> dict:
    """Run by a HUMAN tool outside MCP (like Part 1's approval CLI). Never exposed as an MCP tool."""
    ent = {"PartitionKey": PK, "RowKey": f"APPROVAL|{approval_id}", "payload_sha256": binding_hash(payload),
           "approver": approver, "state": "issued", "expires_utc": (_now() + timedelta(minutes=minutes)).isoformat()}
    table.transact([Op("create", ent)])
    return {"approval_id": approval_id, "payload_sha256": ent["payload_sha256"], "expires_utc": ent["expires_utc"]}


def init_counter(table) -> None:
    if table.get(PK, "COUNTER|wi") is None:
        try:
            table.transact([Op("create", {"PartitionKey": PK, "RowKey": "COUNTER|wi", "next": 2001})])
        except AlreadyExists:
            pass


def create_work_item(table, actor: str, payload: dict, approval_id: str, idempotency_key: str) -> dict:
    h = binding_hash(payload)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        idem = table.get(PK, f"IDEM|{idempotency_key}")
        if idem:
            # bound to actor + operation + target + payload (OD-043): another caller reusing the key learns nothing
            if idem[0]["payload_sha256"] != h or idem[0].get("actor") != actor:
                raise StoreError("IDEMPOTENCY_CONFLICT", "this idempotency key was used for a different request")
            return {"work_item_id": idem[0]["work_item_id"], "created": False, "attempts": attempt}
        appr = table.get(PK, f"APPROVAL|{approval_id}")
        if not appr:
            raise StoreError("APPROVAL_INVALID", "unknown approval")
        a, a_etag = appr
        if a["state"] != "issued":
            raise StoreError("APPROVAL_INVALID", f"approval is {a['state']}")
        if a["payload_sha256"] != h:
            raise StoreError("APPROVAL_INVALID", "approval was issued for a different payload")
        if datetime.fromisoformat(a["expires_utc"]) < _now():
            raise StoreError("APPROVAL_INVALID", "approval expired")
        if a["approver"] == actor:
            raise StoreError("APPROVAL_INVALID", "requester cannot approve their own change")
        counter = table.get(PK, "COUNTER|wi")
        if counter is None:
            raise StoreError("NOT_INITIALISED", "counter missing: run init_counter")
        c, c_etag = counter
        wi_id = f"WI-{c['next']}"
        event_id = f"{idempotency_key}"
        ops = [
            Op("replace", {**a, "state": "consumed", "consumed_by": actor, "work_item_id": wi_id}, a_etag),
            Op("replace", {**c, "next": c["next"] + 1}, c_etag),
            Op("create", {"PartitionKey": PK, "RowKey": f"WI|{wi_id}", "title": payload["title"], "service": payload["service"],
                          "severity": payload["severity"], "created_by": actor, "approved_by": a["approver"]}),
            Op("create", {"PartitionKey": PK, "RowKey": f"IDEM|{idempotency_key}", "work_item_id": wi_id, "payload_sha256": h,
                          "actor": actor}),
            Op("create", {"PartitionKey": PK, "RowKey": f"OUTBOX|{event_id}", "event": "work_item.created",
                          "body": json.dumps({"work_item_id": wi_id, "service": payload["service"]}, separators=(",", ":"))}),
        ]
        try:
            table.transact(ops)
            return {"work_item_id": wi_id, "created": True, "attempts": attempt}
        except (PreconditionFailed, AlreadyExists):
            continue              # someone else committed first: re-read and decide again (no partial writes exist)
    raise StoreError("CONFLICT", f"gave up after {MAX_ATTEMPTS} attempts")


def drain_outbox(table, publish) -> list[str]:
    """Publish each outbox event, then delete it with If-Match. At-least-once: a crash between publish and delete
    re-publishes on the next run, so consumers must dedupe by event id."""
    done = []
    for ent, etag in table.query_prefix(PK, "OUTBOX|"):
        event_id = ent["RowKey"].split("|", 1)[1]
        publish(event_id, ent["event"], json.loads(ent["body"]))
        try:
            table.delete(PK, ent["RowKey"], etag)
        except PreconditionFailed:
            pass                  # another drainer handled it
        done.append(event_id)
    return done
