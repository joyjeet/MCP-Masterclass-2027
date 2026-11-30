# Forcing protocol 2026-07-28 against Microsoft Learn MCP Server (ACTUAL EXECUTION, 2026-11-30 UTC)

Command: `uv run python -m mcp_course_client.learn_probe "x" --mode 2026-07-28` (mcp 2.3.0)

Result: exit code 1. `pydantic_core.ValidationError: 3 validation errors for ListToolsResult` —
missing `resultType`, `ttlMs`, `cacheScope` (fields the 2026-07-28 revision requires on results).

Interpretation: on this date the server speaks protocol 2025-06-18 (see learn_probe_auto.json /
learn_probe_legacy.json: `negotiated_protocol_version: 2025-06-18`, and it issued an Mcp-Session-Id,
which 2026-07-28 removed). The SDK's default `mode="auto"` tries `server/discover` and falls back to
the `initialize` handshake, which is why the default connection works. Raw stderr (session ids
removed): learn_probe_modern_only.stderr.txt
