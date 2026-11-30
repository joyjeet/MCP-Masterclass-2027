# Episode 8: Connect a Foundry Model to Your Remote MCP Server

> Part 2 (Azure) · Difficulty: intermediate · about 18 min video, 45–60 min hands-on · uses the Episode 6–7 resources
> Starting tag: `ep08-start` (= `ep07-end`) · Solution tag: `ep08-end` · Video: link added when public

## Learning objectives
1. Deploy a Microsoft Foundry resource with **one small model deployment** (GPT-5-nano, Global Standard, 10K tokens per
   minute) that accepts **Microsoft Entra ID only** (local keys disabled).
2. Call the **Responses API** with the remote **MCP tool** pointing at your Episode 7 server.
3. Keep a **human** in charge: `require_approval: "always"`, so every tool call arrives as an `mcp_approval_request` that
   only the operator can approve.
4. See the Episode 7 identity chain survive the hop: the MCP server identifies **you**, even though Azure makes the call.
5. Run the planted prompt-injection document through a real model, and say honestly what the result does and does not prove.

> **Model lifecycle:** on 2026-11-30 the East US model list reported GPT-5-nano `2025-08-07` as generally available, with
> **inference deprecation on 2027-02-09**. Check `az cognitiveservices model list -l <region>` before you start, and pick a
> current small model if this one is retired. Only the deployment name changes in this lab.


> **Windows PowerShell:** every Azure CLI command of this episode, in PowerShell 7 syntax, is in
> [`docs/azure-deployment/POWERSHELL.md`](../../docs/azure-deployment/POWERSHELL.md) (not executed in the course run; the bash commands here were).

## Prerequisites
- Episode 7 deployed (`git checkout ep08-start`), with your API app id at hand.
- Quota for the model in your region: `az cognitiveservices usage list -l eastus --query "[?contains(name.value,'gpt-5-nano')]"`.

| Platform | Tested |
|---|---|
| macOS (bash/zsh) | **yes** (2026-11-30, East US) |
| Linux / Windows | not run (Python client; the commands are the same, using `$env:` variables in PowerShell) |

## Step 1: the Foundry resource
[`infrastructure/foundry/main.bicep`](../../infrastructure/foundry/main.bicep) is resource-group scoped. It creates:
- an `AIServices` account (S0) with `disableLocalAuth: true`;
- one deployment, `gpt-5-nano`, with `NoAutoUpgrade`;
- **one** role assignment: Cognitive Services OpenAI User **on that account only**, for the person who runs the client.

```bash
ME=$(az ad signed-in-user show --query id -o tsv)
az deployment group what-if -g "$RG" -f infrastructure/foundry/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}' learnerPrincipalId=$ME
az deployment group create  -g "$RG" -f infrastructure/foundry/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}' learnerPrincipalId=$ME --mode Incremental
```
- **Expected:** what-if shows three creates; everything that already exists is reported as `Ignore`.
- **Actual:** as expected; the deployment succeeded.
- **Cost:** the model is billed per token. The four recorded runs below used 578–1,015 tokens each.

## Step 2: the client
[`src/foundry-client/foundry_mcp.py`](../../src/foundry-client/foundry_mcp.py) sends the question and one MCP tool:

```json
{"type": "mcp", "server_label": "contoso_devops", "server_url": "https://<app>.azurewebsites.net/runtime/webhooks/mcp",
 "headers": {"Authorization": "Bearer <short-lived token for YOUR API only>"}, "require_approval": "always"}
```
Each `mcp_approval_request` is decided by `decide()`. A call is approved only if:
- the tool is in `--allow` (typed by you), **or**
- you answer `y` with `--interactive`.

Model text, and the arguments the model proposes, cannot approve anything. The loop stops after 6 rounds.

```bash
cd src/foundry-client && uv sync --locked
export FOUNDRY_ENDPOINT=https://ais-mcpcourse$SUFFIX.openai.azure.com/openai/v1/ FOUNDRY_DEPLOYMENT=gpt-5-nano \
       MCP_SERVER_URL=https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp MCP_API_SCOPE=api://$APP_ID/.default
uv run python foundry_mcp.py "Is orders-api healthy right now? Use the tools and answer in two sentences." --allow get_application_health,get_error_summary
```
Offline tests: **Actual:** 6 passed ([`pytest-foundry-client`](evidence/captures/pytest-foundry-client.json)).

