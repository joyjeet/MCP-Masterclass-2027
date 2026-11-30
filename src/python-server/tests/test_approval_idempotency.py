"""Approval + idempotency semantics (prompt §34). Each test names the scenario from the prompt."""
import threading
from datetime import timedelta

import pytest

from devops_core import ToolFailure
from devops_core.approval_cli import issue_approval
from devops_core.workitems import WorkItemStore, _now

W = {"workitems.read", "workitems.write"}
ALICE, BOB = "user:alice", "user:bob"
KEY = "retry-key-0000000001"


def draft(store, actor=ALICE, **over):
    args = dict(title="Orders API DB pool exhaustion", description="Pool exhausted; payments p95 2.8 s",
                service="orders-api", severity="sev2", evidence=["DB_POOL_TIMEOUT x120 in 60 min"])
    args.update(over)
    return store.prepare(actor, **args)


def approve(store, d, requester=ALICE, **kw):
    return issue_approval(store, d["draft_id"], requester, "human:reviewer", **kw)["approval_id"]


def count(store):
    return store.db.execute("SELECT COUNT(*) FROM work_items").fetchone()[0]


def code_of(fn):
    with pytest.raises(ToolFailure) as e:
        fn()
    return e.value.code


def test_valid_approval_creates_exactly_one(store):
    d = draft(store)
    r = store.create(ALICE, W, d["draft_id"], approve(store, d), KEY)
    assert r["created"] is True and r["work_item"]["id"] == "WI-1004" and r["work_item"]["source"] == "agent-approved"
    assert count(store) == 4


def test_missing_approval(store):
    d = draft(store)
    assert code_of(lambda: store.create(ALICE, W, d["draft_id"], "", KEY)) == "APPROVAL_REQUIRED"
    assert count(store) == 3


def test_model_invented_approval_id(store):
    d = draft(store)
    assert code_of(lambda: store.create(ALICE, W, d["draft_id"], "auto-approved", KEY)) == "APPROVAL_INVALID"
    assert count(store) == 3


def test_expired_approval(store):
    d = draft(store)
    aid = approve(store, d, now=_now() - timedelta(minutes=20))
    assert code_of(lambda: store.create(ALICE, W, d["draft_id"], aid, KEY)) == "APPROVAL_INVALID"
    assert count(store) == 3


def test_changed_payload_after_approval(store):
    d = draft(store)
    aid = approve(store, d)
    # tamper with the stored draft (simulates a payload swap after the human looked at it)
    store.db.execute("UPDATE drafts SET payload_json=replace(payload_json,'sev2','sev1') WHERE draft_id=?", (d["draft_id"],))
    assert code_of(lambda: store.create(ALICE, W, d["draft_id"], aid, KEY)) == "APPROVAL_INVALID"
    assert count(store) == 3


def test_approval_for_other_draft(store):
    d1, d2 = draft(store), draft(store, title="Another proposal title")
    aid = approve(store, d1)
    assert code_of(lambda: store.create(ALICE, W, d2["draft_id"], aid, KEY)) == "APPROVAL_INVALID"


def test_unauthorized_identity(store):
    d = draft(store)
    aid = approve(store, d)
    assert code_of(lambda: store.create(BOB, W, d["draft_id"], aid, KEY)) == "APPROVAL_INVALID"   # approval is for alice
    assert code_of(lambda: store.create(ALICE, {"workitems.read"}, d["draft_id"], aid, KEY)) == "FORBIDDEN"  # no write scope
    assert code_of(lambda: store.create("", W, d["draft_id"], aid, KEY)) == "FORBIDDEN"
    assert count(store) == 3


def test_replayed_approval_with_new_key(store):
    d = draft(store)
    aid = approve(store, d)
    store.create(ALICE, W, d["draft_id"], aid, KEY)
    assert code_of(lambda: store.create(ALICE, W, d["draft_id"], aid, "different-key-000002")) == "APPROVAL_INVALID"
    assert count(store) == 4


def test_lost_response_identical_retry_returns_original(store):
    d = draft(store)
    aid = approve(store, d)
    first = store.create(ALICE, W, d["draft_id"], aid, KEY)
    # response lost; client retries the identical call (approval is already consumed)
    again = store.create(ALICE, W, d["draft_id"], aid, KEY)
    assert again["created"] is False and again["work_item"] == first["work_item"] and again["audit_id"] == first["audit_id"]
    assert count(store) == 4


