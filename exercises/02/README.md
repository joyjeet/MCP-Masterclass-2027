# Exercise 02: compare protocol eras with your own client

**Goal:** prove with real connections that a server can expose different capabilities in different protocol eras.

1. Start from tag `ep02-end`. Install the pinned tools: `scripts/setup/install_node24.sh`, then `cd scripts/inspector && npm ci`.
2. Write `era_diff.py` that connects to the reference server (`node scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js stdio`)
   twice with the official Python SDK, once with `mode="legacy"` and once with `mode="2026-07-28"`.
3. Print the negotiated revision for each, plus the tool names that exist in only one era.
4. Write one pytest test that asserts both connections succeed and records the difference.

Hints: `Client(StdioServerParameters(command="node", args=[...]), mode=...)`, `c.protocol_version`, `await c.list_tools()`.
Start the reference server with a minimal environment: it has a `get-env` tool, and you never want it to see your secrets.
Solution: `solutions/02/` (tested).
