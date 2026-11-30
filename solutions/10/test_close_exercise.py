"""Solution 10: close_work_item with ETag, idempotency and outbox in one single-partition transaction (offline)."""
import json
import sys
import threading
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "table-store"))
from devops_core.canonical import canonical_json  # noqa: E402
from workitem_store.backend import AlreadyExists, FakeTables, Op, PreconditionFailed  # noqa: E402
from workitem_store.store import PK, StoreError  # noqa: E402
import hashlib  # noqa: E402


def _h(work_item_id, resolution):
    return hashlib.sha256(canonical_json({"op": "close", "work_item_id": work_item_id, "resolution": resolution}).encode()).hexdigest()


def close_work_item(table, actor, work_item_id, resolution, idempotency_key):
    h = _h(work_item_id, resolution)
    for _ in range(3):
        idem = table.get(PK, f"IDEM|{idempotency_key}")
        if idem:
            if idem[0]["payload_sha256"] != h or idem[0]["actor"] != actor:
                raise StoreError("IDEMPOTENCY_CONFLICT", "key used for a different request")
            return {"work_item_id": work_item_id, "closed": False}
        wi = table.get(PK, f"WI|{work_item_id}")
        if not wi:
            raise StoreError("NOT_FOUND", "no such work item")
        w, etag = wi
        if w.get("state") == "closed":
            raise StoreError("ALREADY_CLOSED", "work item is already closed")
        try:
            table.transact([
                Op("replace", {**w, "state": "closed", "resolution": resolution, "closed_by": actor}, etag),
                Op("create", {"PartitionKey": PK, "RowKey": f"IDEM|{idempotency_key}", "payload_sha256": h, "actor": actor,
                              "work_item_id": work_item_id}),
                Op("create", {"PartitionKey": PK, "RowKey": f"OUTBOX|{idempotency_key}", "event": "work_item.closed",
                              "body": json.dumps({"work_item_id": work_item_id})}),
            ])
            return {"work_item_id": work_item_id, "closed": True}
        except (PreconditionFailed, AlreadyExists):
            continue
    raise StoreError("CONFLICT", "gave up")


@pytest.fixture
def table():
    t = FakeTables()
    t.transact([Op("create", {"PartitionKey": PK, "RowKey": "WI|WI-2001", "title": "x", "state": "open"})])
    return t


def outbox(t):
    return [e for e, _ in t.query_prefix(PK, "OUTBOX|")]


def test_close_then_retry(table):
    assert close_work_item(table, "entra:a", "WI-2001", "fixed", "k-000000000001")["closed"] is True
    assert close_work_item(table, "entra:a", "WI-2001", "fixed", "k-000000000001")["closed"] is False
    assert len(outbox(table)) == 1


def test_concurrent_close_one_winner(table):
    orig, barrier, out = table.transact, threading.Barrier(2), []
    table.transact = lambda ops: (barrier.wait(timeout=5), orig(ops))[1] if len(ops) == 3 else orig(ops)

    def run(k):
        try:
            out.append(close_work_item(table, "entra:a", "WI-2001", "fixed", k)["closed"])
        except StoreError as e:
            out.append(e.code)
    ts = [threading.Thread(target=run, args=(k,)) for k in ("k-000000000001", "k-000000000002")]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert sorted(map(str, out)) == ["ALREADY_CLOSED", "True"] and len(outbox(table)) == 1


def test_unknown_item_writes_nothing(table):
    with pytest.raises(StoreError) as e:
        close_work_item(table, "entra:a", "WI-9999", "fixed", "k-000000000003")
    assert e.value.code == "NOT_FOUND" and outbox(table) == [] and table.get(PK, "IDEM|k-000000000003") is None
