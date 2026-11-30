"""Episode 2: the same server, the same era, two clients. Does the tool list depend on what the CLIENT declares?

    uv run --project src/python-client python scripts/capture/roots_gating.py

Connects to the reference server twice in legacy mode: once declaring no client capabilities, once declaring `roots`.
Minimal environment: the reference server's get-env tool must never see your real environment.
"""
import asyncio
import json
import os
import shutil
from pathlib import Path

from mcp import Client, StdioServerParameters
from mcp_types import ListRootsResult

SERVER = Path(__file__).resolve().parents[2] / "scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js"


async def no_roots_yet(ctx):
    return ListRootsResult(roots=[])


async def run(callback):
    node = shutil.which("node") or "node"
    env = {"PATH": os.path.dirname(node) or os.defpath, "HOME": os.path.expanduser("~") if os.name == "nt" else "/tmp"}
    if os.name == "nt":
        env["SystemRoot"] = os.environ.get("SystemRoot", r"C:\Windows")
    params = StdioServerParameters(command=node, args=[str(SERVER), "stdio"], env=env)
    async with Client(params, mode="legacy", list_roots_callback=callback) as c:
        names = sorted(t.name for t in (await c.list_tools()).tools)
    return {"client_declares_roots": callback is not None, "negotiated": "legacy", "tools": len(names),
            "has_get_roots_list": "get-roots-list" in names}


async def main():
    for cb in (None, no_roots_yet):
        print(json.dumps(await run(cb)))


if __name__ == "__main__":
    asyncio.run(main())
