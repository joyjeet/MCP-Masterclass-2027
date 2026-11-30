# Episode 7: Secure a Remote MCP Server with Microsoft Entra ID

> Part 2 (Azure) · Difficulty: intermediate–advanced · about 22 min video, 60–90 min hands-on · uses the Episode 6 resources
> Starting tag: `ep07-start` (= `ep06-end`) · Solution tag: `ep07-end` · Video: link added when public

## Learning objectives
1. Explain why a function key is **not** an identity, and replace it with Microsoft Entra ID access tokens.
2. Create a single-tenant **API app registration** with a delegated scope, an app role and pre-authorized public clients.
3. Turn on App Service Authentication for the function app from Bicep (`authsettingsV2`), and serve **protected resource
   metadata** so MCP clients can discover how to sign in (preview feature).
4. Build a **trusted identity chain**: the platform validates the token, and the tool reads the caller **only** from the
   platform-validated principal (fail closed, pseudonymous).
5. Prove it with a **spoofing matrix** against the live endpoint: no token, forged identity header, function key, a token for
   the wrong audience, and a valid token combined with a forged header.
6. Show that roles come from Entra (a new token after a role assignment), never from the caller.


> **Windows PowerShell:** every Azure CLI command of this episode, in PowerShell 7 syntax, is in
> [`docs/azure-deployment/POWERSHELL.md`](../../docs/azure-deployment/POWERSHELL.md) (not executed in the course run; the bash commands here were).

## Prerequisites
- Episode 6 deployed (`git checkout ep07-start`).
- Permission to register applications in your Microsoft Entra tenant. Many work tenants restrict this: use a tenant where you
  are allowed to, and **never** reuse or change an existing app registration.
- Azure CLI signed in to that tenant (`az login`).

| Platform | Shell used below | Tested |
|---|---|---|
| macOS | bash/zsh | **yes** (Azure CLI 2.86.0, 2026-11-30) |
| Linux | bash | not run (same commands) |
| Windows | PowerShell 7 | not run (use `$env:` variables; JSON bodies need escaped quotes, or put them in files and pass `@file.json`) |

## The identity chain
```text
MCP client --(Entra access token: aud=api://<app>, scp=user_impersonation, azp=client app)--> App Service Authentication
  validates issuer (your tenant), audience, allowed client applications  ->  401 + WWW-Authenticate if anything is wrong
  -> forwards the request with X-MS-CLIENT-PRINCIPAL (validated claims; any caller-sent copy is replaced)
     -> Functions MCP extension -> tool context["transport"]["properties"]["headers"]
        -> identity.py: trust the principal ONLY if WEBSITE_AUTH_ENABLED=True, provider = aad, tenant pinned
           -> actor = "entra:" + hash(tenant/object id); roles from the principal; nothing from tool arguments
```

## Step 1: create the API app registration
The course does this through a guarded script that records every object it creates and deletes exactly those objects at
cleanup. As a learner, run the equivalent commands. Use a unique name and keep the ids you get back.

```bash
NAME=mcp-masterclass-2027-api-<your-suffix>
APP=$(az ad app create --display-name "$NAME" --sign-in-audience AzureADMyOrg -o json)
APP_ID=$(echo "$APP" | python3 -c "import json,sys;print(json.load(sys.stdin)['appId'])")
APP_OBJ=$(echo "$APP" | python3 -c "import json,sys;print(json.load(sys.stdin)['id'])")
az ad sp create --id "$APP_ID"
az ad app update --id "$APP_OBJ" --identifier-uris "api://$APP_ID"
SCOPE_ID=$(python3 -c "import uuid;print(uuid.uuid4())"); ROLE_ID=$(python3 -c "import uuid;print(uuid.uuid4())")
az rest --method patch --url "https://graph.microsoft.com/v1.0/applications/$APP_OBJ" --headers Content-Type=application/json --body "{
  \"api\": {\"requestedAccessTokenVersion\": 2, \"oauth2PermissionScopes\": [{\"id\": \"$SCOPE_ID\", \"value\": \"user_impersonation\",
    \"type\": \"User\", \"isEnabled\": true, \"adminConsentDisplayName\": \"Call the lab API\", \"adminConsentDescription\": \"Call the lab MCP tools\",
    \"userConsentDisplayName\": \"Call the lab API\", \"userConsentDescription\": \"Call the lab MCP tools as you\"}]},
  \"appRoles\": [{\"id\": \"$ROLE_ID\", \"value\": \"DevOps.Approver\", \"displayName\": \"DevOps Approver (lab)\", \"isEnabled\": true,
    \"allowedMemberTypes\": [\"User\"], \"description\": \"Lab role\"}]}"
# pre-authorize the Azure CLI and VS Code public clients for that scope (no consent prompt for them)
az rest --method patch --url "https://graph.microsoft.com/v1.0/applications/$APP_OBJ" --headers Content-Type=application/json --body "{
  \"api\": {\"preAuthorizedApplications\": [
    {\"appId\": \"04b07795-8ddb-461a-bbee-02f9e1bf7b46\", \"delegatedPermissionIds\": [\"$SCOPE_ID\"]},
    {\"appId\": \"aebc6443-996d-45c2-90f0-388ff96faa56\", \"delegatedPermissionIds\": [\"$SCOPE_ID\"]}]}}"
```
- **Expected:** one application and one service principal, with identifier URI `api://<app id>`, token version 2, scope
  `user_impersonation`, role `DevOps.Approver`, and two pre-authorized clients.
