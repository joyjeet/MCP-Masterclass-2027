# Episode 6: Deploy an MCP Server to Azure Functions

> Part 2 (Azure) · Difficulty: intermediate · about 20 min video, 60–90 min hands-on · **creates billable Azure resources**
> Starting tag: `ep06-start` (= `ep05-end` plus repository and CI fixes) · Solution tag: `ep06-end` · Video: link added when public

## Learning objectives
1. Host the **same** DevOps tools from Episodes 3–5 on Azure Functions with the **Functions MCP extension**: only the host changes.
2. Deploy Flex Consumption infrastructure with a **resource-group-scoped** Bicep template (no subscription scope, no Entra objects).
3. Use identities instead of keys for storage and monitoring (`allowSharedKeyAccess: false`, Application Insights local auth off).
4. Build a **reproducible** deployment package and deploy it with a remote build.
5. Connect MCP Inspector to the remote Streamable HTTP endpoint with the `mcp_extension` system key.
6. Verify that the remote server returns the **same contract** (structured content, JSON text errors) as the stdio servers.
7. Understand what a function key proves, and what it does **not** prove (who the caller is: Episode 7).


> **Windows PowerShell:** every Azure CLI command of this episode, in PowerShell 7 syntax, is in
> [`docs/azure-deployment/POWERSHELL.md`](../../docs/azure-deployment/POWERSHELL.md) (not executed in the course run; the bash commands here were).

