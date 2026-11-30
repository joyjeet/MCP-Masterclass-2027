"""Smoke server: one tool, logs to stderr only (stdout carries protocol messages)."""
import logging, sys
from mcp.server import MCPServer
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
mcp = MCPServer("smoke")

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    logging.getLogger("smoke").info("add(%s, %s)", a, b)
    return a + b

if __name__ == "__main__":
    mcp.run(transport="stdio")
