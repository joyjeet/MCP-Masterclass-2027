#!/usr/bin/env bash
# Episode 7 evidence: Microsoft Entra ID in front of the Functions MCP endpoint, and the trusted identity chain.
#   PHASE=before-role  bash scripts/capture/ep07.sh   # spoofing matrix + identity without app roles
#   PHASE=after-role   bash scripts/capture/ep07.sh   # after the course role is assigned IN ENTRA (not by the caller)
# Required: FUNC_APP, API_APP_ID, AZ_TENANT (masked in output), AZ_SUBSCRIPTION, AZ_RESOURCE_GROUP.
# Tokens and keys live only in environment variables; displays show "$MCP_TOKEN"; the run fails if one appears in evidence.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$PATH"
: "${PHASE:?}" "${FUNC_APP:?}" "${API_APP_ID:?}" "${AZ_TENANT:?}" "${AZ_SUBSCRIPTION:?}" "${AZ_RESOURCE_GROUP:?}"
export CAPTURE_MASK="$AZ_TENANT=tenant-id"
PY="$R/src/python-server/.venv/bin/python"
FPY="$R/src/azure-functions/.venv/bin/python"
I="$R/scripts/inspector/node_modules/.bin/mcp-inspector"
HOST="https://$FUNC_APP.azurewebsites.net"; U="$HOST/runtime/webhooks/mcp"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 07 "$@"; }
# after a role assignment, the CLI's cached token still has the OLD claims: request a token for a different scope string
# (".default") so Entra issues a new one that includes the role
SCOPE="api://$API_APP_ID/user_impersonation"; [ "$PHASE" = after-role ] && SCOPE="api://$API_APP_ID/.default"
MCP_TOKEN="$(az account get-access-token --scope "$SCOPE" --query accessToken -o tsv)"
[ ${#MCP_TOKEN} -ge 100 ] || { echo "no token"; exit 1; }
SHOWN='npx --prefix scripts/inspector mcp-inspector --cli "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp" --transport http --header "Authorization: Bearer $MCP_TOKEN"'
FORGED="$(python3 -c "import base64,json;print(base64.b64encode(json.dumps({'auth_typ':'aad','claims':[{'typ':'http://schemas.microsoft.com/identity/claims/objectidentifier','val':'00000000-0000-0000-0000-00000000beef'},{'typ':'http://schemas.microsoft.com/identity/claims/tenantid','val':'$AZ_TENANT'},{'typ':'roles','val':'DevOps.Approver'}]}).encode()).decode())")"
if [ "$PHASE" = before-role ]; then
  MCP_FUNC_KEY="$(az functionapp keys list -g "$AZ_RESOURCE_GROUP" -n "$FUNC_APP" --subscription "$AZ_SUBSCRIPTION" --query systemKeys.mcp_extension -o tsv)"
  ARM_TOKEN="$(az account get-access-token --query accessToken -o tsv)"
  cap --id pytest-identity --display "uv run pytest -q tests/test_identity.py tests/test_function_app.py -v" --cwd "$R/src/azure-functions" -- "$FPY" -m pytest -q -p no:cacheprovider tests/test_identity.py tests/test_function_app.py -v
  B='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
  st() { curl -s -o /dev/null -D - -X POST "$U" -H "content-type: application/json" -H "accept: application/json, text/event-stream" "$@" -d "$B" | python3 -c "import sys;h=sys.stdin.read().splitlines();print(h[0].strip());[print(l.strip()) for l in h if l.lower().startswith('www-authenticate')]"; }
  export -f st; export U B
  cap --id spoof-no-token --display "curl -X POST \$MCP_URL (tools/list, no Authorization header)" -- bash -c 'st'
  cap --id spoof-forged-principal-no-token --display "curl -X POST \$MCP_URL -H 'X-MS-CLIENT-PRINCIPAL: <forged base64 JSON: another user + DevOps.Approver>'" -- bash -c 'st -H "X-MS-CLIENT-PRINCIPAL: $1" -H "X-MS-CLIENT-PRINCIPAL-IDP: aad"' _ "$FORGED"
  cap --id spoof-function-key-only --display "curl -X POST \$MCP_URL -H 'x-functions-key: \$MCP_FUNC_KEY'" -- bash -c 'st -H "x-functions-key: $1"' _ "$MCP_FUNC_KEY"
  cap --id spoof-wrong-audience-token --display "curl -X POST \$MCP_URL -H 'Authorization: Bearer <Azure Resource Manager token for the same user>'" -- bash -c 'st -H "Authorization: Bearer $1"' _ "$ARM_TOKEN"
  cap --id protected-resource-metadata --display "curl -s https://\$FUNC_APP.azurewebsites.net/.well-known/oauth-protected-resource" -- curl -s "$HOST/.well-known/oauth-protected-resource"
  cap --id inspector-tools-list-token --display "$SHOWN --method tools/list" -- "$I" --cli "$U" --transport http --connect-timeout 90000 --header "Authorization: Bearer $MCP_TOKEN" --method tools/list
  cap --id identity-valid-token --display "$SHOWN --method tools/call --tool-name get_caller_identity" -- "$I" --cli "$U" --transport http --connect-timeout 90000 --header "Authorization: Bearer $MCP_TOKEN" --method tools/call --tool-name get_caller_identity
  cap --id identity-valid-token-forged-principal --display "$SHOWN --header \"X-MS-CLIENT-PRINCIPAL: <forged: another user + DevOps.Approver>\" --method tools/call --tool-name get_caller_identity" -- "$I" --cli "$U" --transport http --connect-timeout 90000 --header "Authorization: Bearer $MCP_TOKEN" --header "X-MS-CLIENT-PRINCIPAL: $FORGED" --header "X-MS-CLIENT-PRINCIPAL-IDP: aad" --method tools/call --tool-name get_caller_identity
  cap --id health-with-token --display "$SHOWN --method tools/call --tool-name get_application_health --tool-arg service=inventory-api" -- "$I" --cli "$U" --transport http --connect-timeout 90000 --header "Authorization: Bearer $MCP_TOKEN" --method tools/call --tool-name get_application_health --tool-arg service=inventory-api
  SECRETS=("$MCP_TOKEN" "$MCP_FUNC_KEY" "$ARM_TOKEN")
else
  cap --id identity-after-role-assignment --display "MCP_TOKEN=\$(az account get-access-token --scope api://\$API_APP_ID/.default --query accessToken -o tsv); $SHOWN --method tools/call --tool-name get_caller_identity" -- "$I" --cli "$U" --transport http --connect-timeout 90000 --header "Authorization: Bearer $MCP_TOKEN" --method tools/call --tool-name get_caller_identity
  SECRETS=("$MCP_TOKEN")
fi
for s in "${SECRETS[@]}"; do
  if grep -rqF -- "$s" "$R/episodes/07-entra-identity/evidence"; then echo "SECRET LEAK in evidence"; exit 2; fi
done
if grep -rqF -- "$AZ_TENANT" "$R/episodes/07-entra-identity/evidence"; then echo "tenant id not masked"; exit 3; fi
echo "secret guard: no token/key/tenant id in evidence"