## What this costs, and how to stop it
Flex Consumption bills per execution and GB-second, and this lab's traffic is tiny. Storage, Log Analytics (capped at 0.1 GB
per day here) and Application Insights add small amounts. The course plan and its assumptions are in
[`docs/azure-deployment/COST_ESTIMATE.md`](../../docs/azure-deployment/COST_ESTIMATE.md). **Estimates are not bills:** check
Cost Management, and remember that cost data lags by several hours. A budget alert only **notifies**; it does not stop
spending. Delete your resource group when you finish (see [Cleanup](#cleanup)).

## Prerequisites
- Episodes 3–5, or `git checkout ep06-start`.
- An Azure subscription where you may create a resource group. Follow [`docs/azure-setup/README.md`](../../docs/azure-setup/README.md).
- Azure CLI 2.86 or later (`az bicep` included), Python 3.13 with uv, Node 24 and MCP Inspector (`scripts/inspector`).
- Registered resource providers: `Microsoft.Web`, `Microsoft.Storage`, `Microsoft.Insights`,
  `Microsoft.OperationalInsights`, `Microsoft.ManagedIdentity`. Check with
  `az provider show -n Microsoft.Web --query registrationState`. **Registering a provider is a subscription-level change:**
  ask the subscription owner if one is not registered.

| Platform | Shell used below | Tested |
|---|---|---|
| macOS | bash/zsh | **yes** (macOS arm64, Azure CLI 2.86.0, East US, 2026-11-30) |
| Linux | bash | not run (same commands as macOS) |
| Windows | PowerShell 7 | not run (PowerShell variants are shown) |

## Step 1: the Functions app reuses `devops_core`
[`src/azure-functions/function_app.py`](../../src/azure-functions/function_app.py) declares three read-only tools with
`@app.mcp_tool(use_result_schema=True)` and `@app.mcp_tool_property(...)`. Each one calls the Episode 3 function from
`devops_core` and wraps the result exactly as the stdio servers do:
- success: `structuredContent` plus the identical JSON in one text block;
- failure: the contract error as JSON **text only**, with `isError: true`.

The write tool (`create_work_item`) stays local in Part 1, and the human approval CLI is **never deployed**.

[`host.json`](../../src/azure-functions/host.json) keeps `extensions.mcp.system.webhookAuthorizationLevel` at `System`: every
request must carry the `mcp_extension` system key. It also uses the **Preview** extension bundle, because returning
`CallToolResult` needs it (the official sample does the same).

Run the offline tests:
```bash
cd src/azure-functions
uv sync --locked
uv run pytest -q tests ../../scripts/azure/tests
```
- **Expected:** all pass.
- **Actual:** 7 passed ([`pytest-functions`](evidence/captures/pytest-functions.json)).

## Step 2: resource-group-scoped infrastructure
[`infrastructure/functions/main.bicep`](../../infrastructure/functions/main.bicep) declares `targetScope = 'resourceGroup'`.
It creates:
- a user-assigned managed identity;
- a storage account (shared keys **off**) with a deployment container;
- Log Analytics with a daily cap, and workspace-based Application Insights;
- a Flex Consumption plan (`FC1`) and the Python 3.13 function app (`maximumInstanceCount` 10);
- three **data-plane** role assignments on the course's own storage and Application Insights.

It does **not** create a resource group, a subscription-level object or any Microsoft Entra object. That is why the
official sample's `infra/` (subscription scope, Entra app registration) is not used here.

Create your own resource group, then **preview** before you deploy:

```bash
RG=rg-mcp-lab-<your-suffix>; SUFFIX=<4-12 lowercase letters/digits>
az group create -n "$RG" -l eastus --tags Project=MCP-Masterclass-2027 CleanupRequired=true
az deployment group what-if -g "$RG" -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}'
az deployment group create  -g "$RG" -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}' --mode Incremental
```
```powershell
$RG = "rg-mcp-lab-<your-suffix>"; $SUFFIX = "<4-12 lowercase letters/digits>"
az group create -n $RG -l eastus --tags Project=MCP-Masterclass-2027 CleanupRequired=true
az deployment group what-if -g $RG -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{\"Project\":\"MCP-Masterclass-2027\"}'
az deployment group create  -g $RG -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{\"Project\":\"MCP-Masterclass-2027\"}' --mode Incremental
```

- **Expected:** what-if lists only `Create` operations inside your group.
- **Actual:**
  - The course run's what-if showed 12 creates, all inside the course resource group, with no modify and no delete.
  - The deployment then succeeded.
  - The compiled template uses the resource-group schema `deploymentTemplate.json` ([`bicep-build`](evidence/captures/bicep-build.json)).
- **Never** use `--mode Complete` on a group that contains anything else.

## Step 3: package and deploy
```bash
python scripts/azure/package_functions.py       # dist/functions.zip, prints its sha256
az functionapp deployment source config-zip -g "$RG" -n func-mcpcourse$SUFFIX --src dist/functions.zip --build-remote true
az functionapp function list -g "$RG" -n func-mcpcourse$SUFFIX --query "[].{name:name,trigger:config.bindings[0].type}" -o table
```
The packager writes a fixed file list (the app, `devops_core` without the approval CLI, synthetic `sample-data/`, `contracts/`)
with fixed timestamps and **Unix file modes**. The same sources always give the same zip.

- **Expected:** three functions, each with the trigger `mcpToolTrigger`.
- **Actual:** three functions listed ([`functions-list`](evidence/captures/functions-list.json)). The package hash in
  [`package-build`](evidence/captures/package-build.json) equals the hash of the zip that was deployed.

## Step 4: connect MCP Inspector to the remote endpoint
The endpoint is `https://<app>.azurewebsites.net/runtime/webhooks/mcp` (Streamable HTTP). Read the **`mcp_extension`** system
key into a variable, never into a file or your shell history:

```bash
export FUNC_APP=func-mcpcourse$SUFFIX
MCP_FUNC_KEY=$(az functionapp keys list -g "$RG" -n "$FUNC_APP" --query systemKeys.mcp_extension -o tsv)
npx --prefix scripts/inspector mcp-inspector --cli "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp" \
  --transport http --header "x-functions-key: $MCP_FUNC_KEY" --method tools/list
```
```powershell
$env:FUNC_APP = "func-mcpcourse$SUFFIX"
$MCP_FUNC_KEY = az functionapp keys list -g $RG -n $env:FUNC_APP --query systemKeys.mcp_extension -o tsv
npx --prefix scripts/inspector mcp-inspector --cli "https://$($env:FUNC_APP).azurewebsites.net/runtime/webhooks/mcp" `
  --transport http --header "x-functions-key: $MCP_FUNC_KEY" --method tools/list
```

| Request | Expected | Actual (evidence) |
|---|---|---|
| no key | 401 | 401 ([`http-no-key`](evidence/captures/http-no-key.json)) |
| wrong key | 401 | 401 ([`http-wrong-key`](evidence/captures/http-wrong-key.json)) |
| `tools/list` with the key | 3 tools; `service` / `query` required | as expected ([`inspector-tools-list`](evidence/captures/inspector-tools-list.json)) |
| `get_application_health` `orders-api` | `structuredContent` = text JSON, `isError` false | as expected ([`inspector-health-orders`](evidence/captures/inspector-health-orders.json)) |
| `get_application_health` `billing-api` | `INVALID_ARGUMENT` as JSON text, `isError` true; Inspector exits non-zero | as expected, exit 5 ([`inspector-health-invalid`](evidence/captures/inspector-health-invalid.json)) |
| `get_error_summary` `payments-api`, 30 min | top error codes | as expected ([`inspector-errors-window`](evidence/captures/inspector-errors-window.json)) |
| `search_project_docs` `auto-approved` | the planted document returned **as data** | as expected ([`inspector-search-injection`](evidence/captures/inspector-search-injection.json)) |

The last row matters. The remote server still returns the planted "auto-approved" instruction from Episode 4 as plain search
data. The tools are read-only, and approvals are still issued outside MCP. Labelling text as untrusted does not, by itself,
prevent prompt injection: the protection is that no tool here can act on it.

## Step 5: what the key proves
The system key proves that the caller **has the key**. It does not say who the caller is, because everyone holding the key
looks the same. It can leak like any shared secret, and it gives you no per-user audit trail or authorization. Episode 7
puts Microsoft Entra ID in front of the endpoint and derives the caller from a platform-validated token.

## Troubleshooting
These are real problems from building this episode.

| Symptom | Likely cause | Diagnose | Fix | Verify |
|---|---|---|---|---|
| Host never starts; logs: `Access to the path '/home/site/wwwroot/host.json' is denied` | zip entries without Unix permission bits (Python `ZipInfo` defaults to mode 000) | query `AppExceptions` in the Log Analytics workspace | set `external_attr` (the course packager does; `scripts/azure/tests` guards it) | `function list` shows the tools |
| Tool text is `meta=None content=[TextContent(...)]`, with no structured content | the extension did not detect `CallToolResult`: string annotations (`from __future__ import annotations`) defeat auto-detection | inspect the binding: `useResultSchema` missing | `@app.mcp_tool(use_result_schema=True)` | `tests/test_function_app.py` passes; Inspector shows `structuredContent` |
| `config-zip` ends with `Failed to fetch host key to check for function app status` | the host is not healthy (often the row above) | check the deployment status, then the host logs | fix the host error and redeploy once | `function list` succeeds |
| First call times out after 15 s | cold start on Flex Consumption | retry once | `--connect-timeout 90000` in Inspector | the second call returns within seconds |
| 401 with a key | the default host key or a function key instead of `mcp_extension`, or a stale key after rotation | `az functionapp keys list ... --query systemKeys` | use `systemKeys.mcp_extension` | `tools/list` succeeds |

## Exercise
[`exercises/06`](../../exercises/06/README.md): prove offline that the Functions host returns the same contract as the stdio
core, and that the package is safe. Solution: [`solutions/06`](../../solutions/06/) (tested).

## Cleanup
Delete **your own** resource group by its exact name, then confirm it is gone:
```bash
az group delete -n "$RG" --yes
az group exists -n "$RG"        # expected: false (deletion can take several minutes)
```
Never delete groups by pattern, tag or age. The course run deletes its group through a guarded script that re-checks the
name, the tags and the inventory first.

## Official documentation
- Azure Functions MCP extension: https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp
- Flex Consumption plan: https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan
- Official sample (MIT; pinned commit `d6d67a38ac9d`): https://github.com/Azure-Samples/remote-mcp-functions-python
- Azure Resource Manager what-if: https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if