- **Actual (course run):** exactly that. The read-back after creation matched every property. The public evidence does not
  include tenant object ids.

`04b07795-…` is the Azure CLI's public client id and `aebc6443-…` is Visual Studio Code's. Both are public values, not secrets.

## Step 2: turn on App Service Authentication from Bicep
Redeploy the Episode 6 template with one more parameter. The template **never** creates Entra objects; it only references
your app id.

```bash
az deployment group what-if -g "$RG" -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}' authClientId=$APP_ID
az deployment group create  -g "$RG" -f infrastructure/functions/main.bicep -p suffix=$SUFFIX tags='{"Project":"MCP-Masterclass-2027"}' authClientId=$APP_ID --mode Incremental
```
With `authClientId` set, [`main.bicep`](../../infrastructure/functions/main.bicep) adds two things.

**`authsettingsV2`:**
- `requireAuthentication` with `Return401`;
- issuer `https://login.microsoftonline.com/<tenant>/v2.0`;
- allowed audiences `api://<app id>` and `<app id>`;
- **allowed client applications** (Azure CLI, VS Code);
- token store off.

**App settings:**
- `WEBSITE_AUTH_PRM_DEFAULT_WITH_SCOPES` (protected resource metadata, **preview**);
- `WEBSITE_AUTH_AAD_ALLOWED_TENANTS`;
- `COURSE_ALLOWED_TENANT` (the tool's own tenant check);
- `AzureFunctionsJobHost__extensions__mcp__system__webhookAuthorizationLevel=Anonymous`.

The last setting overrides `host.json`, so Entra, not the system key, is now the gate. It exists **only in the same
deployment** that turns authentication on. The template cannot produce an anonymous endpoint without authentication.

- **Expected:** what-if shows `Modify` on the course resources only, and the deployment succeeds.
- **Actual:** as expected, `entraAuthEnabled: true`.

## Step 3: the identity tool
[`src/azure-functions/identity.py`](../../src/azure-functions/identity.py) turns the platform principal into a `Caller`, and
`get_caller_identity` returns it. The tool takes **no arguments**, because identity is never something the model or the client
fills in. The actor is a hash of tenant and object id: stable for audit, with no names or e-mail addresses.

It **fails closed**:

| Situation | Result |
|---|---|
| `WEBSITE_AUTH_ENABLED` is not `True` | the header could come from anyone, so `UNAUTHENTICATED` |
| no principal | `UNAUTHENTICATED` |
| identity provider is not Entra | `UNAUTHENTICATED` |
| object id or tenant id missing | `UNAUTHENTICATED` |
| wrong tenant | `UNAUTHENTICATED` |

Offline tests: `uv run pytest -q tests/test_identity.py tests/test_function_app.py`. **Actual:** 18 passed
([`pytest-identity`](evidence/captures/pytest-identity.json)).

## Step 4: the spoofing matrix (live)
```bash
MCP_TOKEN=$(az account get-access-token --scope "api://$APP_ID/user_impersonation" --query accessToken -o tsv)
npx --prefix scripts/inspector mcp-inspector --cli "https://$FUNC_APP.azurewebsites.net/runtime/webhooks/mcp" \
  --transport http --header "Authorization: Bearer $MCP_TOKEN" --method tools/call --tool-name get_caller_identity
```

| # | Request | Expected | Actual (evidence) |
|---|---|---|---|
| 1 | no token | 401 with `WWW-Authenticate` (scope + resource metadata) | 401 ([`spoof-no-token`](evidence/captures/spoof-no-token.json)) |
| 2 | forged `X-MS-CLIENT-PRINCIPAL` (another user + `DevOps.Approver`), no token | 401 | 401 ([`spoof-forged-principal-no-token`](evidence/captures/spoof-forged-principal-no-token.json)) |
| 3 | the Episode 6 function key only | 401: a key is not an identity | 401 ([`spoof-function-key-only`](evidence/captures/spoof-function-key-only.json)) |
| 4 | a valid token for **another audience** (Azure Resource Manager) | 401 | 401 ([`spoof-wrong-audience-token`](evidence/captures/spoof-wrong-audience-token.json)) |
| 5 | protected resource metadata | the authorization server and scope | as expected; tenant id masked in the evidence ([`protected-resource-metadata`](evidence/captures/protected-resource-metadata.json)) |
| 6 | valid token: `tools/list` | 4 tools | as expected ([`inspector-tools-list-token`](evidence/captures/inspector-tools-list-token.json)) |
| 7 | valid token: `get_caller_identity` | pseudonymous actor, client app = Azure CLI, no roles | as expected ([`identity-valid-token`](evidence/captures/identity-valid-token.json)) |
| 8 | valid token **plus** the forged header from row 2 | the **real** caller; the forged user and role are ignored | the same actor as row 7, `roles: []` ([`identity-valid-token-forged-principal`](evidence/captures/identity-valid-token-forged-principal.json)) |
| 9 | valid token: a diagnostics tool | normal result | as expected ([`health-with-token`](evidence/captures/health-with-token.json)) |

Row 8 is the trusted identity chain at work. The platform replaced the caller-sent `X-MS-CLIENT-PRINCIPAL` with the validated
one. The tool's own `WEBSITE_AUTH_ENABLED` check covers the case where someone deploys the same code **without**
authentication in front of it.

## Step 5: roles come from Entra
Assign the role to yourself on **your** API's service principal (Enterprise applications → your app → Users and groups, or
Graph `POST /servicePrincipals/<sp id>/appRoleAssignedTo`). Then request a **new** token:

