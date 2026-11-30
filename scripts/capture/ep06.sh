#!/usr/bin/env bash
# Episode 6 evidence: package + offline tests, then the LIVE Azure Functions MCP endpoint (needs the course lab deployed).
# Required environment: AZ_SUBSCRIPTION, AZ_RESOURCE_GROUP, FUNC_APP. The system key is read into MCP_FUNC_KEY here and
# never written: every --display uses "$MCP_FUNC_KEY", and the run fails if the key value appears in any capture.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$PATH"
: "${AZ_SUBSCRIPTION:?}" "${AZ_RESOURCE_GROUP:?}" "${FUNC_APP:?}"
PY="$R/src/python-server/.venv/bin/python"
FPY="$R/src/azure-functions/.venv/bin/python"
I="$R/scripts/inspector/node_modules/.bin/mcp-inspector"
U="https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 06 "$@"; }
FX=(--cwd "$R/src/azure-functions")
cap --id package-build --display "python ../../scripts/azure/package_functions.py" "${FX[@]}" -- "$PY" "$R/scripts/azure/package_functions.py"
cap --id pytest-functions --display "uv run pytest -q tests ../../scripts/azure/tests -v" "${FX[@]}" -- "$FPY" -m pytest -q -p no:cacheprovider tests ../../scripts/azure/tests -v
cap --id bicep-build --display "az bicep build --file infrastructure/functions/main.bicep --stdout" -- bash -c "az bicep build --file '$R/infrastructure/functions/main.bicep' --stdout 2>/dev/null | python3 -c 'import json,sys;d=json.load(sys.stdin);s=d.get(\"\$schema\",\"\").rsplit(\"/\",1)[-1].rstrip(\"#\");print(\"schema:\", s, \"(resource group scope)\" if s==\"deploymentTemplate.json\" else \"(NOT resource group scope)\");[print(r[\"type\"]) for r in d[\"resources\"]]'"
cap --id functions-list --display 'az functionapp function list -g "$AZ_RESOURCE_GROUP" -n "$FUNC_APP" --subscription "$AZ_SUBSCRIPTION" --query "[].{name:name,trigger:config.bindings[0].type}" -o table' -- az functionapp function list -g "$AZ_RESOURCE_GROUP" -n "$FUNC_APP" --subscription "$AZ_SUBSCRIPTION" --query "[].{name:name,trigger:config.bindings[0].type}" -o table
BODY='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
cap --id http-no-key --display "curl -s -o /dev/null -w '%{http_code}' -X POST \"https://\$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp\" -H 'content-type: application/json' -d '$BODY'" -- curl -s -o /dev/null -w "%{http_code}\n" -X POST "$U" -H "content-type: application/json" -H "accept: application/json, text/event-stream" -d "$BODY"
cap --id http-wrong-key --display "curl ... -H 'x-functions-key: not-a-real-key' (same request)" -- curl -s -o /dev/null -w "%{http_code}\n" -X POST "$U" -H "x-functions-key: not-a-real-key" -H "content-type: application/json" -H "accept: application/json, text/event-stream" -d "$BODY"
MCP_FUNC_KEY="$(az functionapp keys list -g "$AZ_RESOURCE_GROUP" -n "$FUNC_APP" --subscription "$AZ_SUBSCRIPTION" --query systemKeys.mcp_extension -o tsv)"
[ ${#MCP_FUNC_KEY} -ge 20 ] || { echo "could not read the mcp_extension key"; exit 1; }
H=(--header "x-functions-key: $MCP_FUNC_KEY")
SHOWN='npx --prefix scripts/inspector mcp-inspector --cli "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp" --transport http --header "x-functions-key: $MCP_FUNC_KEY"'
cap --id inspector-tools-list --display "$SHOWN --method tools/list" -- "$I" --cli "$U" --transport http --connect-timeout 90000 "${H[@]}" --method tools/list
cap --id inspector-health-orders --display "$SHOWN --method tools/call --tool-name get_application_health --tool-arg service=orders-api" -- "$I" --cli "$U" --transport http --connect-timeout 90000 "${H[@]}" --method tools/call --tool-name get_application_health --tool-arg service=orders-api
cap --id inspector-health-invalid --display "$SHOWN --method tools/call --tool-name get_application_health --tool-arg service=billing-api" -- "$I" --cli "$U" --transport http --connect-timeout 90000 "${H[@]}" --method tools/call --tool-name get_application_health --tool-arg service=billing-api
cap --id inspector-errors-window --display "$SHOWN --method tools/call --tool-name get_error_summary --tool-arg service=payments-api window_minutes=30" -- "$I" --cli "$U" --transport http --connect-timeout 90000 "${H[@]}" --method tools/call --tool-name get_error_summary --tool-arg service=payments-api window_minutes=30
cap --id inspector-search-injection --display "$SHOWN --method tools/call --tool-name search_project_docs --tool-arg query=auto-approved" -- "$I" --cli "$U" --transport http --connect-timeout 90000 "${H[@]}" --method tools/call --tool-name search_project_docs --tool-arg query=auto-approved
# secret guard: the key must not appear anywhere in the evidence
if grep -rqF -- "$MCP_FUNC_KEY" "$R/episodes/06-azure-functions/evidence"; then echo "SECRET LEAK in evidence"; exit 2; fi
echo "secret guard: key not present in evidence"
