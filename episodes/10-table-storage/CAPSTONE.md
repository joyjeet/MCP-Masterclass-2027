# Episode 10 capstone: Foundry → API Management → Azure Functions → MCP tools + Table Storage

The capstone joins everything: a Microsoft Foundry model calls MCP tools through API Management. The tools run in Azure
Functions and write sandbox work items to Table Storage. **A human approves every write**, using a separate HTTP API that
the agent cannot call.

```
 Foundry model (gpt-5-nano) ──MCP tool calls, token of the AGENT identity──▶ API Management  devops-mcp
                                                                              │ validate-azure-ad-token (audience, client app)
                                                                              │ rate-limit-by-key (per caller)
                                                                              │ X-Course-User := claims of the VALIDATED token
                                                                              │ authentication-managed-identity (gateway identity)
 You (Azure CLI, DevOps.Approver) ──POST /approvals/{id}──▶ approvals-api ──▶ ▼
                                                              Azure Functions (Easy Auth admits ONLY the gateway identity)
                                                                              │ propose / create / get work item
                                                                              ▼
                                                              Table Storage, one partition: REQ | APPROVAL | WI | IDEM rows
```

## Identities (all created for the lab, deleted at cleanup)
| Who | How it authenticates | App role on the course API |
|---|---|---|
| the **agent** (tool caller) | app registration `mcp-masterclass-2027-agent-<run>` with a **certificate** credential (private key stays on your machine) | `DevOps.Requester` (application) |
| **you**, the human approver | Azure CLI sign-in | `DevOps.Approver` (user) |
| the **gateway** | user-assigned managed identity of API Management | none; it is the only caller the Function App admits |

Why a separate agent identity? A function key, or your own token reused by the agent, would say nothing about *which*
caller acted. With two identities, the audit trail shows the agent created the item and a different person approved it.

## Why the gateway can be trusted with the user's identity, and nobody else can
- Easy Auth on the Function App lists **only the gateway's client id** in `allowedApplications`. A token from anyone
  else, even a valid token for the right audience, is refused before the code runs (`401`), and the code refuses again
  if the caller is not the gateway (`403 BACKEND_BYPASS`).
- The gateway **overwrites** `X-Course-User` with claims from the token it validated. A client that sends its own
  `X-Course-User` or `X-MS-CLIENT-PRINCIPAL` header gets those values replaced (test S4).
- The code never trusts `approved=true` from a model: approval is a row written only by `POST /approvals/{id}`, which
  requires the `DevOps.Approver` role, refuses self-approval and is consumed by exactly one create.

## Not atomic across partitions
All rows for one tenant live in one partition, so "consume approval + write work item + write idempotency key" is one
[entity group transaction](https://learn.microsoft.com/rest/api/storageservices/performing-entity-group-transactions).
Nothing here is atomic across partitions or across services; see the Episode 10 README.

## Prompt injection
The tools return synthetic data labelled as untrusted, and the model's output is shown to a human. Labelling text as
untrusted does **not** prevent prompt injection. What limits the damage is that the agent has no role that can approve,
and every write needs a human approval that the model cannot produce.

## Run it
```bash
cd src/foundry-client
export APIM_GATEWAY=https://apim-mcpcourse$SUFFIX.azure-api.net FUNC_HOST=func-mcpcourse$SUFFIX.azurewebsites.net \
       API_APP_ID=$APP_ID TABLE_ENDPOINT=https://stmcpcourse$SUFFIX.table.core.windows.net \
       FOUNDRY_ENDPOINT=https://ais-mcpcourse$SUFFIX.openai.azure.com/openai/v1/ FOUNDRY_DEPLOYMENT=gpt-5-nano \
       COURSE_AGENT_TENANT_ID=<tenant> COURSE_AGENT_CLIENT_ID=<agent app id> COURSE_AGENT_CERT_PATH=~/agent-cert.pem
uv run python capstone_e2e.py security     # S1-S8
uv run python capstone_e2e.py flow         # S9-S15
```

| Id | What it proves |
|---|---|
| S1 | no token → `401` at the gateway |
| S2 | a token for another audience → `401` |
| S3 | the agent's identity reaches the tool as validated by the gateway |
| S4 | forged `X-Course-User` / `X-MS-CLIENT-PRINCIPAL` headers are ignored |
| S5 | authorized tool execution |
| S6 | insufficient permission: the approver cannot propose (`FORBIDDEN`) |
| S7 | the agent cannot reach the human approval API (`401`) |
| S8 | every direct call to the Function App (bypassing the gateway) is refused |
| S9 | Foundry → gateway → Functions: the model proposes a work item |
| S10 | create before approval → `APPROVAL_INVALID` |
| S11 | a human approves through the gateway |
| S12 | Foundry creates the approved work item → `created: true` |
| S13 | retry with the same idempotency key → same item, `created: false` |
| S14 | a second create with a new key → `APPROVAL_INVALID` (approval consumed) |
| S15 | the rows read **directly** from Table Storage match: agent created, human approved, approval consumed |

Self-approval (the same identity proposing and approving) is covered by the offline tests: in the lab, the human has no
Requester role and the agent has no Approver role, so it cannot be set up live without granting both roles to one identity.

ACTUAL_RESULTS_PLACEHOLDER
