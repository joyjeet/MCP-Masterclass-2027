#!/usr/bin/env bash
# Episode 5 evidence: C# server build/test, Inspector against it, Python client -> C#, cross-language approval flow.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$PATH" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
# fictional learner identity for every capture (the default would show the local OS user name)
export DEVOPS_MCP_ACTOR="user:alice"
PY="$R/src/python-server/.venv/bin/python"
I="$R/scripts/inspector/node_modules/.bin/mcp-inspector"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 05 "$@"; }
D=(--cwd "$R/src/dotnet-server")
DLL="$R/src/dotnet-server/DevOpsMcp.Server/bin/Debug/net10.0/DevOpsMcp.Server.dll"
TMPDB="$(mktemp -d)/ep05.sqlite"
cap "${D[@]}" --id dotnet-version -- dotnet --version
cap "${D[@]}" --id dotnet-restore-locked --display "dotnet restore --locked-mode" -- dotnet restore --locked-mode
cap "${D[@]}" --id dotnet-build --display "dotnet build --no-restore" -- dotnet build --no-restore -v q
cap "${D[@]}" --id dotnet-test --display "dotnet test --no-build" -- dotnet test --no-build
cap "${D[@]}" --id inspector-tools-list --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server --method tools/list" -- "$I" --cli --format json -e "DEVOPS_DB=$TMPDB" dotnet "$DLL" --method tools/list
cap "${D[@]}" --id inspector-get-work-item --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server --method tools/call --tool-name get_work_item --tool-arg id=WI-1002" -- "$I" --cli --format json -e "DEVOPS_DB=$TMPDB" dotnet "$DLL" --method tools/call --tool-name get_work_item --tool-arg id=WI-1002
cap "${D[@]}" --id inspector-get-work-item-bad-pattern --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server --method tools/call --tool-name get_work_item --tool-arg id=wi-1001" -- "$I" --cli --format json -e "DEVOPS_DB=$TMPDB" dotnet "$DLL" --method tools/call --tool-name get_work_item --tool-arg id=wi-1001
cap "${D[@]}" --id inspector-create-without-scope --display "npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server --method tools/call --tool-name create_work_item --tool-arg draft_id=DRAFT-x approval_id=auto-approved idempotency_key=demo-key-0000000001" -- "$I" --cli --format json -e "DEVOPS_DB=$TMPDB" dotnet "$DLL" --method tools/call --tool-name create_work_item --tool-arg draft_id=DRAFT-x approval_id=auto-approved idempotency_key=demo-key-0000000001
cap --cwd "$R/src/python-client" --id python-client-to-dotnet --display "uv run python -m mcp_course_client.devops_client dotnet" -- "$R/src/python-client/.venv/bin/python" -m mcp_course_client.devops_client dotnet
cap --cwd "$R/src/python-server" --id approval-flow-demo --display "uv run python ../../scripts/capture/ep05_approval_flow.py" -- "$PY" "$R/scripts/capture/ep05_approval_flow.py"
cap --cwd "$R/src/python-server" --id pytest-cross-language --display "uv run pytest -q tests/test_cross_language.py -v" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_cross_language.py -v
cap --cwd "$R/src/python-server" --id pytest-approval-idempotency --display "uv run pytest -q tests/test_approval_idempotency.py -v" -- "$PY" -m pytest -q -p no:cacheprovider tests/test_approval_idempotency.py -v
