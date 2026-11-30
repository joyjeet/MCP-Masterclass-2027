#!/usr/bin/env bash
# Episode 9 evidence: API Management (REST -> MCP, governed passthrough), rate limit, API Center registry, monitoring.
# Required: RG, SUFFIX, SUB, APIM_GATEWAY, FUNC_HOST, API_APP_ID, AZ_TENANT, OWNER_OID, COURSE_AGENT_* (see CAPSTONE.md).
# Every capture is ONE real run recorded as-is. Keys and tokens live only in environment variables, never on the command line.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
: "${RG:?}" "${SUFFIX:?}" "${SUB:?}" "${APIM_GATEWAY:?}" "${FUNC_HOST:?}" "${API_APP_ID:?}" "${AZ_TENANT:?}" "${OWNER_OID:?}"
export CAPTURE_MASK="$AZ_TENANT=tenant-id,$SUB=subscription-id,$OWNER_OID=owner-object-id"
PY="$R/src/python-server/.venv/bin/python"
CPY="$R/src/foundry-client/.venv/bin/python"
KPY="$R/src/python-client/.venv/bin/python"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 09 "$@"; }
APIM_ID="/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.ApiManagement/service/apim-mcpcourse$SUFFIX"
ARM=https://management.azure.com
V=2025-09-01-preview
cap --id apim-apis --display "az rest --method get --url \"\$APIM_ID/apis?api-version=$V\" --query \"value[].{name:name,type:properties.type,path:properties.path}\"" \
  -- az rest --method get --url "$ARM$APIM_ID/apis?api-version=$V" --query "value[].{name:name,type:properties.type,path:properties.path,subscriptionRequired:properties.subscriptionRequired}" -o json
cap --id apim-generated-tools --display "az rest --method get --url \"\$APIM_ID/apis/diagnostics-mcp/tools?api-version=$V\"" \
  -- az rest --method get --url "$ARM$APIM_ID/apis/diagnostics-mcp/tools?api-version=$V" --query "value[].{name:name,operationId:properties.operationId,description:properties.description}" -o json
cap --id apim-passthrough-config --display "az rest --method get --url \"\$APIM_ID/apis/devops-mcp?api-version=$V\"" \
  -- az rest --method get --url "$ARM$APIM_ID/apis/devops-mcp?api-version=$V" --query "{type:properties.type,path:properties.path,serviceUrl:properties.serviceUrl,mcp:properties.mcpProperties}" -o json
export APIM_KEY="$(az rest --method post --url "$ARM$APIM_ID/subscriptions/mcp-lab-client/listSecrets?api-version=2024-05-01" --query primaryKey -o tsv)"
cap --cwd "$R/src/python-client" --timeout 120 --id rest-to-mcp-client \
  --display "uv run python -m mcp_course_client.devops_client url \"\$APIM_GATEWAY/diagnostics-mcp/mcp\" --header-env Ocp-Apim-Subscription-Key=APIM_KEY" \
  -- "$KPY" -m mcp_course_client.devops_client url "$APIM_GATEWAY/diagnostics-mcp/mcp" --header-env Ocp-Apim-Subscription-Key=APIM_KEY
sleep 65   # let the 60-second rate-limit window from the previous capture expire before the bounded test
cap --cwd "$R/src/foundry-client" --timeout 200 --id rate-limit-bounded-2 --display "uv run python capstone_e2e.py ratelimit" \
  -- "$CPY" capstone_e2e.py ratelimit
KEYCHECK="$APIM_KEY"; unset APIM_KEY
export AGENT_AUTH="Bearer $(cd "$R/src/foundry-client" && "$CPY" -c 'import capstone_e2e as C; print(C.agent_token())')"
cap --id passthrough-native-preview --display "az rest --method get --url \"\$APIM_ID/apis/devops-mcp?api-version=$V\"   # native passthrough as stored" \
  -- az rest --method get --url "$ARM$APIM_ID/apis/devops-mcp?api-version=$V" --query "{type:properties.type,serviceUrl:properties.serviceUrl,mcpProperties:properties.mcpProperties}" -o json
cap --cwd "$R/src/python-client" --timeout 120 --id passthrough-native-client \
  --display "uv run python -m mcp_course_client.devops_client url \"\$APIM_GATEWAY/devops-mcp/mcp\" --header-env Authorization=AGENT_AUTH" \
  -- "$KPY" -m mcp_course_client.devops_client url "$APIM_GATEWAY/devops-mcp/mcp" --header-env Authorization=AGENT_AUTH
cap --cwd "$R/src/python-client" --timeout 120 --id governed-proxy-client \
  --display "uv run python -m mcp_course_client.devops_client url \"\$APIM_GATEWAY/devops-mcp-http/mcp\" --header-env Authorization=AGENT_AUTH" \
  -- "$KPY" -m mcp_course_client.devops_client url "$APIM_GATEWAY/devops-mcp-http/mcp" --header-env Authorization=AGENT_AUTH
unset AGENT_AUTH
cap --cwd "$R/src/foundry-client" --timeout 400 --id governance-security-checks --display "uv run python capstone_e2e.py security" \
  -- "$CPY" capstone_e2e.py security
APIC_ID="/subscriptions/$SUB/resourceGroups/$RG/providers/Microsoft.ApiCenter/services/apic-mcpcourse$SUFFIX"
cap --id apic-apis --display "az rest --method get --url \"\$APIC_ID/workspaces/default/apis?api-version=2024-03-01\"" \
  -- az rest --method get --url "$ARM$APIC_ID/workspaces/default/apis?api-version=2024-03-01" --query "value[].{name:name,title:properties.title,kind:properties.kind,lifecycle:properties.lifecycleStage}" -o json
cap --id apic-deployment --display "az rest --method get --url \"\$APIC_ID/workspaces/default/apis/contoso-devops-mcp/deployments?api-version=2024-03-01\"" \
  -- az rest --method get --url "$ARM$APIC_ID/workspaces/default/apis/contoso-devops-mcp/deployments?api-version=2024-03-01" --query "value[].{name:name,environment:properties.environmentId,runtimeUri:properties.server.runtimeUri}" -o json
cap --id apic-environments --display "az rest --method get --url \"\$APIC_ID/workspaces/default/environments?api-version=2024-03-01\"" \
  -- az rest --method get --url "$ARM$APIC_ID/workspaces/default/environments?api-version=2024-03-01" --query "value[].{name:name,kind:properties.kind,server:properties.server}" -o json
D="$R/episodes/09-api-management/evidence"
if grep -rqF -- "$AZ_TENANT" "$D" || grep -rqF -- "$SUB" "$D" || grep -rqF -- "$OWNER_OID" "$D"; then echo "private id not masked"; exit 3; fi
if grep -rqE "eyJ[A-Za-z0-9_-]{20,}" "$D"; then echo "token-like string in evidence"; exit 2; fi
if [ -n "${KEYCHECK:-}" ] && grep -rqF -- "$KEYCHECK" "$D"; then echo "subscription key in evidence"; exit 2; fi
echo "guard: no private ids, tokens or keys in evidence"
