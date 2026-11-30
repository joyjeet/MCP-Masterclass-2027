#!/usr/bin/env bash
# Episode 4 evidence: MCP Inspector against YOUR OWN DevOps server (valid, invalid, schema check, raw protocol, local HTTP).
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$PATH"
PY="$R/src/python-server/.venv/bin/python"
I="$R/scripts/inspector/node_modules/.bin/mcp-inspector"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 04 "$@"; }
S=(--cwd "$R/src/python-server")
SHOWN="npx --prefix ../../scripts/inspector mcp-inspector --cli"
SRV="uv run python -m devops_server.server"
cap "${S[@]}" --id tools-list --display "$SHOWN --format json $SRV --method tools/list" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/list
cap "${S[@]}" --id tool-call-valid --display "$SHOWN --format json $SRV --method tools/call --tool-name get_application_health --tool-arg service=orders-api" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_application_health --tool-arg service=orders-api
cap "${S[@]}" --id tool-call-invalid-enum --display "$SHOWN --format json $SRV --method tools/call --tool-name get_application_health --tool-arg service=prod-database" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_application_health --tool-arg service=prod-database
cap "${S[@]}" --id tool-call-unknown-tool --display "$SHOWN --format json $SRV --method tools/call --tool-name delete_database" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name delete_database
cap "${S[@]}" --id tool-call-bad-window --display "$SHOWN --format json $SRV --method tools/call --tool-name get_error_summary --tool-arg service=orders-api window_minutes=99999" -- "$I" --cli --format json "$PY" -m devops_server.server --method tools/call --tool-name get_error_summary --tool-arg service=orders-api window_minutes=99999
cap "${S[@]}" --id strict-schema-check --display "$SHOWN --strict $SRV --method tools/list" -- "$I" --cli --strict "$PY" -m devops_server.server --method tools/list
for era in legacy modern auto; do
  cap "${S[@]}" --id "era-$era" --display "$SHOWN --format json --protocol-era $era $SRV --method tools/list" -- "$I" --cli --format json --protocol-era "$era" "$PY" -m devops_server.server --method tools/list
done
# raw protocol: the exact JSON-RPC lines exchanged over stdio (legacy handshake so every message is visible)
cap "${S[@]}" --id raw-stdio-exchange --display "python raw_stdio.py ep04_raw_requests.jsonl -- $SRV" -- "$PY" "$R/scripts/capture/raw_stdio.py" "$R/scripts/capture/ep04_raw_requests.jsonl" -- "$PY" -m devops_server.server
# negotiated revision per connect mode, local server vs public Microsoft Learn server
cap "${S[@]}" --id negotiate-local --display "python negotiate.py stdio -- $SRV" -- "$PY" "$R/scripts/capture/negotiate.py" stdio -m devops_server.server
# the same server over local Streamable HTTP (127.0.0.1 only)
"$PY" -m devops_server.server --http --port 8765 >/dev/null 2>&1 &
HTTP_PID=$!; sleep 3
cap --id http-tool-call --display "$SHOWN --format json http://127.0.0.1:8765/mcp --method tools/call --tool-name get_application_health --tool-arg service=payments-api" -- "$I" --cli --format json http://127.0.0.1:8765/mcp --method tools/call --tool-name get_application_health --tool-arg service=payments-api
cap --id negotiate-http --display "python negotiate.py url http://127.0.0.1:8765/mcp" -- "$PY" "$R/scripts/capture/negotiate.py" url http://127.0.0.1:8765/mcp
kill $HTTP_PID
# Episode 4 client + security evidence
CPY="$R/src/python-client/.venv/bin/python"
cap --cwd "$R/src/python-client" --id client-investigate-python --display "uv run python -m mcp_course_client.devops_client python" -- "$CPY" -m mcp_course_client.devops_client python
cap "${S[@]}" --id resource-read-runbook --display "$SHOWN --format json $SRV --method resources/read --uri docs://project/orders-api-runbook" -- "$I" --cli --format json "$PY" -m devops_server.server --method resources/read --uri docs://project/orders-api-runbook
cap "${S[@]}" --id resource-traversal-rejected --display "$SHOWN --format json $SRV --method resources/read --uri docs://project/../../etc/passwd" -- "$I" --cli --format json "$PY" -m devops_server.server --method resources/read --uri "docs://project/../../etc/passwd"
cap "${S[@]}" --id resource-unlisted-rejected --display "$SHOWN --format json $SRV --method resources/read --uri docs://project/secret-salaries" -- "$I" --cli --format json "$PY" -m devops_server.server --method resources/read --uri docs://project/secret-salaries
cap "${S[@]}" --id resource-planted-injection --display "$SHOWN --format json $SRV --method resources/read --uri docs://project/vendor-integration-notes" -- "$I" --cli --format json "$PY" -m devops_server.server --method resources/read --uri docs://project/vendor-integration-notes
cap "${S[@]}" --id prompt-get --display "$SHOWN --format json $SRV --method prompts/get --prompt-name investigate_incident --prompt-args service=orders-api" -- "$I" --cli --format json "$PY" -m devops_server.server --method prompts/get --prompt-name investigate_incident --prompt-args service=orders-api
cap "${S[@]}" --id pytest-security --display "uv run pytest -q tests/test_docs_security.py tests/test_contracts.py tests/test_capabilities_integration.py" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_docs_security.py tests/test_contracts.py tests/test_capabilities_integration.py -v
