#!/usr/bin/env bash
# MCP Masterclass 2027: delete YOUR course lab, safely. macOS/Linux (bash + Azure CLI).
#
#   SUB=<subscription id> RG=rg-mcp-masterclass-2027-lab-<run> RUN=<run> [API_APP_OBJ=<id>] [AGENT_APP_OBJ=<id>] \
#   [APIM_NAME=apim-mcpcourse<suffix>] [AIS_NAME=ais-mcpcourse<suffix>] LOCATION=eastus bash scripts/cleanup/cleanup.sh
#
# Safety rules (the same ones the course run follows):
# - exact names only: no wildcards, no "delete everything with mcp in the name";
# - the group must carry the course tags Project=MCP-Masterclass-2027 and CourseRunId=$RUN, or nothing is deleted;
# - it lists what is inside first and stops if you do not confirm;
# - it purges ONLY the soft-deleted API Management / Foundry resources you name, never others;
# - app registrations are deleted by the object ids YOU recorded when you created them.
set -euo pipefail
: "${SUB:?set SUB}" "${RG:?set RG}" "${RUN:?set RUN}" "${LOCATION:?set LOCATION}"
[[ "$RG" =~ ^rg-mcp-masterclass-2027-lab-[a-z0-9]{6,20}$ ]] || { echo "refusing: $RG is not a course lab group name"; exit 2; }

echo "== 1. ownership check (read-only)"
tags=$(az group show --subscription "$SUB" -n "$RG" --query "tags" -o json)
echo "$tags" | python3 -c "import json,sys,os;t=json.load(sys.stdin) or {};ok=t.get('Project')=='MCP-Masterclass-2027' and t.get('CourseRunId')==os.environ['RUN'];print('tags ok' if ok else 'TAGS DO NOT MATCH');sys.exit(0 if ok else 3)"
echo "== 2. what will be deleted"
az resource list --subscription "$SUB" -g "$RG" --query "[].{type:type,name:name}" -o table
read -r -p "Delete resource group $RG and everything above? Type the group name to confirm: " ans
[[ "$ans" == "$RG" ]] || { echo "not confirmed; nothing deleted"; exit 4; }

echo "== 3. budgets on the group (they outlive it)"
for b in $(az consumption budget list --subscription "$SUB" -g "$RG" --query "[].name" -o tsv 2>/dev/null); do
  az consumption budget delete-with-rg --subscription "$SUB" -g "$RG" --budget-name "$b" && echo "deleted budget $b"
done

echo "== 4. delete the group and wait"
az group delete --subscription "$SUB" -n "$RG" --yes
echo "group exists: $(az group exists --subscription "$SUB" -n "$RG")   (expected: false)"

echo "== 5. soft-deleted resources you created (exact names only)"
if [[ -n "${APIM_NAME:-}" ]]; then
  az apim deletedservice show --subscription "$SUB" --service-name "$APIM_NAME" --location "$LOCATION" -o none 2>/dev/null \
    && az apim deletedservice purge --subscription "$SUB" --service-name "$APIM_NAME" --location "$LOCATION" && echo "purged API Management $APIM_NAME"
fi
if [[ -n "${AIS_NAME:-}" ]]; then
  az cognitiveservices account show-deleted --subscription "$SUB" -n "$AIS_NAME" -l "$LOCATION" -g "$RG" -o none 2>/dev/null \
    && az cognitiveservices account purge --subscription "$SUB" -n "$AIS_NAME" -l "$LOCATION" -g "$RG" && echo "purged Foundry $AIS_NAME"
fi

echo "== 6. Microsoft Entra app registrations you created (by object id)"
for obj in ${AGENT_APP_OBJ:-} ${API_APP_OBJ:-}; do
  name=$(az ad app show --id "$obj" --query displayName -o tsv)
  [[ "$name" == mcp-masterclass-2027-* ]] || { echo "refusing: $obj is '$name', not a course app"; continue; }
  az ad app delete --id "$obj" && echo "deleted app $name"
  az rest --method delete --url "https://graph.microsoft.com/v1.0/directory/deletedItems/$obj" -o none && echo "purged $name from deleted items"
done

echo "== 7. verify"
echo "resources still tagged CourseRunId=$RUN: $(az resource list --subscription "$SUB" --tag CourseRunId="$RUN" --query 'length(@)' -o tsv)   (expected: 0)"
