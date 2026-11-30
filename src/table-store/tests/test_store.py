"""Offline tests against FakeTables (a model of the documented rules, not evidence about Azure)."""
import threading

import pytest

from workitem_store.backend import FakeTables, NotSupported, Op, PreconditionFailed
from workitem_store.store import PK, StoreError, create_work_item, drain_outbox, init_counter, issue_approval

PAYLOAD = {"title": "Orders API: connection pool exhausted", "service": "orders-api", "severity": "sev2",
           "description": "Pool at 100/100 with 412 waiting (synthetic incident).", "source_draft_id": "DRAFT-0001"}


@pytest.fixture
def table():
    t = FakeTables()
    init_counter(t)
    issue_approval(t, "APR-1", PAYLOAD, approver="entra:approver000001")
    return t


def rows(t, prefix):
    return [e for e, _ in t.query_prefix(PK, prefix)]


def test_commit_writes_all_five_rows_atomically(table):
    r = create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    assert r == {"work_item_id": "WI-2001", "created": True, "attempts": 1}
    assert len(rows(table, "WI|")) == 1 and len(rows(table, "IDEM|")) == 1 and len(rows(table, "OUTBOX|")) == 1
    assert rows(table, "APPROVAL|")[0]["state"] == "consumed"


def test_retry_same_key_returns_original(table):
    a = create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    b = create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    assert b["work_item_id"] == a["work_item_id"] and b["created"] is False and len(rows(table, "WI|")) == 1


def test_same_key_other_actor_conflicts_and_leaks_nothing(table):
    create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    with pytest.raises(StoreError) as e:
        create_work_item(table, "entra:someoneelse01", PAYLOAD, "APR-1", "idem-key-0000000001")
    assert e.value.code == "IDEMPOTENCY_CONFLICT" and "WI-" not in str(e.value)


def test_same_key_different_payload_conflicts(table):
    create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    with pytest.raises(StoreError) as e:
        create_work_item(table, "entra:requester0001", {**PAYLOAD, "severity": "sev1"}, "APR-1", "idem-key-0000000001")
    assert e.value.code == "IDEMPOTENCY_CONFLICT"


@pytest.mark.parametrize("change,code", [
    ({"severity": "sev1"}, "APPROVAL_INVALID"),                      # approval bound to a different payload
])
def test_approval_bound_to_payload(table, change, code):
    with pytest.raises(StoreError) as e:
        create_work_item(table, "entra:requester0001", {**PAYLOAD, **change}, "APR-1", "idem-key-0000000002")
    assert e.value.code == code and rows(table, "WI|") == []


def test_self_approval_and_reuse_refused(table):
    with pytest.raises(StoreError):
        create_work_item(table, "entra:approver000001", PAYLOAD, "APR-1", "idem-key-0000000003")
    create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    with pytest.raises(StoreError) as e:                              # a consumed approval cannot create a second item
        create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000009")
    assert "consumed" in str(e.value) and len(rows(table, "WI|")) == 1


def test_two_writers_one_approval_exactly_one_item(table):
    results, errors = [], []
    barrier = threading.Barrier(2)
    orig = table.transact
    def writer(key):
        try:
            results.append(create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", key))
        except StoreError as e:
            errors.append(e.code)
        except threading.BrokenBarrierError:
            errors.append("barrier")
    ts = [threading.Thread(target=writer, args=(k,)) for k in ("idem-key-aaaaaaaaaa1", "idem-key-bbbbbbbbbb2")]
    # both writers have READ the approval and counter before either commits (the 5-operation transaction waits)
    table.transact = lambda ops: (barrier.wait(timeout=5), orig(ops))[1] if len(ops) == 5 else orig(ops)
    [t.start() for t in ts]; [t.join() for t in ts]
    assert len(rows(table, "WI|")) == 1 and len(results) == 1 and errors == ["APPROVAL_INVALID"]


def test_cross_partition_transaction_refused():
    t = FakeTables()
    with pytest.raises(NotSupported):
        t.transact([Op("create", {"PartitionKey": "a", "RowKey": "1"}), Op("create", {"PartitionKey": "b", "RowKey": "1"})])


def test_stale_etag_412_and_nothing_written():
    t = FakeTables()
    t.transact([Op("create", {"PartitionKey": "p", "RowKey": "x", "v": 1})])
    _, etag = t.get("p", "x")
    t.transact([Op("replace", {"PartitionKey": "p", "RowKey": "x", "v": 2}, etag)])
    with pytest.raises(PreconditionFailed):
        t.transact([Op("create", {"PartitionKey": "p", "RowKey": "y"}), Op("replace", {"PartitionKey": "p", "RowKey": "x", "v": 3}, etag)])
    assert t.get("p", "y") is None and t.get("p", "x")[0]["v"] == 2


def test_outbox_drain_at_least_once(table):
    create_work_item(table, "entra:requester0001", PAYLOAD, "APR-1", "idem-key-0000000001")
    seen = []
    assert drain_outbox(table, lambda i, ev, body: seen.append((i, ev, body["work_item_id"]))) == ["idem-key-0000000001"]
    assert seen == [("idem-key-0000000001", "work_item.created", "WI-2001")] and rows(table, "OUTBOX|") == []


def test_entity_once_per_transaction_and_size_limits():
    t = FakeTables()
    e = {"PartitionKey": "p", "RowKey": "x"}
    with pytest.raises(NotSupported):
        t.transact([Op("create", e), Op("replace", e, None)])
    with pytest.raises(NotSupported):
        t.transact([Op("create", {"PartitionKey": "p", "RowKey": str(i)}) for i in range(101)])
