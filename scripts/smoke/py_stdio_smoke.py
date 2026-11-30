"""Run the smoke server over stdio in each connect mode and record the negotiated version."""
import asyncio, json, sys, pathlib
from mcp import Client, StdioServerParameters
HERE = pathlib.Path(__file__).parent
async def run(mode):
    p = StdioServerParameters(command=sys.executable, args=[str(HERE / "py_stdio_server.py")])
    async with Client(p, mode=mode) as c:
        tools = [t.name for t in (await c.list_tools()).tools]
        r = await c.call_tool("add", {"a": 2, "b": 3})
        return {"mode": mode, "negotiated": c.protocol_version, "server": getattr(c.server_info, "name", None), "tools": tools, "structured": r.structured_content}
async def main():
    out = []
    for m in ("auto", "legacy", "2026-07-28"):
        try: out.append(await run(m))
        except Exception as e: out.append({"mode": m, "error": f"{type(e).__name__}: {e}"[:300]})
    print(json.dumps(out, indent=2))
asyncio.run(main())