def test_retry_after_approval_expiry_still_returns_original(store):
    d = draft(store)
    first = store.create(ALICE, W, d["draft_id"], approve(store, d), KEY)
    later = _now() + timedelta(hours=2)
    again = store.create(ALICE, W, d["draft_id"], "anything", KEY, now=later)
    assert again["work_item"]["id"] == first["work_item"]["id"] and again["created"] is False


def test_key_reuse_with_different_parameters_or_identity(store):
    d1 = draft(store)
    store.create(ALICE, W, d1["draft_id"], approve(store, d1), KEY)
    d2 = draft(store, severity="sev3")
    assert code_of(lambda: store.create(ALICE, W, d2["draft_id"], approve(store, d2), KEY)) == "IDEMPOTENCY_CONFLICT"
    d3 = draft(store, actor=BOB)
    assert code_of(lambda: store.create(BOB, W, d3["draft_id"], approve(store, d3, requester=BOB), KEY)) == "IDEMPOTENCY_CONFLICT"
    assert count(store) == 4


def test_concurrent_duplicate_requests_create_one(tmp_path):
    path = tmp_path / "c.sqlite"
    setup = WorkItemStore(path)
    d = draft(setup)
    aid = approve(setup, d)
    results, errors = [], []

    def worker():
        s = WorkItemStore(path)  # own connection, like separate server instances
        try:
            results.append(s.create(ALICE, W, d["draft_id"], aid, KEY))
        except ToolFailure as e:
            errors.append(e.code)
        finally:
            s.close()

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors, errors
    assert sum(r["created"] for r in results) == 1 and len({r["work_item"]["id"] for r in results}) == 1
    assert count(setup) == 4
    setup.close()


def test_failure_mid_transaction_rolls_back_everything(store, monkeypatch):
    d = draft(store)
    aid = approve(store, d)
    real = store._audit

    def boom(*a, **k):
        if a[2] == "CREATED":
            raise RuntimeError("disk full (simulated)")
        return real(*a, **k)
    monkeypatch.setattr(store, "_audit", boom)
    with pytest.raises(RuntimeError):
        store.create(ALICE, W, d["draft_id"], aid, KEY)
    monkeypatch.setattr(store, "_audit", real)
    assert count(store) == 3
    assert store.db.execute("SELECT used_at FROM approvals WHERE approval_id=?", (aid,)).fetchone()[0] is None
    assert store.db.execute("SELECT COUNT(*) FROM operations").fetchone()[0] == 0
    # the approval is still usable after the failure: retry succeeds once
    assert store.create(ALICE, W, d["draft_id"], aid, KEY)["created"] is True


def test_audit_records_every_outcome(store):
    d = draft(store)
    aid = approve(store, d)
    code_of(lambda: store.create(ALICE, W, d["draft_id"], "auto-approved", KEY))
    store.create(ALICE, W, d["draft_id"], aid, KEY)
    store.create(ALICE, W, d["draft_id"], aid, KEY)
    outcomes = [a["outcome"] for a in store.audit_log()]
    assert outcomes.count("APPROVED") == 1 and "REJECTED_APPROVAL_INVALID" in outcomes
    assert outcomes.count("CREATED") == 1 and outcomes.count("IDEMPOTENT_REPLAY") == 1


def test_cli_refuses_without_terminal(tmp_path, monkeypatch, capsys):
    import io
    from devops_core import approval_cli
    path = tmp_path / "cli.sqlite"
    s = WorkItemStore(path)
    d = draft(s)
    s.close()
    monkeypatch.setattr("sys.stdin", io.StringIO("yes\n"))
    assert approval_cli.main(["--db", str(path), "approve", d["draft_id"], "--requester", ALICE]) == 3
    s = WorkItemStore(path)
    assert s.db.execute("SELECT COUNT(*) FROM approvals").fetchone()[0] == 0
    s.close()


def test_prepare_validates_inputs(store):
    for bad in (dict(title="x"), dict(service="prod-db"), dict(severity="critical"), dict(evidence=["x" * 301]),
                dict(evidence="not a list"), dict(description="d" * 4001)):
        assert code_of(lambda: draft(store, **bad)) == "INVALID_ARGUMENT"


def test_reads(store):
    assert store.get("WI-1001")["state"] == "active"
    assert code_of(lambda: store.get("WI-9999")) == "NOT_FOUND"
    assert code_of(lambda: store.get("1001; DROP TABLE work_items")) == "INVALID_ARGUMENT"
    assert [i["id"] for i in store.list(service="orders-api")["items"]] == ["WI-1001", "WI-1002"]
    assert code_of(lambda: store.list(limit=0)) == "INVALID_ARGUMENT"
