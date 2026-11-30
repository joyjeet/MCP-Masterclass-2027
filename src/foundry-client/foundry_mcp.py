"""Episode 8: a GPT-5-nano deployment in Microsoft Foundry calls the course's remote MCP server through the Responses API.

    uv run python foundry_mcp.py "Is orders-api healthy?" --allow get_application_health,get_error_summary

Who decides what:
- the MODEL proposes tool calls; the Responses API turns each one into an `mcp_approval_request` (require_approval="always");
- a HUMAN decides: either interactively (y/N per call) or in advance with --allow (an explicit list typed by the person who
  runs the command). Model output is never treated as an approval, whatever it says;
- the MCP SERVER still authenticates the caller (Episode 7): this client sends a short-lived Entra token for the course API,
  scoped to that API only, in the tool's `headers`. The token is never printed or logged.
Auth to Foundry is Microsoft Entra ID (the resource has local keys disabled). No API keys anywhere.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import httpx
from azure.identity import AzureCliCredential

FOUNDRY_SCOPE = "https://ai.azure.com/.default"
MAX_ROUNDS = 6           # hard stop: a model that keeps asking for tools cannot loop forever


def mcp_tool(server_url: str, token: str) -> dict:
    return {"type": "mcp", "server_label": "contoso_devops", "server_url": server_url,
            "headers": {"Authorization": f"Bearer {token}"}, "require_approval": "always"}


def approval_requests(response: dict) -> list[dict]:
    return [o for o in response.get("output", []) if o.get("type") == "mcp_approval_request"]


def decide(request: dict, allow: set[str], ask=None) -> bool:
    """A human decision. `allow` is the explicit list typed by the operator; `ask` prompts interactively.
    Arguments are parsed as data and shown; nothing in them (or in model text) can turn a call into an approved one."""
    name = request.get("name", "")
    if name in allow:
        return True
    if ask is not None:
        return ask(name, request.get("arguments"))
    return False


def approval_items(response: dict, allow: set[str], ask=None) -> tuple[list[dict], list[dict]]:
    items, log = [], []
    for r in approval_requests(response):
        ok = decide(r, allow, ask)
        items.append({"type": "mcp_approval_response", "approve": ok, "approval_request_id": r["id"]})
        log.append({"tool": r.get("name"), "arguments": r.get("arguments"), "approved": ok})
    return items, log


def output_text(response: dict) -> str:
    parts = []
    for o in response.get("output", []):
        if o.get("type") == "message":
            parts += [c.get("text", "") for c in o.get("content", []) if c.get("type") == "output_text"]
    return "\n".join(parts).strip()


def tool_calls(response: dict) -> list[dict]:
    return [{"tool": o.get("name"), "error": o.get("error"), "output": (o.get("output") or "")[:300]}
            for o in response.get("output", []) if o.get("type") == "mcp_call"]


def check_scope(api_scope: str) -> str:
    # AzureCliCredential only accepts "<resource>/.default": it strips "/.default" and calls `az account get-access-token
    # --resource <rest>`. A delegated scope such as ".../user_impersonation" fails with AADSTS500011 (resource not found).
    if not api_scope.endswith("/.default"):
        raise SystemExit(f"MCP_API_SCOPE must end with /.default (for example api://<app id>/.default), got {api_scope!r}")
    return api_scope


def mcp_credential():
    """Episode 10 capstone: MCP_TOKEN_SOURCE=agent makes the TOOL calls as the course AGENT identity (certificate
    credential, app role DevOps.Requester), while you stay signed in as yourself for Foundry. Default: your own identity."""
    if os.environ.get("MCP_TOKEN_SOURCE", "user") == "agent":
        from azure.identity import CertificateCredential
        need = ("COURSE_AGENT_TENANT_ID", "COURSE_AGENT_CLIENT_ID", "COURSE_AGENT_CERT_PATH")
        missing = [k for k in need if not os.environ.get(k)]
        if missing:
            raise SystemExit(f"MCP_TOKEN_SOURCE=agent needs {', '.join(missing)}")
        return CertificateCredential(os.environ["COURSE_AGENT_TENANT_ID"], os.environ["COURSE_AGENT_CLIENT_ID"],
                                     certificate_path=os.environ["COURSE_AGENT_CERT_PATH"])
    return AzureCliCredential()


def run(question: str, endpoint: str, deployment: str, server_url: str, api_scope: str, allow: set[str], interactive: bool) -> dict:
    check_scope(api_scope)
    cred = AzureCliCredential()
    foundry = cred.get_token(FOUNDRY_SCOPE).token
    mcp_token = mcp_credential().get_token(api_scope).token
    http = httpx.Client(base_url=endpoint, timeout=120, headers={"Authorization": f"Bearer {foundry}"})
    ask = None
    if interactive:
        def ask(name, args):
            reply = input(f"Approve MCP call {name}({args})? [y/N] ")
            return reply.strip().lower() == "y"
    body = {"model": deployment, "input": question, "tools": [mcp_tool(server_url, mcp_token)],
            "reasoning": {"effort": "low"}}
    transcript = []
    resp = None
    for _ in range(MAX_ROUNDS):
        r = http.post("responses", json=body)
        if r.status_code >= 400:
            raise SystemExit(f"Responses API error {r.status_code}: {r.text[:400]}")
        resp = r.json()
        calls = tool_calls(resp)
        items, decisions = approval_items(resp, allow, ask)
        transcript.append({"response_id_suffix": resp.get("id", "")[-6:], "mcp_calls": calls, "approval_decisions": decisions})
        if not items:
            break
        body = {"model": deployment, "previous_response_id": resp["id"], "input": items,
                "tools": [mcp_tool(server_url, mcp_token)], "reasoning": {"effort": "low"}}
    else:
        transcript.append({"stopped": f"more than {MAX_ROUNDS} rounds of tool requests"})
    return {"question": question, "rounds": transcript, "answer": output_text(resp or {}),
            "usage": (resp or {}).get("usage", {}), "model": (resp or {}).get("model")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--allow", default="", help="comma-separated tool names YOU approve in advance; anything else is denied")
    ap.add_argument("--interactive", action="store_true", help="ask y/N for every tool call not in --allow")
    a = ap.parse_args(argv)
    env = {k: os.environ.get(k) for k in ("FOUNDRY_ENDPOINT", "FOUNDRY_DEPLOYMENT", "MCP_SERVER_URL", "MCP_API_SCOPE")}
    missing = [k for k, v in env.items() if not v]
    if missing:
        raise SystemExit(f"set {', '.join(missing)}")
    allow = {x.strip() for x in a.allow.split(",") if x.strip()}
    out = run(a.question, env["FOUNDRY_ENDPOINT"], env["FOUNDRY_DEPLOYMENT"], env["MCP_SERVER_URL"], env["MCP_API_SCOPE"],
              allow, a.interactive)
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
