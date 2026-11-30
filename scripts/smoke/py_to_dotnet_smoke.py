"""Python SDK client -> C# SDK server over stdio: negotiated version per connect mode."""
import asyncio, json, pathlib
from mcp import Client, StdioServerParameters
DLL = pathlib.Path(__file__).parent / "dotnet/SmokeServer/bin/Release/net10.0/SmokeServer.dll"
async def run(mode):
    p = StdioServerParameters(command="dotnet", args=[str(DLL)])
    async with Client(p, mode=mode) as c:
        r = await c.call_tool("add", {"a": 2, "b": 3})
        return {"mode": mode, "negotiated": c.protocol_version, "server": getattr(c.server_info, "name", None),
                "tools": [t.name for t in (await c.list_tools()).tools],
                "text": [getattr(b, "text", None) for b in r.content], "structured": r.structured_content}
async def main():
    out = []
    for m in ("auto", "legacy", "2026-07-28"):
        try: out.append(await asyncio.wait_for(run(m), 60))
        except BaseException as e: out.append({"mode": m, "error": f"{type(e).__name__}: {e}"[:300]})
    print(json.dumps(out, indent=2))
asyncio.run(main())
