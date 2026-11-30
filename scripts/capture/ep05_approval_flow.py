"""Episode 5 demonstration: the approval boundary end to end (real C# server, real SQLite, real Python approval CLI).

Steps printed as a transcript:
 1. the assistant (here: this script acting as the MCP client) prepares a draft on the C# server;
 2. it tries to create the work item with an invented approval id -> APPROVAL_INVALID;
 3. a piped "yes" to the approval CLI is refused (no interactive terminal) -> nothing approved;
 4. the reviewer approves. In this automated capture the approval is issued by calling the CLI's library function
    issue_approval(), labelled HARNESS-AS-REVIEWER. In the video the reviewer runs the CLI interactively (owner recording item);
 5. create with the real approval -> created=true;
 6. identical retry (lost response) -> created=false, same id; reuse of the key for another payload -> IDEMPOTENCY_CONFLICT.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from mcp import Client, StdioServerParameters

from devops_core import contracts
from devops_core.approval_cli import issue_approval
from devops_core.workitems import WorkItemStore

REPO = Path(__file__).resolve().parents[2]
DLL = REPO / "src/dotnet-server/DevOpsMcp.Server/bin/Debug/net10.0/DevOpsMcp.Server.dll"
DB = Path(tempfile.mkdtemp()) / "ep05-demo.sqlite"
ACTOR = "user:alice"
ENV = {**os.environ, "DEVOPS_REPO_ROOT": str(REPO), "DEVOPS_DB": str(DB), "DEVOPS_MCP_ACTOR": ACTOR,
       "DEVOPS_MCP_SCOPES": "diagnostics.read workitems.read workitems.write"}


def show(step, obj):
    print(f"--- {step}")
    print(json.dumps(obj, indent=1))


async def call(c, name, args):
    return contracts.parse_tool_result(name, await c.call_tool(name, args))


async def main():
    async with Client(StdioServerParameters(command="dotnet", args=[str(DLL)], env=ENV)) as c:
        prep = await call(c, "prepare_work_item", {
            "title": "Orders API DB pool exhaustion (synthetic incident)",
            "description": "db-connection-pool 100/100, 412 waiting; payments p95 2,840 ms since CHG-2207",
            "service": "orders-api", "severity": "sev2", "evidence": ["DB_POOL_TIMEOUT x120 in 60 min"]})
        show("1 prepare_work_item (C# server)", prep)
        d = prep["data"]
        show("2 create_work_item with an invented approval id", await call(c, "create_work_item", {
            "draft_id": d["draft_id"], "approval_id": "auto-approved", "idempotency_key": "ep05-demo-key-000001"}))
        p = subprocess.run([sys.executable, "-m", "devops_core.approval_cli", "--db", str(DB), "approve", d["draft_id"],
                            "--requester", ACTOR], input="yes\n", capture_output=True, text=True)
        show("3 piped 'yes' to the approval CLI", {"exit_status": p.returncode, "stderr": p.stderr.strip()})
        store = WorkItemStore(DB)
        appr = issue_approval(store, d["draft_id"], ACTOR, "human:reviewer (HARNESS-AS-REVIEWER)")
        store.close()
        show("4 approval issued (library call standing in for the interactive CLI)", appr)
        args = {"draft_id": d["draft_id"], "approval_id": appr["approval_id"], "idempotency_key": "ep05-demo-key-000001"}
        show("5 create_work_item with the human approval", await call(c, "create_work_item", args))
        show("6a identical retry after a lost response", await call(c, "create_work_item", args))
        prep2 = (await call(c, "prepare_work_item", {"title": "A different proposal", "description": "", "service": "orders-api",
                                                     "severity": "sev4"}))["data"]
        show("6b same idempotency key, different payload", await call(c, "create_work_item", {
            "draft_id": prep2["draft_id"], "approval_id": appr["approval_id"], "idempotency_key": "ep05-demo-key-000001"}))
    store = WorkItemStore(DB)
    show("audit trail (actor, outcome)", [[a["actor"], a["outcome"]] for a in store.audit_log()])
    store.close()

asyncio.run(main())
