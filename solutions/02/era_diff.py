"""Solution 02: which reference-server tools exist only in one protocol era? (real connections, local only)"""
import asyncio
import json
import os
import shutil
from pathlib import Path

from mcp import Client, StdioServerParameters

REPO = Path(__file__).resolve().parents[2]
SERVER = REPO / "scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js"
NODE = REPO / ".tools/node24/bin/node"


def params() -> StdioServerParameters:
    node = str(NODE) if NODE.exists() else (shutil.which("node") or "node")  # absolute path: the env below has no PATH
    # minimal environment: the reference server's get-env tool must never see your real environment
    env = {"PATH": os.path.dirname(node) or os.defpath, "HOME": os.path.expanduser("~") if os.name == "nt" else "/tmp"}
    if os.name == "nt":  # Windows processes need SystemRoot to start
        env["SystemRoot"] = os.environ.get("SystemRoot", r"C:\Windows")
    return StdioServerParameters(command=node, args=[str(SERVER), "stdio"], env=env)


async def tools_in(mode: str) -> tuple[str, set[str]]:
    async with Client(params(), mode=mode) as c:
        return c.protocol_version, {t.name for t in (await c.list_tools()).tools}


async def diff() -> dict:
    (lv, legacy), (mv, modern) = await tools_in("legacy"), await tools_in("2026-07-28")
    return {"legacy": {"negotiated": lv, "tools": len(legacy)}, "modern": {"negotiated": mv, "tools": len(modern)},
            "only_modern": sorted(modern - legacy), "only_legacy": sorted(legacy - modern)}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(diff()), indent=2))
