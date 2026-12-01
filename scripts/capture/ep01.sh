#!/usr/bin/env bash
# Episode 1 evidence: connect to the public Microsoft Learn MCP server with no model (finding F-06 recapture).
# Calls https://learn.microsoft.com/api/mcp (public, no sign-in, no cost). Run on a clean tree.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/bin:$PATH"
PY="$R/src/python-client/.venv/bin/python"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 01 "$@"; }
S=(--cwd "$R/src/python-client")
Q="Azure Functions MCP extension remote server"
cap "${S[@]}" --id learn-probe-auto --display "uv run python -m mcp_course_client.learn_probe \"$Q\"" -- "$PY" -m mcp_course_client.learn_probe "$Q"
cap "${S[@]}" --id learn-probe-modern-only --display "uv run python -m mcp_course_client.learn_probe \"x\" --mode 2026-07-28" -- "$PY" -m mcp_course_client.learn_probe "x" --mode 2026-07-28
cap "${S[@]}" --id pytest --display "uv run pytest -q" -- "$PY" -m pytest -q -p no:cacheprovider
