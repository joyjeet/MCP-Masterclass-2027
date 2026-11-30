"""Sandbox work items with human approval and idempotency (SQLite; schema contracts/workitems-schema.v1.sql).

Order of checks in create_work_item (prompt §34, fixes the earlier retry-ordering issue):
 1. caller is authenticated (actor given by the host, never by the model) and holds workitems.write;
 2. inside ONE write transaction (BEGIN IMMEDIATE serialises concurrent duplicates):
    a. idempotency record for the key exists?
       - same actor + same operation/target + same payload hash  -> return the ORIGINAL result (created=false).
         The approval is not re-checked: it was consumed by the original call, so a lost-response retry still works;
       - anything different                                      -> IDEMPOTENCY_CONFLICT (nothing written);
    b. otherwise validate the approval: exists, issued for this draft, operation, target and payload hash, for THIS actor,
       not expired, not used;
    c. consume approval + insert work item + insert idempotency record + insert audit row, then COMMIT (all or nothing).
Approvals are created only by approval_cli.issue_approval (a separate human-run process); no MCP tool can create one,
and a model-supplied field such as approved=true is never read.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from .canonical import OPERATION, TARGET, binding_hash, canonical_json
from .data import SERVICES
from .errors import ToolFailure

SCHEMA = Path(os.environ.get("DEVOPS_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts") / "workitems-schema.v1.sql"  # env: packaged hosts (Azure Functions)
SEVERITIES = ("sev1", "sev2", "sev3", "sev4")
STATES = ("proposed", "active", "resolved", "closed")
WI_ID = re.compile(r"^WI-[0-9]{4,8}$")
IDEM = re.compile(r"^[A-Za-z0-9-]{16,64}$")
DRAFT_TTL = timedelta(minutes=30)
APPROVAL_TTL = timedelta(minutes=15)
SEED = [
    ("WI-1001", "Orders API: add alert on DB pool saturation", "orders-api", "sev3", "active",
     "Alert when db-connection-pool usage > 90% for 5 minutes."),
    ("WI-1002", "Orders API: release DB connection before calling payments", "orders-api", "sev3", "proposed",
     "Design debt: a connection is held for the full payments call."),
    ("WI-1003", "Inventory API: upgrade client library", "inventory-api", "sev4", "resolved", "Routine upgrade."),
]


def _now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _iso(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def schema_sql() -> str:
    return SCHEMA.read_text(encoding="utf-8")


class WorkItemStore:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self.db = sqlite3.connect(self.path, timeout=10, isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA busy_timeout = 10000")
        self.db.executescript(schema_sql())
        if self.db.execute("SELECT COUNT(*) FROM schema_info").fetchone()[0] == 0:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("INSERT INTO schema_info(version) VALUES (1)")
            for wid, title, svc, sev, state, desc in SEED:
                self.db.execute("INSERT INTO work_items VALUES (?,?,?,?,?,?,?,?,?)",
                                (wid, title, svc, sev, state, desc, "2027-01-05T10:00:00Z", "seed", "seed"))
            self.db.execute("COMMIT")

    def close(self) -> None:
        self.db.close()

    # ---------- reads ----------
    @staticmethod
    def _item(row: sqlite3.Row) -> dict:
        return {k: row[k] for k in ("id", "title", "service", "severity", "state", "created_at", "created_by", "source")}

    def get(self, wid: object) -> dict:
        if not isinstance(wid, str) or not WI_ID.fullmatch(wid):
            raise ToolFailure("INVALID_ARGUMENT", "id must match ^WI-[0-9]{4,8}$")
        row = self.db.execute("SELECT * FROM work_items WHERE id=?", (wid,)).fetchone()
        if not row:
            raise ToolFailure("NOT_FOUND", f"work item {wid} not found")
        return self._item(row)

    def list(self, state: str | None = None, service: str | None = None, limit: int = 20) -> dict:
        if state is not None and state not in STATES:
            raise ToolFailure("INVALID_ARGUMENT", f"state must be one of {', '.join(STATES)}")
        if service is not None and service not in SERVICES:
            raise ToolFailure("INVALID_ARGUMENT", f"service must be one of {', '.join(SERVICES)}")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ToolFailure("INVALID_ARGUMENT", "limit must be an integer between 1 and 50")
        q, args = "SELECT * FROM work_items WHERE 1=1", []
        if state:
            q, args = q + " AND state=?", args + [state]
        if service:
            q, args = q + " AND service=?", args + [service]
        rows = self.db.execute(q + " ORDER BY id LIMIT ?", (*args, limit)).fetchall()
        return {"items": [self._item(r) for r in rows]}

    # ---------- prepare (no work item is created) ----------
    @staticmethod
    def validate_payload(title, description, service, severity, evidence=None) -> dict:
        if not isinstance(title, str) or not 5 <= len(title) <= 120:
            raise ToolFailure("INVALID_ARGUMENT", "title must be 5-120 characters")
        if not isinstance(description, str) or len(description) > 4000:
            raise ToolFailure("INVALID_ARGUMENT", "description must be a string of at most 4000 characters")
        if service not in SERVICES:
            raise ToolFailure("INVALID_ARGUMENT", f"service must be one of {', '.join(SERVICES)}")
        if severity not in SEVERITIES:
            raise ToolFailure("INVALID_ARGUMENT", f"severity must be one of {', '.join(SEVERITIES)}")
        evidence = [] if evidence is None else evidence
        if not isinstance(evidence, list) or len(evidence) > 10 or any(not isinstance(e, str) or len(e) > 300 for e in evidence):
            raise ToolFailure("INVALID_ARGUMENT", "evidence must be at most 10 strings of at most 300 characters")
        return {"title": title, "description": description, "service": service, "severity": severity, "evidence": evidence}

    def prepare(self, actor: str, title, description, service, severity, evidence=None, now: datetime | None = None) -> dict:
        payload = self.validate_payload(title, description, service, severity, evidence)
        now = now or _now()
        draft_id = "DRAFT-" + uuid.uuid4().hex[:12]
        sha = binding_hash(payload)
        expires = _iso(now + DRAFT_TTL)
        self.db.execute("INSERT INTO drafts VALUES (?,?,?,?,?,?)",
                        (draft_id, actor, canonical_json(payload), sha, _iso(now), expires))
        return {"draft_id": draft_id, "payload_sha256": sha, "expires_at": expires,
                "next_step": "A human must approve this draft out-of-band before create_work_item will accept it."}

    def draft(self, draft_id: str) -> sqlite3.Row:
        row = self.db.execute("SELECT * FROM drafts WHERE draft_id=?", (draft_id,)).fetchone()
        if not row:
            raise ToolFailure("NOT_FOUND", f"draft {draft_id} not found")
        return row

    # ---------- create (the only write) ----------
    def create(self, actor: str, scopes: set[str], draft_id: object, approval_id: object, idempotency_key: object,
               now: datetime | None = None) -> dict:
        if not actor:
            raise ToolFailure("FORBIDDEN", "caller is not authenticated")
        if "workitems.write" not in scopes:
            self._audit_outside_tx(actor, "create_work_item", "DENIED_SCOPE", {"draft_id": str(draft_id)})
            raise ToolFailure("FORBIDDEN", "caller lacks the workitems.write permission")
        if not isinstance(idempotency_key, str) or not IDEM.fullmatch(idempotency_key):
            raise ToolFailure("INVALID_ARGUMENT", "idempotency_key must match ^[A-Za-z0-9-]{16,64}$")
        if not isinstance(draft_id, str) or not isinstance(approval_id, str) or not approval_id:
            raise ToolFailure("APPROVAL_REQUIRED", "draft_id and a human-issued approval_id are required")
        now = now or _now()
        db = self.db
        db.execute("BEGIN IMMEDIATE")
        try:
            draft = db.execute("SELECT * FROM drafts WHERE draft_id=?", (draft_id,)).fetchone()
            if not draft:
                raise ToolFailure("NOT_FOUND", f"draft {draft_id} not found")
            payload = json.loads(draft["payload_json"])
            sha = binding_hash(payload)  # recomputed from the stored draft, never taken from the caller
            op = db.execute("SELECT * FROM operations WHERE idempotency_key=?", (idempotency_key,)).fetchone()
            if op:
                if op["actor"] == actor and op["operation"] == OPERATION and op["target"] == TARGET and op["payload_sha256"] == sha:
                    item = self._item(db.execute("SELECT * FROM work_items WHERE id=?", (op["work_item_id"],)).fetchone())
                    self._audit(actor, "create_work_item", "IDEMPOTENT_REPLAY", {"idempotency_key": idempotency_key,
                                                                               "work_item_id": item["id"]}, now)
                    db.execute("COMMIT")
                    return {"work_item": item, "created": False, "audit_id": op["audit_id"]}
                raise ToolFailure("IDEMPOTENCY_CONFLICT", "idempotency_key was already used with a different caller or payload")
            appr = db.execute("SELECT * FROM approvals WHERE approval_id=?", (approval_id,)).fetchone()
            problem = None
            if not appr:
                problem = "approval not found (approvals are issued only by the human approval CLI)"
            elif appr["draft_id"] != draft_id or appr["operation"] != OPERATION or appr["target"] != TARGET:
                problem = "approval was issued for a different operation or draft"
            elif appr["payload_sha256"] != sha or draft["payload_sha256"] != sha:
                problem = "payload changed after approval"
            elif appr["requester"] != actor:
                problem = "approval was issued for a different requester"
            elif appr["used_at"]:
                problem = "approval was already used"
            elif _parse(appr["expires_at"]) <= now:
                problem = "approval expired"
            if problem:
                raise ToolFailure("APPROVAL_INVALID", problem)
            last = db.execute("SELECT MAX(CAST(SUBSTR(id,4) AS INTEGER)) FROM work_items").fetchone()[0] or 1000
            wid = f"WI-{last + 1}"
            audit_id = "AUD-" + uuid.uuid4().hex[:12]
            db.execute("UPDATE approvals SET used_at=?, used_by_operation=? WHERE approval_id=? AND used_at IS NULL",
                       (_iso(now), idempotency_key, approval_id))
            if db.execute("SELECT changes()").fetchone()[0] != 1:
                raise ToolFailure("APPROVAL_INVALID", "approval was already used")
            db.execute("INSERT INTO work_items VALUES (?,?,?,?,?,?,?,?,?)",
                       (wid, payload["title"], payload["service"], payload["severity"], "proposed",
                        payload["description"], _iso(now), actor, "agent-approved"))
            db.execute("INSERT INTO operations VALUES (?,?,?,?,?,?,?,?)",
                       (idempotency_key, actor, OPERATION, TARGET, sha, wid, audit_id, _iso(now)))
            self._audit(actor, "create_work_item", "CREATED", {"work_item_id": wid, "approval_id": approval_id,
                                                               "approved_by": appr["approved_by"], "payload_sha256": sha},
                        now, audit_id)
            db.execute("COMMIT")
            return {"work_item": self.get(wid), "created": True, "audit_id": audit_id}
        except ToolFailure as e:
            db.execute("ROLLBACK")
            self._audit_outside_tx(actor, "create_work_item", f"REJECTED_{e.code}", {"reason": e.message})
            raise
        except BaseException:
            db.execute("ROLLBACK")
            raise

    # ---------- audit ----------
    def _audit(self, actor, action, outcome, detail, now=None, audit_id=None) -> str:
        audit_id = audit_id or "AUD-" + uuid.uuid4().hex[:12]
        self.db.execute("INSERT INTO audit VALUES (?,?,?,?,?,?)",
                        (audit_id, _iso(now or _now()), actor, action, outcome, json.dumps(detail, sort_keys=True)))
        return audit_id

    def _audit_outside_tx(self, actor, action, outcome, detail) -> None:
        self.db.execute("BEGIN IMMEDIATE")
        self._audit(actor, action, outcome, detail)
        self.db.execute("COMMIT")

    def audit_log(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM audit ORDER BY at, audit_id")]
