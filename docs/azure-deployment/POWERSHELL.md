# Part 2 commands for Windows PowerShell

> **Status: NOT EXECUTED in the course run.** The course run used macOS (bash + Azure CLI). These are the same Azure CLI
> commands with PowerShell syntax (variables, line continuation with a backtick, JSON quoting). The Azure CLI behaves the
> same on Windows; the differences are only in the shell. If a command fails on Windows, please open an issue with the
> exact error text. CI runs the offline test suites on `windows-latest`; it does not run these Azure commands.

Use **PowerShell 7** (`pwsh`). In Windows PowerShell 5.1, JSON passed to native commands needs extra escaping.

## Common variables (all episodes)
```powershell
$SUB    = "<your-subscription-id>"
$RUN    = Get-Date -Format yyyyMMddHHmm
$RG     = "rg-mcp-masterclass-2027-lab-$RUN"
$SUFFIX = $RUN.Substring($RUN.Length - 8)          # 4-12 lowercase letters/digits
$TAGS   = '{"Project":"MCP-Masterclass-2027","CleanupRequired":"true","CourseRunId":"' + $RUN + '"}'
az account set --subscription $SUB
az group create -n $RG -l eastus --tags Project=MCP-Masterclass-2027 CleanupRequired=true CourseRunId=$RUN
```

## Episode 6: Azure Functions
```powershell
az deployment group what-if -g $RG -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags=$TAGS
az deployment group create  -g $RG -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags=$TAGS --mode Incremental
cd src/azure-functions; uv sync --locked; uv run pytest -q tests ../../scripts/azure/tests; cd ../..
uv run --project src/azure-functions python scripts/azure/package_functions.py
$FUNC_APP = "func-mcpcourse$SUFFIX"
az functionapp deployment source config-zip -g $RG -n $FUNC_APP --src dist/functions.zip --build-remote true
az functionapp function list -g $RG -n $FUNC_APP --query "[].{name:name,trigger:config.bindings[0].type}" -o table
$env:MCP_FUNC_KEY = az functionapp keys list -g $RG -n $FUNC_APP --query systemKeys.mcp_extension -o tsv
npx --prefix scripts/inspector mcp-inspector --cli "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp" `
  --transport http --header "x-functions-key: $($env:MCP_FUNC_KEY)" --method tools/list
```

## Episode 7: Microsoft Entra ID
```powershell
$NAME   = "mcp-masterclass-2027-api-$RUN"
$APP    = az ad app create --display-name $NAME --sign-in-audience AzureADMyOrg -o json | ConvertFrom-Json
$APP_ID = $APP.appId; $APP_OBJ = $APP.id
az ad sp create --id $APP_ID
az ad app update --id $APP_OBJ --identifier-uris "api://$APP_ID"
$SCOPE_ID = [guid]::NewGuid().Guid; $ROLE_ID = [guid]::NewGuid().Guid
$body = @{ api = @{ requestedAccessTokenVersion = 2; oauth2PermissionScopes = @(@{ id = $SCOPE_ID; value = "user_impersonation";
           type = "User"; isEnabled = $true; adminConsentDisplayName = "Access the course MCP API"; adminConsentDescription = "Course lab" }) };
           appRoles = @(@{ id = $ROLE_ID; value = "DevOps.Approver"; displayName = "DevOps Approver (lab)"; isEnabled = $true;
           allowedMemberTypes = @("User"); description = "Lab role" }) } | ConvertTo-Json -Depth 6 -Compress
$tmp = New-TemporaryFile; Set-Content $tmp $body
az rest --method patch --url "https://graph.microsoft.com/v1.0/applications/$APP_OBJ" --headers Content-Type=application/json --body "@$tmp"
az deployment group create -g $RG -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags=$TAGS authClientId=$APP_ID --mode Incremental
$env:MCP_TOKEN = az account get-access-token --scope "api://$APP_ID/.default" --query accessToken -o tsv
```
Passing JSON through a temporary file (`--body "@file"`) avoids PowerShell's quoting rules for native commands.

## Episode 8: Microsoft Foundry
```powershell
$ME = az ad signed-in-user show --query id -o tsv
az deployment group create -g $RG -f infrastructure/foundry/main.bicep -p suffix=$SUFFIX tags=$TAGS learnerPrincipalId=$ME --mode Incremental
$env:FOUNDRY_ENDPOINT   = "https://ais-mcpcourse$SUFFIX.openai.azure.com/openai/v1/"
$env:FOUNDRY_DEPLOYMENT = "gpt-5-nano"
$env:MCP_SERVER_URL     = "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp"
$env:MCP_API_SCOPE      = "api://$APP_ID/.default"
cd src/foundry-client; uv sync --locked
uv run python foundry_mcp.py "Is orders-api healthy right now? Use the tools and answer in two sentences." --allow get_application_health
```

## Episode 9: API Management and API Center
```powershell
$AGENT_APP_ID = "<agent app id>"                      # see the Episode 10 README for the agent identity
az deployment group create -g $RG -f infrastructure/apim/main.bicep --mode Incremental `
  -p suffix=$SUFFIX tags=$TAGS functionHost="$FUNC_APP.azurewebsites.net" appInsightsName="appi-mcpcourse$SUFFIX" `
     apiAppId=$APP_ID agentAppId=$AGENT_APP_ID
$GW = az apim show -g $RG -n "apim-mcpcourse$SUFFIX" --query gatewayUrl -o tsv
$env:APIM_KEY = (az rest --method post --url ("https://management.azure.com/subscriptions/$SUB/resourceGroups/$RG/providers/" +
  "Microsoft.ApiManagement/service/apim-mcpcourse$SUFFIX/subscriptions/mcp-lab-client/listSecrets?api-version=2024-05-01") |
  ConvertFrom-Json).primaryKey
cd src/python-client
uv run python -m mcp_course_client.devops_client url "$GW/diagnostics-mcp/mcp" --header-env Ocp-Apim-Subscription-Key=APIM_KEY
cd ../..
az deployment group create -g $RG -f infrastructure/apicenter/main.bicep --mode Incremental `
  -p suffix=$SUFFIX tags=$TAGS apimResourceId=(az apim show -g $RG -n "apim-mcpcourse$SUFFIX" --query id -o tsv) `
     mcpRuntimeUrl="$GW/devops-mcp-http/mcp"   # the governed endpoint (Episode 9, Step 6)
```

## Episode 10: Table Storage and the capstone
```powershell
az deployment group create -g $RG -f infrastructure/tables/main.bicep -p storageAccountName="stmcpcourse$SUFFIX" learnerPrincipalId=$ME
$env:TABLE_ENDPOINT = "https://stmcpcourse$SUFFIX.table.core.windows.net"
cd src/table-store; uv sync --locked; uv run python demo.py; cd ../..
# capstone (see episodes/10-table-storage/README.md for the agent identity and the approval step)
$env:APIM_GATEWAY = $GW; $env:FUNC_HOST = "$FUNC_APP.azurewebsites.net"; $env:API_APP_ID = $APP_ID
cd src/foundry-client; uv run python capstone_e2e.py security; uv run python capstone_e2e.py flow
```

## Cleanup
`scripts/cleanup/cleanup.ps1` (PowerShell) mirrors `scripts/cleanup/cleanup.sh` (bash, the tested version).
