# Episode 9: Govern MCP Tools with Azure API Management and Register Them in Azure API Center

> **Cost warning.** API Management **Basic v2** is billed by the hour from the moment it exists (East US list price at
> the time of writing: about **$0.21 per hour**, plus $0.03 per 10,000 calls; check the
> [pricing page](https://azure.microsoft.com/pricing/details/api-management/) for your region). Deploy it, do the lab,
> and **delete the resource group the same day**. API Center's Free plan was used for the registry. The course run's actual
> costs are in [`docs/azure-deployment/COST_ESTIMATE.md`](../../docs/azure-deployment/COST_ESTIMATE.md).

## Learning objectives
1. Tell apart the two MCP features of API Management:
   - **REST API → MCP server**: API Management *generates* MCP **tools** from operations of a REST API you imported.
     Generated servers expose **tools only**: no resources, no prompts.
   - **Existing MCP server (passthrough)**: API Management sits in front of an MCP server you already run and applies
     policies (authentication, rate limits, identity forwarding) to it.
2. Protect a generated MCP server with a subscription key and a rate limit, and observe the 429.
3. Govern the Episode 6–7 Azure Functions MCP server with Microsoft Entra token validation at the gateway, and make the
   backend accept **only** the gateway's managed identity (so nobody can bypass the gateway).
4. Register the MCP server in **Azure API Center** and read the catalog entry back.
   API Center is a **registry/catalog**: it does not proxy, authenticate or rate-limit any call.

## Prerequisites
- `git checkout ep09-start` (= `ep08-end`).
- Episodes 6 and 7 deployed in **your own dedicated** resource group (Function App + course API app registration).
- Episode 10's agent app registration if you will also do the capstone (see `episodes/10-table-storage/CAPSTONE.md`).
- The resource providers `Microsoft.ApiManagement` and `Microsoft.ApiCenter` registered on your subscription
  (`az provider show -n Microsoft.ApiManagement --query registrationState`). Registering a provider is a
  subscription-level action: do it yourself, deliberately, or ask your subscription administrator.

## Preview and support limitations (checked on Microsoft Learn on 2026-11-30)
- MCP servers in API Management are supported in the Developer, Basic, Standard, Premium, **Basic v2**, Standard v2 and
  Premium v2 tiers. **Not** in the Consumption tier, and not in workspaces.
- The MCP server resources (`apis` with `type: mcp`, `apis/tools`) need ARM API version **2025-09-01-preview** or later:
  a *preview* API version, so property names can change.
- An external MCP server governed in passthrough mode must implement MCP **2025-06-18** or later (the Functions MCP
  extension used in this course does).
- Request/response payload logging for MCP is off by default; this lab leaves it off.

## Step 1: what gets deployed
[`infrastructure/apim/main.bicep`](../../infrastructure/apim/main.bicep), into your existing course group:

| Resource | Why |
|---|---|
| user-assigned identity `id-apim-mcpcourse<suffix>` | the gateway's identity; the backend admits only its client id |
| API Management `apim-mcpcourse<suffix>`, Basic v2, capacity 1 | the gateway |
| logger + diagnostics → existing Application Insights (Entra auth, no client IP) | MCP requests become `requests` rows |
| `diagnostics-api` (REST, imported from [`openapi-diagnostics.json`](../../infrastructure/apim/openapi-diagnostics.json)) | the REST API |
| `diagnostics-mcp` (MCP, generated; tools `get-health`, `get-errors`) | **REST → MCP** |
| `devops-mcp` (MCP, passthrough to `https://<func>/runtime/webhooks/mcp`) | **governing an existing server** |
| `approvals-api` (HTTP) | the human approval step used by the Episode 10 capstone |

Policies are in [`infrastructure/apim/policies/`](../../infrastructure/apim/policies/). Read `devops-mcp.xml` line by line:
it validates the Entra token (audience `api://<course API app id>`, allowed client apps), rate-limits per caller,
**overwrites** the `X-Course-User` header with claims taken from the validated token (so a client cannot forge it), and
gets a fresh token for the backend as the gateway's managed identity.

## Step 2: deploy (macOS/Linux)
```bash
# variables from Episodes 6-7: RG, SUFFIX, APP_ID; AGENT_APP_ID from the capstone setup (or reuse APP_ID for Episode 9 only)
az deployment group what-if -g "$RG" -f infrastructure/apim/main.bicep \
  -p suffix=$SUFFIX tags="{\"Project\":\"MCP-Masterclass-2027\"}" functionHost=func-mcpcourse$SUFFIX.azurewebsites.net \
     appInsightsName=appi-mcpcourse$SUFFIX apiAppId=$APP_ID agentAppId=$AGENT_APP_ID
az deployment group create -g "$RG" --mode Incremental -f infrastructure/apim/main.bicep -p ...same parameters...
GATEWAY_CLIENT_ID=$(az deployment group show -g "$RG" -n main --query properties.outputs.gatewayClientId.value -o tsv)
# switch the Function App to gateway mode: only the gateway identity may call it
az deployment group create -g "$RG" --mode Incremental -f infrastructure/functions/main.bicep \
  -p suffix=$SUFFIX tags=... authClientId=$APP_ID gatewayClientId=$GATEWAY_CLIENT_ID
```
Windows PowerShell: [`docs/azure-deployment/POWERSHELL.md`](../../docs/azure-deployment/POWERSHELL.md#episode-9-api-management-and-api-center).
Basic v2 usually provisions in minutes, but allow up to about 30.

**Actual (course run 2026-11-30, East US):** the API Management service took about **42 minutes** to activate (Basic v2,
`Activating` the whole time; the local `az` wait timed out at 30 min while ARM carried on). The first deployment then
failed on one resource only, the passthrough server, with a `ValidationError`:
`Cannot deserialize the current JSON array ... into type 'Dictionary<String, McpEndpointContract>' ... Path 'mcpProperties.endpoints'`.
The Learn examples and the Bicep type definitions show `endpoints` as an **array**; the service accepted only a
**dictionary keyed by endpoint name** (`{ message: { uriTemplate: '/runtime/webhooks/mcp' } }`), which the template now uses
(Bicep warns BCP036; the warning is expected). A second fix: the Entra v2.0 access tokens carried the bare application id
as `aud`, so the policies accept both `api://<id>` and `<id>`.

## Step 3: REST → MCP with a subscription key
```bash
GW=$(az apim show -g "$RG" -n apim-mcpcourse$SUFFIX --query gatewayUrl -o tsv)
export APIM_KEY=$(az rest --method post --url "https://management.azure.com$(az apim show -g "$RG" -n apim-mcpcourse$SUFFIX --query id -o tsv)/subscriptions/mcp-lab-client/listSecrets?api-version=2024-05-01" --query primaryKey -o tsv)
cd src/python-client
uv run python -m mcp_course_client.devops_client url "$GW/diagnostics-mcp/mcp" --header-env Ocp-Apim-Subscription-Key=APIM_KEY
```
`--header-env` reads the key from the environment variable, so it never appears in your shell history or the output.

**Actual:** [`evidence/captures/rest-to-mcp-client.json`](evidence/captures/rest-to-mcp-client.json): capabilities
`tools: true, resources: false, prompts: false`, tools `get-errors`, `get-health` (generated from the two OpenAPI
operations), and `get-health` for `orders-api` returned the synthetic health body through the gateway. The generated tools
are also listed by ARM in [`apim-generated-tools.json`](evidence/captures/apim-generated-tools.json).

## Step 4: the rate limit (bounded)
`diagnostics-mcp.xml` allows **5 calls per 60 seconds per subscription**. The harness sends exactly 8 requests, then
waits 65 seconds and sends one more. It never loops:
```bash
cd src/foundry-client
APIM_GATEWAY=$GW uv run python capstone_e2e.py ratelimit
```

**Actual, two runs, recorded as they came out:**
- Run 1 ([`rate-limit-bounded.json`](evidence/captures/rate-limit-bounded.json)): the harness did not count the
  `notifications/initialized` request, so its strict check reported FAIL; counting it, the gateway accepted exactly 5
  requests, then returned `429` four times; after 65 s the next request got `200`.
- Run 2 with the corrected harness ([`rate-limit-bounded-2.json`](evidence/captures/rate-limit-bounded-2.json)): the gateway
  accepted **6** of 9 requests (initialize, notification, 4 × tools/list), then `429` three times, then `200` after the window.
  The strict "exactly 5" check is FAIL. Throttling engaged both times, but the exact count is not guaranteed. The
  [rate-limit-by-key policy documentation](https://learn.microsoft.com/azure/api-management/rate-limit-by-key-policy) says:
  *"Because of the distributed nature of throttling architecture, rate limiting is never completely accurate."* Design for "roughly N", not "exactly N".

## Step 5: govern the existing MCP server
Without a token, through the gateway, and directly against the Function App:
```bash
cd src/foundry-client
APIM_GATEWAY=$GW FUNC_HOST=func-mcpcourse$SUFFIX.azurewebsites.net API_APP_ID=$APP_ID ... uv run python capstone_e2e.py security      # uses $APIM_GATEWAY/devops-mcp-http/mcp (APIM_MCP_PATH to change)
```
The checks S1–S8 are explained in [`episodes/10-table-storage/CAPSTONE.md`](../10-table-storage/CAPSTONE.md).

**Native passthrough: what actually happened.** The `devops-mcp` MCP server (type `mcp`, passthrough) was accepted by ARM
([`passthrough-native-preview.json`](evidence/captures/passthrough-native-preview.json)), and the gateway validated tokens
for it, but it **never forwarded to the Function App**: it answered `initialize` itself (`serverInfo: "Azure API
Management"`) and returned an **empty** tool list ([`passthrough-native-client.json`](evidence/captures/passthrough-native-client.json)).
Application Insights showed no dependency call to the backend. Two other request shapes (host-only `serviceUrl`, endpoint
with `name`/`transportType`) behaved the same; the service silently drops `transportType`. This is a preview API
(2025-09-01-preview) and may change; check it again before relying on it.

**What the course uses instead (works, verified):** `devops-mcp-http`, an ordinary HTTP API in front of the Functions
Streamable HTTP endpoint (`POST/GET/DELETE /mcp`) with **the same policy**. Streamable HTTP is ordinary HTTP on one URL,
so a regular API can carry it. Through it, the Function App's own server answers (`serverInfo: "Azure Functions MCP server"`),
all 7 tools are listed and 3 read-only tools are called (`get_application_health`, `get_error_summary`,
`search_project_docs`; [`governed-proxy-client.json`](evidence/captures/governed-proxy-client.json)). The write tools are
exercised through the gateway in the capstone (S9–S15).

**Provenance of the run-2 captures:** they record `git_describe` `ep08-end-7-g5fcb4e8-dirty`: commit `5fcb4e8` plus
uncommitted edits to the capture harness (`scripts/capture/ep09.sh`, `ep10_capstone.sh`, `src/foundry-client/capstone_e2e.py`:
output parsing and capture names) made during the run. Those edits are committed in `ep10-end`; the server, policies
and templates that produced the results are the ones at `5fcb4e8`.

Security checks through the governed proxy ([`governance-security-checks.json`](evidence/captures/governance-security-checks.json)),
**8/8 PASS**: no token → `401`; Azure Resource Manager token → `401`; agent identity reaches the tool as validated by the
gateway; forged `X-Course-User` / `X-MS-CLIENT-PRINCIPAL` ignored; authorized call works; approver without the requester
role → `FORBIDDEN`; agent on the approval API → `401`; six direct calls to the Function App → `401`/`403`.

## Step 6: register in Azure API Center
```bash
az deployment group create -g "$RG" --mode Incremental -f infrastructure/apicenter/main.bicep \
  -p suffix=$SUFFIX tags=... apimResourceId=$(az apim show -g "$RG" -n apim-mcpcourse$SUFFIX --query id -o tsv) \
     mcpRuntimeUrl="$GW/devops-mcp-http/mcp"   # the governed endpoint (corrected 2026-11-30: an earlier version of this line said devops-mcp/mcp)
az rest --method get --url "https://management.azure.com$(az resource show -g "$RG" -n apic-mcpcourse$SUFFIX \
  --resource-type Microsoft.ApiCenter/services --query id -o tsv)/workspaces/default/apis?api-version=2024-03-01"
```

**Actual:** [`apic-apis.json`](evidence/captures/apic-apis.json) lists `contoso-devops-mcp` with **`kind: mcp`**
(accepted by the service, although `mcp` is not in the documented `kind` list) and lifecycle `development`.
[`apic-deployment-2.json`](evidence/captures/apic-deployment-2.json) shows the deployment's runtime URL, the governed
`devops-mcp-http/mcp` endpoint. Two template fixes were needed live: a deployment needs exactly one of `versionId` /
`definitionId`, and an update needs `sku: { name: 'Free' }` even though the first create succeeded without it.
The new API Center also contained a **"Swagger Petstore"** API that the course did not register (it appeared in the
course's own, newly created service; it is shown in the capture as-is).

**What the registry does and does not do.** The API Center entry tells people *that* the MCP server exists, who owns it,
which environment it runs in and its runtime URL. Calls never pass through API Center; it does not check tokens or apply
limits. Those are API Management's job (Step 5).

## Step 7: monitoring
**Actual:** the gateway wrote `api.type = "mcp-backend"` (not `Mcp`) and `gen_ai.operation.name` (`initialize`,
`tools/list`, `tools/call`, ...) on requests to the **native** MCP APIs only
([`../10-table-storage/evidence/captures/monitor-apim-mcp-requests-3.json`](../10-table-storage/evidence/captures/monitor-apim-mcp-requests-3.json));
the earlier queries with the wrong value returned nothing and are kept as `-1`/`-2`. Requests through the governed HTTP
proxy appear as ordinary requests ([`monitor-gateway-status-codes.json`](../10-table-storage/evidence/captures/monitor-gateway-status-codes.json)),
so use the backend's audit log for tool-level detail. Query used:
```kusto
requests
| where timestamp > ago(3h) and tostring(customDimensions['api.type']) startswith 'mcp'
| summarize calls = count() by path = name, op = tostring(customDimensions['gen_ai.operation.name']), resultCode
```

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| `401` from the gateway with a valid-looking token | wrong audience (must be `api://<course API app id>`), or your client app is not in the policy's `client-application-ids` |
| `401`/`403` from the Function App after switching to gateway mode | expected for direct calls; through the gateway, check that `COURSE_GATEWAY_CLIENT_ID` equals the gateway identity's client id |
| `500` from the gateway on the passthrough | the managed identity cannot get a token for `api://<course API app id>`: check the `authentication-managed-identity` resource and client id |
| tool list is empty on the generated server | the `operationId` in `apis/tools` must be `/apis/<api>/operations/<operation>` |
| deployment error on `type: mcp` | the API version must be `2025-09-01-preview` or later |
| `429` sooner than expected | rate-limit counters are per gateway instance and window; wait 60 s |

## Exercise
Write a governance lint for the gateway configuration (generated tools that name missing operations, MCP APIs without
a rate limit, unauthenticated APIs, overridable identity headers, forwarded client tokens), test it against the real and
mutated files, and explain what a lint cannot prove: [`exercises/09`](../../exercises/09/README.md). Solution:
[`solutions/09`](../../solutions/09/) (offline, runs in CI). *(Corrected 2026-11-30: an earlier version described a
different exercise.)*

## Cleanup (the same day)
`scripts/cleanup/cleanup.sh` (bash) or `scripts/cleanup/cleanup.ps1` (PowerShell). API Management is **soft-deleted**
when its group is deleted: the script purges only the instance you name, so the name can be reused and nothing lingers.

## Official documentation
- [Expose a REST API as an MCP server](https://learn.microsoft.com/azure/api-management/export-rest-mcp-server)
- [Expose and govern an existing MCP server](https://learn.microsoft.com/azure/api-management/expose-existing-mcp-server)
- [MCP server support in API Management](https://learn.microsoft.com/azure/api-management/mcp-server-overview)
- [validate-azure-ad-token policy](https://learn.microsoft.com/azure/api-management/validate-azure-ad-token-policy)
- [Register MCP servers in Azure API Center](https://learn.microsoft.com/azure/api-center/register-discover-mcp-server)
- [API Management pricing](https://azure.microsoft.com/pricing/details/api-management/)
