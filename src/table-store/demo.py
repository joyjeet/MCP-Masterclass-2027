"""Episode 10 live demo against REAL Azure Table Storage (Microsoft Entra auth; the account has shared keys disabled).

    TABLE_ENDPOINT=https://<account>.table.core.windows.net TABLE_NAME=workitems uv run python demo.py

Each scenario prints what happened. Keys get a per-run nonce so the demo can be run again without colliding.
"""
from __future__ import annotations

import json
import os
import secrets
import sys
import threading

from azure.identity import AzureCliCredential

from workitem_store.backend import AzureTables, NotSupported, Op, PreconditionFailed
from workitem_store.store import PK, StoreError, create_work_item, drain_outbox, init_counter, issue_approval

PAYLOAD = {"title": "Orders API: connection pool exhausted", "service": "orders-api", "severity": "sev2",
           "description": "Pool at 100/100 with 412 waiting (synthetic incident).", "source_draft_id": "DRAFT-0001"}
REQUESTER, APPROVER = "entra:requester0001", "entra:approver000001"   # fictional, pseudonymous actors


def main() -> int:
    t = AzureTables(os.environ["TABLE_ENDPOINT"], os.environ.get("TABLE_NAME", "workitems"), AzureCliCredential())
    run = secrets.token_hex(3)
    out = {"run": run, "partition": PK, "scenarios": {}}
    s = out["scenarios"]
    init_counter(t)

    issue_approval(t, f"APR-{run}-1", PAYLOAD, APPROVER)
    s["1_create"] = create_work_item(t, REQUESTER, PAYLOAD, f"APR-{run}-1", f"idem-{run}-0000000001")
    s["2_retry_same_key"] = create_work_item(t, REQUESTER, PAYLOAD, f"APR-{run}-1", f"idem-{run}-0000000001")
    try:
        create_work_item(t, REQUESTER, {**PAYLOAD, "severity": "sev1"}, f"APR-{run}-1", f"idem-{run}-0000000001")
    except StoreError as e:
        s["3_same_key_other_payload"] = e.to_dict()

    issue_approval(t, f"APR-{run}-2", PAYLOAD, APPROVER)
    results, barrier = [], threading.Barrier(2)
    orig = t.transact
    t.transact = lambda ops: (barrier.wait(timeout=30), orig(ops))[1] if len(ops) == 5 else orig(ops)

    def writer(key):
        try:
            results.append(create_work_item(t, REQUESTER, PAYLOAD, f"APR-{run}-2", key))
        except StoreError as e:
            results.append(e.to_dict())
    ths = [threading.Thread(target=writer, args=(f"idem-{run}-concurrent-{i}",)) for i in (1, 2)]
    [x.start() for x in ths]; [x.join() for x in ths]
    t.transact = orig
    s["4_two_writers_one_approval"] = sorted(results, key=lambda r: "error" in r)

    rk = f"DEMO|{run}"
    t.transact([Op("create", {"PartitionKey": PK, "RowKey": rk, "v": 1})])
    _, etag = t.get(PK, rk)
    t.transact([Op("replace", {"PartitionKey": PK, "RowKey": rk, "v": 2}, etag)])
    try:
        t.transact([Op("create", {"PartitionKey": PK, "RowKey": rk + "|side"}),
                    Op("replace", {"PartitionKey": PK, "RowKey": rk, "v": 3}, etag)])
        s["5_stale_etag"] = "UNEXPECTED: committed"
    except PreconditionFailed as e:
        s["5_stale_etag"] = {"result": "412 PreconditionFailed", "detail": str(e),
                             "side_row_written": t.get(PK, rk + "|side") is not None, "v_now": t.get(PK, rk)[0]["v"]}
    try:
        t.transact([Op("create", {"PartitionKey": PK, "RowKey": f"X|{run}"}),
                    Op("create", {"PartitionKey": "another-project", "RowKey": f"X|{run}"})])
        s["6_cross_partition"] = "UNEXPECTED: committed"
    except NotSupported as e:
        s["6_cross_partition"] = {"result": "refused", "detail": str(e)[:240],
                                  "first_row_written": t.get(PK, f"X|{run}") is not None}

    s["7_outbox_drained"] = drain_outbox(t, lambda i, ev, body: print(f"publish {ev} {body}", file=sys.stderr))
    json.dump(out, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
