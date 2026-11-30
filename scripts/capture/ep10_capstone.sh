#!/usr/bin/env bash
# Episode 10 capstone evidence: Foundry -> API Management -> Azure Functions -> MCP tools + Table Storage, with a human
# approval in the middle, then monitoring and audit queries. Required: as ep09.sh, plus TABLE_ENDPOINT, FOUNDRY_ENDPOINT,
# FOUNDRY_DEPLOYMENT. Model output varies: each capture is ONE real run, recorded as-is.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
: "${RG:?}" "${SUFFIX:?}" "${SUB:?}" "${APIM_GATEWAY:?}" "${FUNC_HOST:?}" "${API_APP_ID:?}" "${AZ_TENANT:?}" "${OWNER_OID:?}"
: "${TABLE_ENDPOINT:?}" "${FOUNDRY_ENDPOINT:?}" "${FOUNDRY_DEPLOYMENT:?}"
export CAPTURE_MASK="$AZ_TENANT=tenant-id,$SUB=subscription-id,$OWNER_OID=owner-object-id${AGENT_SP_OID:+,$AGENT_SP_OID=agent-object-id}"
PY="$R/src/python-server/.venv/bin/python"
CPY="$R/src/foundry-client/.venv/bin/python"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 10 "$@"; }
cap --cwd "$R/src/foundry-client" --timeout 900 --id capstone-e2e-flow-2 --display "uv run python capstone_e2e.py flow" \
  -- "$CPY" capstone_e2e.py flow
sleep 120   # Application Insights ingestion delay
AI="appi-mcpcourse$SUFFIX"
cap --timeout 120 --id monitor-apim-mcp-requests-3 \
  --display "az monitor app-insights query -a $AI -g \$RG --analytics-query \"requests | where customDimensions['api.type'] == 'Mcp' ...\"" \
  -- az monitor app-insights query -a "$AI" -g "$RG" --offset 3h -o json --query "tables[0].rows" --analytics-query \
  "requests | where timestamp > ago(3h) and tostring(customDimensions['api.type']) startswith 'mcp' | summarize calls=count() by api=tostring(customDimensions['API Name']), tool=tostring(customDimensions['gen_ai.tool.name']), op=tostring(customDimensions['gen_ai.operation.name']), resultCode | order by api asc, calls desc"
cap --timeout 120 --id monitor-course-audit \
  --display "az monitor app-insights query -a $AI -g \$RG --analytics-query \"traces | where message has 'course.audit' ...\"" \
  -- az monitor app-insights query -a "$AI" -g "$RG" --offset 3h -o json --query "tables[0].rows" --analytics-query \
  "traces | where timestamp > ago(3h) and message has '\"audit\"' | extend a=parse_json(message) | project timestamp, event=tostring(a.audit), outcome=tostring(a.outcome), code=tostring(a.code), actor=tostring(a.actor), source=tostring(a.identity_source) | order by timestamp asc | take 60"
cap --timeout 120 --id monitor-gateway-status-codes \
  --display "az monitor app-insights query -a $AI -g \$RG --analytics-query \"requests | where cloud_RoleName has 'apim' | summarize by resultCode\"" \
  -- az monitor app-insights query -a "$AI" -g "$RG" --offset 3h -o json --query "tables[0].rows" --analytics-query \
  "requests | where timestamp > ago(3h) | summarize calls=count() by role=cloud_RoleName, name, resultCode | order by role asc, calls desc | take 60"
D="$R/episodes/10-table-storage/evidence"
if grep -rqF -- "$AZ_TENANT" "$D" || grep -rqF -- "$SUB" "$D" || grep -rqF -- "$OWNER_OID" "$D"; then echo "private id not masked"; exit 3; fi
if grep -rqE "eyJ[A-Za-z0-9_-]{20,}" "$D"; then echo "token-like string in evidence"; exit 2; fi
echo "guard: no private ids or token-like strings in evidence"