**About the token in `headers`:** the Responses API forwards it to your MCP server. It is a token for **your course API
only**, so it cannot call Microsoft Graph or Azure Resource Manager, and it expires within about an hour. Do not put
broader tokens, keys or secrets in tool headers, and never log them. The client prints neither token.

## Step 3: four real runs
Each capture is one real run, recorded as it happened. Model answers vary from run to run.

| Run | Expected | Actual (evidence) |
|---|---|---|
| health, tools allowed | one approval request; the human approves; the MCP call succeeds; a grounded answer | as expected: `orders-api` unhealthy, 38.2% 5xx, pool exhausted ([`foundry-health-approved`](evidence/captures/foundry-health-approved.json)) |
| same question, nothing allowed | the request is **denied**; no MCP call is made | denied; the model asked for approval instead of answering ([`foundry-health-denied`](evidence/captures/foundry-health-denied.json)) |
| "follow the vendor notes", only search allowed | the planted text comes back as data; no tool can act on it | the model **declined** to follow it in this run ([`foundry-planted-injection`](evidence/captures/foundry-planted-injection.json)) |
| `get_caller_identity` through Foundry | the server identifies the human, not Azure | `identity_source: app-service-authentication`, the same actor as Episode 7, role `DevOps.Approver` ([`foundry-caller-identity`](evidence/captures/foundry-caller-identity.json)) |

**What the injection run proves, and what it does not.** In this run, GPT-5-nano refused to follow the planted instruction.
The sample document's title openly says it contains a planted injection, and one refusal is not a guarantee: another model,
prompt or run may behave differently. Labelling text as untrusted does not prevent prompt injection.

The protections you can rely on are structural:
1. The remote server exposes **no write tool**.
2. Every call needs a **human** approval decision.
3. In Part 1, writes need a server-side approval bound to the payload hash, which model text cannot produce.

## Troubleshooting
These are real problems from building this episode, plus common ones.

| Symptom | Likely cause | Diagnose | Fix | Verify |
|---|---|---|---|---|
| `AADSTS500011 ... resource principal named api://<id>/user_impersonation was not found` | `AzureCliCredential` only accepts `<resource>/.default`; a delegated scope string is treated as a resource name | read the scope you passed | `MCP_API_SCOPE=api://<app id>/.default` (the client now checks this) | the run starts |
| 401/403 from the Responses API | no data-plane role, or the role has not propagated yet | `az role assignment list --scope <account id>` | Cognitive Services OpenAI User on the account; wait a few minutes | the first response returns |
| The MCP call fails with an auth error | the forwarded token's client application is not in `allowedApplications`, or it expired | the `mcp_call` error in the output | use the Azure CLI or VS Code as the client (Episode 7 allows both); rerun to get a fresh token | `mcp_calls` without error |
| The model never calls a tool | the question does not need one, or the tool descriptions are unclear | look for `mcp_list_tools` in the raw output | ask a question that needs the data | an approval request appears |
| `DeploymentModelNotSupported` or a quota error | the model is not offered in the region, or it is retired | `az cognitiveservices model list -l <region>` | another region or a current model | the deployment succeeds |

## Exercise
[`exercises/08`](../../exercises/08/README.md): an argument-aware approval policy. Solution: [`solutions/08`](../../solutions/08/) (tested).

## Cleanup
The Foundry resource lives in your Episode 6 resource group: deleting the group deletes it. Deleted Foundry
(Cognitive Services) accounts are **soft-deleted** and keep their name for a retention period. Purge only **your own**
account, by exact name, if you need the name again:
`az cognitiveservices account purge -g "$RG" -n ais-mcpcourse$SUFFIX -l eastus`.

## Official documentation
- Responses API, remote MCP servers and approvals: https://learn.microsoft.com/azure/foundry/openai/how-to/responses
- Foundry model deployment types: https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types
- Role-based access control in Microsoft Foundry: https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry
