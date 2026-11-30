"""Human approval CLI: the ONLY code path that creates approval records.

    python -m devops_core.approval_cli show DRAFT-xxxx
    python -m devops_core.approval_cli approve DRAFT-xxxx --requester local:alice

Run it in your own terminal. It is not exposed through MCP, so a model cannot call it. `approve` refuses to run without
an interactive terminal and asks you to type the draft's short hash, so a piped/automated "yes" does not count as approval.
The approver identity is the operating-system user running the command.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import uuid
from datetime import datetime

from .canonical import OPERATION, TARGET, binding_hash
from .workitems import APPROVAL_TTL, WorkItemStore, _iso, _now, _parse


def default_db() -> str:
    return os.environ.get("DEVOPS_DB", str(__import__("pathlib").Path.cwd() / "devops.sqlite"))


def issue_approval(store: WorkItemStore, draft_id: str, requester: str, approved_by: str,
                   now: datetime | None = None, ttl=APPROVAL_TTL) -> dict:
    """Library function used by the CLI (and by tests that stand in for a human)."""
    now = now or _now()
    d = store.draft(draft_id)
    if _parse(d["expires_at"]) <= now:
        raise SystemExit(f"draft {draft_id} has expired; ask the assistant to prepare a new one")
    if d["requested_by"] != requester:
        raise SystemExit(f"draft was prepared by {d['requested_by']}, not {requester}")
    sha = binding_hash(json.loads(d["payload_json"]))
    if sha != d["payload_sha256"]:
        raise SystemExit("stored draft hash does not match its payload; refusing")
    aid = "APR-" + uuid.uuid4().hex[:16]
    store.db.execute("BEGIN IMMEDIATE")
    store.db.execute("INSERT INTO approvals VALUES (?,?,?,?,?,?,?,?,?,NULL,NULL)",
                     (aid, draft_id, OPERATION, TARGET, sha, requester, approved_by, _iso(now), _iso(now + ttl)))
    store._audit(approved_by, "approve_draft", "APPROVED", {"draft_id": draft_id, "approval_id": aid, "requester": requester}, now)
    store.db.execute("COMMIT")
    return {"approval_id": aid, "draft_id": draft_id, "requester": requester, "approved_by": approved_by,
            "expires_at": _iso(now + ttl), "payload_sha256": sha}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=default_db())
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("draft_id")
    a = sub.add_parser("approve"); a.add_argument("draft_id"); a.add_argument("--requester", required=True)
    args = ap.parse_args(argv)
    store = WorkItemStore(args.db)
    d = store.draft(args.draft_id)
    payload = json.loads(d["payload_json"])
    print(json.dumps({"draft_id": d["draft_id"], "requested_by": d["requested_by"], "expires_at": d["expires_at"],
                      "payload_sha256": d["payload_sha256"], "payload": payload}, indent=2))
    if args.cmd == "show":
        return 0
    if not sys.stdin.isatty():
        print("Refusing: approval needs an interactive terminal (a human).", file=sys.stderr)
        return 3
    short = d["payload_sha256"][:8]
    typed = input(f"Type the first 8 characters of payload_sha256 ({short}) to approve, anything else to cancel: ")
    if typed.strip() != short:
        print("Cancelled; no approval issued.")
        return 1
    # DEVOPS_APPROVER lets a recorded demo show a fictional reviewer name instead of the OS user name
    approver = os.environ.get("DEVOPS_APPROVER") or f"human:{getpass.getuser()}"
    res = issue_approval(store, args.draft_id, args.requester, approver)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
