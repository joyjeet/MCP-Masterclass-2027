# MCP Masterclass 2027: delete YOUR course lab, safely. Windows PowerShell 7 + Azure CLI.
# NOT EXECUTED in the course run (no Windows/PowerShell machine was used); the bash version is the tested one.
#
#   $env:SUB="<subscription id>"; $env:RG="rg-mcp-masterclass-2027-lab-<run>"; $env:RUN="<run>"; $env:LOCATION="eastus"
#   optional: $env:APIM_NAME, $env:AIS_NAME, $env:API_APP_OBJ, $env:AGENT_APP_OBJ
#   pwsh ./scripts/cleanup/cleanup.ps1
$ErrorActionPreference = "Stop"
foreach ($v in "SUB","RG","RUN","LOCATION") { if (-not (Get-Item "env:$v" -ErrorAction SilentlyContinue)) { throw "set `$env:$v" } }
$SUB=$env:SUB; $RG=$env:RG; $RUN=$env:RUN; $LOC=$env:LOCATION
if ($RG -notmatch '^rg-mcp-masterclass-2027-lab-[a-z0-9]{6,20}$') { throw "refusing: $RG is not a course lab group name" }

Write-Host "== 1. ownership check (read-only)"
$tags = az group show --subscription $SUB -n $RG --query tags -o json | ConvertFrom-Json
if ($tags.Project -ne "MCP-Masterclass-2027" -or $tags.CourseRunId -ne $RUN) { throw "TAGS DO NOT MATCH: nothing deleted" }
Write-Host "== 2. what will be deleted"
az resource list --subscription $SUB -g $RG --query "[].{type:type,name:name}" -o table
$ans = Read-Host "Delete resource group $RG and everything above? Type the group name to confirm"
if ($ans -ne $RG) { throw "not confirmed; nothing deleted" }

Write-Host "== 3. budgets on the group (they outlive it)"
foreach ($b in (az consumption budget list --subscription $SUB -g $RG --query "[].name" -o tsv)) {
  az consumption budget delete-with-rg --subscription $SUB -g $RG --budget-name $b
}
Write-Host "== 4. delete the group and wait"
az group delete --subscription $SUB -n $RG --yes
Write-Host "group exists: $(az group exists --subscription $SUB -n $RG)   (expected: false)"

Write-Host "== 5. soft-deleted resources you created (exact names only)"
if ($env:APIM_NAME) { az apim deletedservice purge --subscription $SUB --service-name $env:APIM_NAME --location $LOC }
if ($env:AIS_NAME) { az cognitiveservices account purge --subscription $SUB -n $env:AIS_NAME -l $LOC -g $RG }

Write-Host "== 6. Microsoft Entra app registrations you created (by object id)"
foreach ($obj in @($env:AGENT_APP_OBJ, $env:API_APP_OBJ) | Where-Object { $_ }) {
  $name = az ad app show --id $obj --query displayName -o tsv
  if (-not $name.StartsWith("mcp-masterclass-2027-")) { Write-Warning "refusing: $obj is '$name'"; continue }
  az ad app delete --id $obj
  az rest --method delete --url "https://graph.microsoft.com/v1.0/directory/deletedItems/$obj" -o none
}
Write-Host "== 7. verify"
Write-Host "resources still tagged CourseRunId=$RUN: $(az resource list --subscription $SUB --tag CourseRunId=$RUN --query 'length(@)' -o tsv)   (expected: 0)"
