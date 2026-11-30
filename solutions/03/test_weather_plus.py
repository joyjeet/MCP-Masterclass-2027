import asyncio
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

HERE = Path(__file__).parent
SERVER_DIR = HERE.parents[1] / "src" / "python-server"


def params():
    return StdioServerParameters(command=sys.executable, args=[str(HERE / "weather_plus.py")], cwd=str(SERVER_DIR),
                                 env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})


async def run():
    async with Client(params()) as c:
        tool = next(t for t in (await c.list_tools()).tools if t.name == "get_alert_count")
        ok = await c.call_tool("get_alert_count", {"state": "WA"})
        bad = await c.call_tool("get_alert_count", {"state": "washington"})
        return tool, ok, bad


def test_structured_tool():
    tool, ok, bad = asyncio.run(run())
    assert tool.output_schema and set(tool.output_schema["required"]) == {"state", "count"}
    assert ok.structured_content == {"state": "WA", "count": 1}
    assert bad.is_error