```bash
MCP_TOKEN=$(az account get-access-token --scope "api://$APP_ID/.default" --query accessToken -o tsv)
```
- **Expected:** `roles: ["DevOps.Approver"]`.
- **Actual:** as expected, same actor ([`identity-after-role-assignment`](evidence/captures/identity-after-role-assignment.json)).

The same role in a forged header (row 8) changed nothing. Only Entra can grant it.

## Troubleshooting
These are real problems from building this episode.

| Symptom | Likely cause | Diagnose | Fix | Verify |
|---|---|---|---|---|
| Role assigned, but `roles` is still empty | the CLI returned a **cached** token issued before the assignment | decode the token's claims locally (never paste a token into a website) | request a token for a different scope string, such as `api://<app>/.default`, or wait for expiry | `get_caller_identity` shows the role |
| 401 with a valid-looking token | wrong audience (for example an Azure Resource Manager token), a v1 token for a v2 issuer, or a client app that is not allowed | check `aud`, `iss`, `azp` in the claims | `--scope api://<app id>/user_impersonation`; `requestedAccessTokenVersion: 2`; add the client to `allowedApplications` | `tools/list` succeeds |
| `AADSTS65001` consent required | the client is not pre-authorized for the scope | the app's **Expose an API** page | pre-authorize the client (Step 1) or grant consent | token issued |
| `Insufficient privileges` creating the app | the tenant does not let users register applications | ask your administrator | use a tenant where you may, or have an admin create it | `az ad app show` |
| `get_caller_identity` returns `UNAUTHENTICATED` behind a working 200 | authentication was turned off, or the code runs locally | `az webapp auth show` | redeploy with `authClientId` | the actor is returned |

## Exercise
[`exercises/07`](../../exercises/07/README.md): role-based authorization from the validated principal, with `FORBIDDEN`
versus `UNAUTHENTICATED`. Solution: [`solutions/07`](../../solutions/07/) (tested).

## Cleanup
Delete your resource group (Episode 6), **and** your own app registration by its object id. Deleting the application also
removes its service principal and role assignments.
```bash
az ad app delete --id "$APP_OBJ"
az ad app show --id "$APP_OBJ"      # expected: an error saying the resource does not exist
```
Deleted applications stay restorable for 30 days. To remove yours immediately, delete **only your own object id** from
deleted items: `az rest --method delete --url https://graph.microsoft.com/v1.0/directory/deletedItems/$APP_OBJ`.

## Official documentation
- App Service authentication and the `X-MS-CLIENT-PRINCIPAL` header: https://learn.microsoft.com/azure/app-service/configure-authentication-user-identities
- Azure Functions MCP extension: https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp
- Microsoft identity platform access tokens: https://learn.microsoft.com/entra/identity-platform/access-tokens
- MCP authorization (specification 2026-07-28): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
