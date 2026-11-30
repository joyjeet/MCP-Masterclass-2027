# API Management and API Center: configuration notes (Episodes 9–10)

## Versions used
| Item | Version | Why |
|---|---|---|
| `Microsoft.ApiManagement/service`, REST APIs, products, policies, named values | `2024-05-01` | generally available API version |
| MCP server resources: `apis` with `type: 'mcp'`, `apis/tools`, their policies | `2025-09-01-preview` | MCP servers need **2025-09-01-preview or later**; a preview version, so property names may change |
| `Microsoft.ApiCenter/services/...` | `2024-03-01` | generally available API version |

## The two MCP shapes, side by side
| | REST → MCP (`diagnostics-mcp`) | Existing server (`devops-mcp-http`, governed HTTP proxy; see note) |
|---|---|---|
| Where the MCP server runs | inside API Management (generated) | your Function App |
| API type | `mcp` (2025-09-01-preview) | ordinary HTTP API, operations `POST/GET/DELETE /mcp` |
| Exposes | **tools only** | what the backend exposes (tools and resources; not prompts) |
| Tools defined by | `apis/tools` → `operationId: /apis/diagnostics-api/operations/<op>` | the backend's own `tools/list` |
| Inbound auth in this lab | subscription key (`Ocp-Apim-Subscription-Key`) | Microsoft Entra token (`validate-azure-ad-token`) |
| Rate limit | 5 calls / 60 s per subscription | 60 calls / 60 s per caller (`oid`) |
| Backend auth | managed identity token (the REST routes also require Easy Auth) | managed identity token |

**Native passthrough note (course run 2026-11-30):** the template also creates `devops-mcp`, the native MCP passthrough
(`type: 'mcp'` with `serviceUrl` + `mcpProperties`). The service required `endpoints` as a dictionary keyed by name
(`{ message: { uriTemplate: '/runtime/webhooks/mcp' } }`, contrary to the documented array), silently dropped
`transportType`, and then answered MCP itself with an empty tool list instead of forwarding. It is kept so you can
re-test it as the preview evolves; the course's governed path is `devops-mcp-http`.

## Policy files
| File | Applied to | Key elements |
|---|---|---|
| `policies/diagnostics-mcp.xml` | generated MCP server | `rate-limit-by-key` per subscription |
| `policies/diagnostics-api.xml` | REST API behind it | identity assertion `apim-subscription:<id>` (no user), `authentication-managed-identity` |
| `policies/devops-mcp.xml` | `devops-mcp-http` (and the native `devops-mcp`) | `validate-azure-ad-token` (audience, allowed client apps), `rate-limit-by-key` by `oid`, `X-Course-User` **overwritten** from the validated token, `authentication-managed-identity` |
| `policies/approvals-api.xml` | human approval HTTP API | `validate-azure-ad-token` for the Azure CLI client only, `required-claims` role `DevOps.Approver` |

## Why the backend trusts `X-Course-User` (and only from the gateway)
1. Easy Auth on the Function App lists **only** the gateway's managed-identity client id in `allowedApplications`.
2. The code (`identity.py`, gateway mode) checks the Easy Auth principal's `azp` equals `COURSE_GATEWAY_CLIENT_ID`
   before reading `X-Course-User`; otherwise `BACKEND_BYPASS` (403).
3. The gateway policy sets `X-Course-User` with `exists-action="override"` from the claims of the token it just
   validated, so whatever a client sends in that header is discarded.
A function key alone would not identify the original caller; neither would a header the client controls.

## API Center
API Center is a **design-time registry**: it records that the MCP server exists, its owner, lifecycle, environment and
runtime URL. It does not proxy traffic, validate tokens or enforce limits. The template registers the passthrough server
with `kind: 'mcp'`; see the Episode 9 README for what the course run's read-back showed.

## Cost
API Management Basic v2 is billed hourly while it exists (about $0.21/h in East US at the time of writing). Deploy, test
and delete the same day. Deleting the resource group soft-deletes the API Management instance. Purge **only your own**
instance by name: `az apim deletedservice purge --service-name apim-mcpcourse<suffix> --location <region>`.
