"""Connect with the official Python SDK in each mode and print the negotiated protocol revision (real connections)."""
import asyncio
import json
import sys

from mcp import Client, StdioServerParameters


async def one(target, mode):
    try:
        async with Client(target, mode=mode) as c:
            tools = [t.name for t in (await c.list_tools()).tools]
            return {"mode": mode, "negotiated": c.protocol_version, "tools": len(tools)}
    except Exception as e:  # noqa: BLE001 - the failure IS the demonstration
        while isinstance(e, BaseExceptionGroup) and e.exceptions:  # show the real cause, not the TaskGroup wrapper
            e = e.exceptions[0]
        lines = [ln for ln in f"{type(e).__name__}: {e}".splitlines() if ln.strip()]
        return {"mode": mode, "error": " | ".join(lines[:4])[:400]}


async def main():
    name = sys.argv[1]
    if name == "url":
        target = sys.argv[2]
    elif sys.argv[2].endswith(".js"):  # a Node server script
        target = StdioServerParameters(command="node", args=sys.argv[2:])
    else:  # python module args, e.g. -m devops_server.server
        target = StdioServerParameters(command=sys.executable, args=sys.argv[2:])
    for mode in ("auto", "legacy", "2026-07-28"):
        print(json.dumps(await one(target, mode)))

asyncio.run(main())
