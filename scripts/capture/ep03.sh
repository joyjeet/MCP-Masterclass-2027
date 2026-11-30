#!/usr/bin/env bash
# Episode 3 evidence: build and test the Python server (offline weather warm-up + DevOps diagnostics).
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$R/.tools/bin:$PATH"
PY="$R/src/python-server/.venv/bin/python"
I="$R/scripts/inspector/node_modules/.bin/mcp-inspector"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 03 "$@"; }
S=(--cwd "$R/src/python-server")
cap "${S[@]}" --id uv-version -- uv --version
cap "${S[@]}" --id python-version --display "uv run python --version" -- "$PY" --version
cap "${S[@]}" --id uv-sync-locked --display "uv sync --locked" -- uv sync --locked
cap "${S[@]}" --id weather-tools-list --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m weather_server.server --method tools/list" -- "$I" --cli --format json "$PY" -m weather_server.server --method tools/list
cap "${S[@]}" --id weather-get-alerts --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m weather_server.server --method tools/call --tool-name get_alerts --tool-arg state=WA" -- "$I" --cli --format json "$PY" -m weather_server.server --method tools/call --tool-name get_alerts --tool-arg state=WA
cap "${S[@]}" --id devops-health --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server --method tools/call --tool-name get_application_health --tool-arg service=orders-api" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_application_health --tool-arg service=orders-api
cap "${S[@]}" --id devops-errors --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server --method tools/call --tool-name get_error_summary --tool-arg service=orders-api window_minutes=60" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_error_summary --tool-arg service=orders-api window_minutes=60
cap "${S[@]}" --id devops-bad-service --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server --method tools/call --tool-name get_error_summary --tool-arg service=billing-api" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_error_summary --tool-arg service=billing-api
cap "${S[@]}" --id pytest-unit --display "uv run pytest -q tests/test_diagnostics.py" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_diagnostics.py
cap "${S[@]}" --id pytest-integration --display "uv run pytest -q tests/test_server_integration.py" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_server_integration.py
cap "${S[@]}" --id pytest-stdout-purity --display "uv run pytest -q tests/test_server_integration.py -k stdout" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_server_integration.py -k stdout -v
