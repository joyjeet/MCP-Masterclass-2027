# Exercise 03: your first structured tool

**Goal:** add a tool with structured output to the offline weather server, and test it through a real MCP connection.

1. Start from tag `ep03-end`.
2. Create `solutions_mine/weather_plus.py` that imports the `mcp` server object from `weather_server.server`
   and adds `get_alert_count(state)`. It returns `{"state": "WA", "count": 1}` as a typed dict, so the SDK publishes an `outputSchema`.
3. Reject anything that is not two upper-case letters (`pattern=r"^[A-Z]{2}$"`).
4. Write a pytest test that starts your server over stdio with the SDK `Client` and checks:
   the tool is listed with an `outputSchema`; WA returns count 1 in `structuredContent`; `washington` is rejected.
5. Check stdout purity: your server must never `print()`.

Solution: `solutions/03/` (tested).
