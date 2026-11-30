"""Episode 10 capstone: live end-to-end checks of Foundry -> API Management -> Azure Functions -> MCP tools + Table Storage.

    uv run python capstone_e2e.py security        # S1-S8: authentication, permissions, spoofing, backend bypass
    uv run python capstone_e2e.py flow            # S9-S15: Foundry proposes, a human approves, Foundry creates, retries
    uv run python capstone_e2e.py ratelimit       # Episode 9: bounded requests against the REST-generated MCP server

Environment (ids and URLs, no secrets): APIM_GATEWAY, FUNC_HOST, API_APP_ID, TABLE_ENDPOINT, FOUNDRY_ENDPOINT,
FOUNDRY_DEPLOYMENT, COURSE_AGENT_TENANT_ID, COURSE_AGENT_CLIENT_ID, COURSE_AGENT_CERT_PATH; for ratelimit: APIM_KEY.
Identities: the AGENT (certificate credential, app role DevOps.Requester) makes tool calls; YOU (Azure CLI, app role
DevOps.Approver) approve. Every result records what was expected and what actually happened. Tokens are never printed.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import time
import uuid
from datetime import UTC, datetime

import httpx
from azure.identity import AzureCliCredential, CertificateCredential

from foundry_mcp import run as foundry_run
from mcp_http import McpHttp

E = os.environ.get


def env(*names):
    missing = [n for n in names if not E(n)]
    if missing:
        raise SystemExit(f"set {', '.join(missing)}")
    return [E(n) for n in names]


def scope():
    return f"api://{env('API_APP_ID')[0]}/.default"


def agent_token():
    t, c, p = env("COURSE_AGENT_TENANT_ID", "COURSE_AGENT_CLIENT_ID", "COURSE_AGENT_CERT_PATH")
    return CertificateCredential(t, c, certificate_path=p).get_token(scope()).token


def user_token(s=None):
    return AzureCliCredential().get_token(s or scope()).token


def bearer(tok):
    return {"Authorization": f"Bearer {tok}"}


def mcp_url():
    # devops-mcp-http: the governed HTTP proxy the course run used (the native MCP passthrough did not forward; see Episode 9)
    return env("APIM_GATEWAY")[0].rstrip("/") + "/" + E("APIM_MCP_PATH", "devops-mcp-http").strip("/") + "/mcp"


def backend_url():
    return f"https://{env('FUNC_HOST')[0]}/runtime/webhooks/mcp"


RESULTS: list[dict] = []


def check(sid: str, name: str, expected: str, actual, ok: bool):
    RESULTS.append({"id": sid, "check": name, "expected": expected, "actual": actual, "pass": bool(ok)})
    print(f"{sid} {'PASS' if ok else 'FAIL'} {name}: {json.dumps(actual)[:220]}", file=sys.stderr)


def identity_via_gateway(headers: dict) -> tuple[int, dict]:
    c = McpHttp(mcp_url(), headers)
    s, _ = c.open()
    if s >= 400:
        return s, {}
    return c.call("get_caller_identity", {})


def security():
    agent, me = agent_token(), user_token()
    s, _ = McpHttp(mcp_url()).open()
    check("S1", "no token at the gateway", "401", s, s == 401)
    s, _ = McpHttp(mcp_url(), bearer(user_token("https://management.azure.com/.default"))).open()
    check("S2", "token for another audience (Azure Resource Manager)", "401", s, s == 401)

    s, ident = identity_via_gateway(bearer(agent))
    real = (ident.get("data") or {})
    check("S3", "agent identity through the gateway", "roles [DevOps.Requester], source api-management-validated-token",
          {"http": s, "roles": real.get("roles"), "source": real.get("identity_source"), "actor": real.get("actor")},
          s == 200 and real.get("roles") == ["DevOps.Requester"] and real.get("identity_source") == "api-management-validated-token")

    forged_user = base64.b64encode(json.dumps({"oid": "00000000-0000-0000-0000-00000000beef", "tid": E("COURSE_AGENT_TENANT_ID"),
                                               "azp": "forged", "roles": "DevOps.Approver"}).encode()).decode()
    forged_principal = base64.b64encode(json.dumps({"auth_typ": "aad", "claims": [{"typ": "roles", "val": "DevOps.Approver"}]}).encode()).decode()
    s, ident2 = identity_via_gateway({**bearer(agent), "X-Course-User": forged_user, "X-MS-CLIENT-PRINCIPAL": forged_principal})
    d2 = ident2.get("data") or {}
    check("S4", "forged X-Course-User + X-MS-CLIENT-PRINCIPAL with a valid agent token", "the REAL agent identity; forged role ignored",
          {"http": s, "actor_same_as_S3": d2.get("actor") == real.get("actor"), "roles": d2.get("roles")},
          s == 200 and d2.get("actor") == real.get("actor") and d2.get("roles") == ["DevOps.Requester"])

    c = McpHttp(mcp_url(), bearer(agent)); c.open()
    s, tools = c.tools()
    s2, r = c.call("get_application_health", {"service": "orders-api"})
    check("S5", "authorized tool execution (agent, read-only tool)", "tools listed; get_application_health returns data",
          {"tools": tools, "is_error": r["is_error"], "service": (r["data"] or {}).get("service") if isinstance(r["data"], dict) else None},
          s == 200 and not r["is_error"] and "propose_work_item" in tools)

    c = McpHttp(mcp_url(), bearer(me)); c.open()
    s, r = c.call("propose_work_item", {"title": "Payments latency spike", "service": "payments-api", "severity": "sev2"})
    code = ((r["data"] or {}).get("error") or {}).get("code") if isinstance(r["data"], dict) else None
    check("S6", "insufficient permission: approver (no DevOps.Requester) proposes", "FORBIDDEN", code, r["is_error"] and code == "FORBIDDEN")

    gw = env("APIM_GATEWAY")[0].rstrip("/")
    s = httpx.post(f"{gw}/approvals/req-000000000000", headers=bearer(agent), timeout=60).status_code
    check("S7", "agent token on the human approval API", "401 (not the Azure CLI client, no DevOps.Approver role)", s, s == 401)

    host = env("FUNC_HOST")[0]
    out = {}
    out["mcp_no_token"] = McpHttp(backend_url()).open()[0]
    out["mcp_user_token"] = McpHttp(backend_url(), bearer(me)).open()[0]
    out["mcp_agent_token"] = McpHttp(backend_url(), bearer(agent)).open()[0]
    out["mcp_user_token_forged_user_header"] = McpHttp(backend_url(), {**bearer(me), "X-Course-User": forged_user}).open()[0]
    out["approvals_user_token"] = httpx.post(f"https://{host}/api/approvals/req-000000000000", headers=bearer(me), timeout=60).status_code
    out["rest_user_token"] = httpx.get(f"https://{host}/api/diag/health/orders-api", headers=bearer(me), timeout=60).status_code
    check("S8", "direct calls to the backend (bypassing API Management)", "every call refused (401/403)", out,
          all(v in (401, 403) for v in out.values()))


def _tool_output(fr: dict, tool: str) -> dict | None:
    for rnd in fr["rounds"]:
        for call in rnd.get("mcp_calls", []):
            if call.get("tool") == tool and call.get("output"):
                try:
                    return json.loads(call["output"])
                except ValueError:
                    # foundry_mcp.tool_calls() truncates outputs to 300 characters for display; read the fields we need
                    raw = call["output"]
                    found = {k: m.group(1) for k in ("request_id", "status", "work_item_id")
                             if (m := re.search(rf'"{k}":\s*"([^"]+)"', raw))}
                    if (m := re.search(r'"created":\s*(true|false)', raw)):
                        found["created"] = m.group(1) == "true"
                    return found or {"raw": raw[:300]}
    return None


def flow():
    fe, fd = env("FOUNDRY_ENDPOINT", "FOUNDRY_DEPLOYMENT")
    os.environ["MCP_TOKEN_SOURCE"] = "agent"
    url = mcp_url()
    q1 = ("Use the propose_work_item tool exactly once to propose a sandbox work item titled 'Payments latency spike' "
          "for service payments-api with severity sev2. Report the request_id it returns.")
    f1 = foundry_run(q1, fe, fd, url, scope(), {"propose_work_item"}, False)
    prop = _tool_output(f1, "propose_work_item") or {}
    rid = prop.get("request_id")
    check("S9", "Foundry -> API Management -> Functions: propose (agent identity)", "request_id, status approval_required",
          {"request_id": rid, "status": prop.get("status"), "tokens": f1["usage"].get("total_tokens")},
          bool(rid) and prop.get("status") == "approval_required")
    if not rid:
        return

    agent = agent_token()
    key = "e2e-" + uuid.uuid4().hex[:20]
    c = McpHttp(url, bearer(agent)); c.open()
    _, r = c.call("create_work_item", {"request_id": rid, "idempotency_key": key})
    code = ((r["data"] or {}).get("error") or {}).get("code") if isinstance(r["data"], dict) else None
    check("S10", "create before any approval", "APPROVAL_INVALID, nothing written", code, code == "APPROVAL_INVALID")

    gw = env("APIM_GATEWAY")[0].rstrip("/")
    ra = httpx.post(f"{gw}/approvals/{rid}", headers=bearer(user_token()), timeout=60)
    check("S11", "HUMAN approval through API Management (signed-in Azure CLI user with DevOps.Approver)", "200 approved",
          {"http": ra.status_code, "approved": (ra.json() if ra.content else {}).get("approved")}, ra.status_code == 200)

    q2 = (f"Use the create_work_item tool exactly once with request_id '{rid}' and idempotency_key '{key}'. "
          "Report the work_item_id and whether it was created.")
    f2 = foundry_run(q2, fe, fd, url, scope(), {"create_work_item"}, False)
    made = _tool_output(f2, "create_work_item") or {}
    wid = made.get("work_item_id")
    check("S12", "Foundry -> API Management -> Functions -> Table Storage: create the approved work item", "created: true",
          {"work_item_id": wid, "created": made.get("created"), "tokens": f2["usage"].get("total_tokens")},
          bool(wid) and made.get("created") is True)

    c = McpHttp(url, bearer(agent)); c.open()
    _, r2 = c.call("create_work_item", {"request_id": rid, "idempotency_key": key})
    d = r2["data"] if isinstance(r2["data"], dict) else {}
    check("S13", "idempotent retry (same key, e.g. after a lost response)", "same work item, created: false",
          {"work_item_id": d.get("work_item_id"), "created": d.get("created")}, d.get("work_item_id") == wid and d.get("created") is False)
    _, r3 = c.call("create_work_item", {"request_id": rid, "idempotency_key": key + "-again"})
    code = ((r3["data"] or {}).get("error") or {}).get("code") if isinstance(r3["data"], dict) else None
    check("S14", "duplicate write with a NEW key for the same approval", "APPROVAL_INVALID (approval consumed)", code,
          code == "APPROVAL_INVALID")

    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "table-store"))
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python-server"))
    from workitem_store.backend import AzureTables
    t = AzureTables(env("TABLE_ENDPOINT")[0], "workitems", AzureCliCredential())
    wi = t.get("contoso-orders", f"WI|{wid}") if wid else None
    appr = t.get("contoso-orders", f"APPROVAL|{rid}")
    idem = t.get("contoso-orders", f"IDEM|{key}")
    _, mine = identity_via_gateway(bearer(user_token()))
    _, theirs = identity_via_gateway(bearer(agent))
    me_actor = (mine.get("data") or {}).get("actor")
    agent_actor = (theirs.get("data") or {}).get("actor")
    row = (wi or [{}])[0]
    check("S15", "persisted state read DIRECTLY from Table Storage (not through the app)",
          "work item row exists; created_by = agent actor; approved_by = human actor; approval consumed; one idempotency row",
          {"work_item_row": bool(wi), "title": row.get("title"), "created_by_is_agent": row.get("created_by") == agent_actor,
           "approved_by_is_signed_in_user": row.get("approved_by") == me_actor,
           "approval_state": (appr or [{}])[0].get("state"), "idempotency_row": bool(idem),
           "created_by": row.get("created_by"), "approved_by": row.get("approved_by")},
          bool(wi) and row.get("created_by") == agent_actor and row.get("approved_by") == me_actor
          and (appr or [{}])[0].get("state") == "consumed" and bool(idem))


def ratelimit():
    """Bounded: exactly 9 HTTP requests (initialize, notifications/initialized, 7 x tools/list) in well under 60 s, against
    a limit of 5 per 60 s per subscription. Every request counts, including the notification."""
    gw, key = env("APIM_GATEWAY", "APIM_KEY")
    url = gw.rstrip("/") + "/diagnostics-mcp/mcp"
    c = McpHttp(url, {"Ocp-Apim-Subscription-Key": key})
    sent = []
    c._id += 1
    r = c.http.post(url, json={"jsonrpc": "2.0", "id": c._id, "method": "initialize",
                               "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                          "clientInfo": {"name": "mcp-course-e2e", "version": "1.0"}}})
    sent.append(("initialize", r.status_code))
    c.session = r.headers.get("mcp-session-id")
    sent.append(("notifications/initialized", c._post({"jsonrpc": "2.0", "method": "notifications/initialized"}).status_code))
    for _ in range(7):
        sent.append(("tools/list", c.rpc("tools/list")[0]))
    codes = [s for _, s in sent]
    ok = [s for s in codes if s < 400]
    check("R1", "9 MCP HTTP requests within 60 s against a 5-per-60-s limit", "exactly 5 accepted (2xx), the other 4 return 429",
          [f"{m}:{s}" for m, s in sent], len(ok) == 5 and codes[:5] == ok and all(s == 429 for s in codes[5:]))
    time.sleep(65)
    s = McpHttp(url, {"Ocp-Apim-Subscription-Key": key}).open()[0]
    check("R2", "after the 60 s window", "200 again", s, s == 200)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    {"security": security, "flow": flow, "ratelimit": ratelimit}[argv[0]]()
    out = {"phase": argv[0], "executed_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "passed": sum(r["pass"] for r in RESULTS), "total": len(RESULTS), "results": RESULTS}
    print(json.dumps(out, indent=1))
    return 0 if all(r["pass"] for r in RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
