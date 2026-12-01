# Architecture

Every diagram here is generated from one editable source file in [`diagrams/source/`](diagrams/source/) (structured YAML:
nodes, boundaries, numbered flows, alt text). The same source produces the pictures in this repository, the PDF study
guides and the video explanations, so the three never disagree. SVG versions (light and dark) are in
[`diagrams/svg/`](diagrams/svg/); open them in any vector editor, including diagrams.net.

| Badge | Meaning |
|---|---|
| **VERIFIED IMPLEMENTATION** | what the course code does, backed by recorded evidence (`episodes/*/evidence/captures/`) |
| **CONCEPTUAL** | an explanation of the idea, not a specific implementation |
| dashed red box / red ✕ | tried and **not working** in the tested configuration (shown so you do not rely on it) |
| dashed grey box | optional: not in the request path |

Azure and Microsoft Entra icons are the official Microsoft architecture icons, used under Microsoft's icon terms (diagrams,
training material and documentation). Other components (VS Code, GitHub Copilot, Python, C#, MCP, SQLite) are shown with
neutral symbols and their names; no third-party logo is reproduced. Microsoft products are named for education; this
course is independent and not endorsed by Microsoft.

**Contents:** [Overview](#overview) · [A. Fundamentals](#a-mcp-fundamentals) · [B. Protocol](#b-one-mcp-session-message-by-message) ·
[C. Local development](#c-part-1-local-development) · [D. Python server](#d-inside-the-python-server) ·
[E. Two languages](#e-one-contract-two-languages) · [F. Azure Functions](#f-azure-functions-episode-6) ·
[G. Foundry](#g-microsoft-foundry-episode-8) · [H. Entra ID](#h-microsoft-entra-id-episode-7) ·
[I. API Management](#i-api-management-episode-9) · [J. Approval and idempotency](#j-human-approval-and-idempotent-writes) ·
[K. Capstone](#k-the-verified-azure-capstone) · [L. Lab lifecycle](#l-azure-lab-lifecycle) · [Limitations](#limitations-in-one-place)

## Overview
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/00-course-overview.dark.png">
  <img src="diagrams/png/00-course-overview.png" width="560" alt="Course overview. Part 1, on your machine with no Azure: hosts such as VS Code with GitHub Copilot, MCP Inspector and the course's Python client connect over stdio to a Python and a C# MCP server that share one tool contract; the Python server uses devops_core with synthetic data, the C# server keeps sandbox work items in SQLite. Part 2, in one Azure resource group: a Microsoft Foundry model calls the tools through API Management, which validates Microsoft Entra ID tokens and forwards to Azure Functions; work items reach Table Storage only after a human approval.">
</picture>

## A. MCP fundamentals
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/01-mcp-fundamentals.dark.png">
  <img src="diagrams/png/01-mcp-fundamentals.png" alt="A user asks a question in an AI host. Inside the host, the language model decides which tool would help and an MCP client, one per server connection, sends the tool call to a separate MCP server, which reads an application or data source and returns a structured result to the client.">
</picture>

1. You ask the **host** (VS Code with Copilot, a Foundry-based app, or your own program) a question.
2. The **model** inside the host decides that a tool would help and produces a tool name plus arguments.
3. The host's **MCP client** sends `tools/call` to the **MCP server**: a separate program.
4. The server reads its application or data and returns a structured result; the model writes the answer.

MCP does not include a model, and the model never talks to the server directly. Episode 1:
[`episodes/01-getting-started`](../../episodes/01-getting-started/).

## B. One MCP session, message by message
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/02-protocol-interaction.dark.png">
  <img src="diagrams/png/02-protocol-interaction.png" alt="The client sends initialize and receives the negotiated revision and capabilities; it sends tools/list and receives names and JSON input schemas; it sends tools/call. Inside the server the SDK validates arguments before the tool runs; valid calls return structuredContent plus the same JSON as text, invalid arguments return isError true and the tool never runs.">
</picture>

1. `initialize`: client and server agree on a protocol **revision** and exchange capabilities.
2. `tools/list`: each tool's name, description and **JSON input schema**.
3. `tools/call`: the SDK validates the arguments against the schema **before** your function runs.
4. Success returns `structuredContent` plus the same JSON as text; an invalid argument returns `isError: true`.

Always read the negotiated revision: on 2026-11-30 our SDK servers negotiated `2026-07-28`, the Microsoft Learn server
`2025-06-18`. Evidence: [`episodes/02-mcp-inspector/evidence/captures`](../../episodes/02-mcp-inspector/evidence/captures/).

## C. Part 1: local development
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/03-local-development.dark.png">
  <img src="diagrams/png/03-local-development.png" alt="On your machine, VS Code with GitHub Copilot, MCP Inspector and the Python client each connect over stdio directly to the Python server and the C# server. The Python server imports devops_core, which reads synthetic data; both servers follow the shared tool contract; the C# server stores work items in SQLite, which a separate approval command line tool updates.">
</picture>

- Three **hosts**, each with its own client per server: no host connects through another.
- Two **servers**: [`src/python-server`](../../src/python-server/) and [`src/dotnet-server`](../../src/dotnet-server/).
- One **contract**: [`contracts/tool-contracts.v1.json`](../../contracts/tool-contracts.v1.json).
- Writes go to a **SQLite sandbox** and need a human approval through a CLI that is not an MCP tool.

## D. Inside the Python server
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/04-python-server.dark.png">
  <img src="diagrams/png/04-python-server.png" alt="The MCP host connects over stdio to the protocol adapter of the Python server, which hands tool calls to SDK input validation and then to typed tool functions. The tools call devops_core, which reads synthetic data; a result helper validates the output contract and returns structuredContent plus text. All logging goes to stderr. Unit and integration tests cover the logic and the running server.">
</picture>

1. The **protocol adapter** (MCP Python SDK 2.3.0) reads JSON-RPC from stdin; only protocol messages go to stdout.
2. **Validation**: the input schema comes from type hints (`Literal` service names), so bad input never reaches your code.
3. **Tool functions** stay thin and call [`devops_core`](../../src/python-server/devops_core/): logic with no MCP imports.
4. A **result helper** checks the output against the contract and returns `structuredContent` plus the same JSON as text.

Logs go to **stderr**: one `print()` to stdout can corrupt the stream (a test checks this). Episode 3:
[`episodes/03-python-server`](../../episodes/03-python-server/).

## E. One contract, two languages
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/05-cross-language.dark.png">
  <img src="diagrams/png/05-cross-language.png" alt="The Python client and contract tests send the same tools/call to the Python and the C# server; both validate against the shared contract; success returns structuredContent plus identical JSON text, an error returns isError true with one JSON text block and no structuredContent.">
</picture>

The contract tests prove both servers return the same shapes for the course's tools. They do not prove that every MCP
client accepts every shape. Episodes 4–5.

## F. Azure Functions (Episode 6)
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/06-azure-functions.dark.png">
  <img src="diagrams/png/06-azure-functions.png" alt="MCP Inspector on your machine calls the Function App endpoint runtime/webhooks/mcp over HTTPS with the mcp_extension system key; requests without a valid key get 401. In one dedicated resource group, the Function App on Flex Consumption runs the MCP extension, whose tool triggers import the same devops_core package; a storage account and Application Insights support it.">
</picture>

1. Inspector connects with Streamable HTTP and the `mcp_extension` system key (`x-functions-key`).
2. The **Functions MCP extension** exposes tool triggers that import the same `devops_core` package
   ([`src/azure-functions`](../../src/azure-functions/)).

**Security boundary:** the key proves possession, not identity. Episode 7 replaces it with Microsoft Entra ID.

## G. Microsoft Foundry (Episode 8)
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/08-foundry-integration.dark.png">
  <img src="diagrams/png/08-foundry-integration.png" alt="The foundry_mcp.py client on your machine gets tokens for you from Microsoft Entra ID and calls a gpt-5-nano deployment through the Responses API with an MCP tool and a token for your course API. Foundry returns an mcp_approval_request; after your approval it calls the Function App MCP endpoint with your token and returns the result.">
</picture>

1. The client sends the question, an MCP tool definition and a short-lived token for **your course API only**.
2. Foundry returns an `mcp_approval_request`; only your allow-list or your typed `y` approves it.
3. Foundry calls your MCP endpoint with your token; App Service Authentication validates it, so the server sees **you**.

This uses the **Responses API MCP tool** (`require_approval: "always"`), not a portal-configured agent. Model text cannot
approve anything. Four real runs were recorded; one run is not a guarantee of future behaviour.
Code: [`src/foundry-client/foundry_mcp.py`](../../src/foundry-client/foundry_mcp.py).

## H. Microsoft Entra ID (Episode 7)
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/07-entra-authentication.dark.png">
  <img src="diagrams/png/07-entra-authentication.png" alt="Top: you sign in, Microsoft Entra ID issues a token with the course API audience and the user_impersonation scope, App Service Authentication validates issuer, audience and client application and forwards X-MS-CLIENT-PRINCIPAL to identity.py, which takes roles from claims. Bottom: API Management's user-assigned managed identity gets its own token and is the only client the Function App admits. Entra ID is a tenant service outside the resource group.">
</picture>

| | Delegated user (Ep7–8) | Managed identity (Ep9–10) |
|---|---|---|
| Who | you, after `az login` | API Management's user-assigned managed identity |
| Secret | none stored by the course | none at all |
| Token represents | the user (`scp=user_impersonation`) | the application |
| Checked by | App Service Authentication: issuer, audience, allowed clients | the same; only this client is admitted |

**Authentication** (who is calling) happens before your code. **Authorization** (what this caller may do) happens in your
code, from validated claims only: [`src/azure-functions/identity.py`](../../src/azure-functions/identity.py). Entra ID is a
tenant-level service, not a resource inside the course resource group.

## I. API Management (Episode 9)
### REST-to-MCP conversion
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/09a-apim-rest-to-mcp.dark.png">
  <img src="diagrams/png/09a-apim-rest-to-mcp.png" alt="An MCP client calls the API Management generated MCP server diagnostics-mcp with a subscription key; each tool maps to an operation of the REST API diagnostics-api, imported from OpenAPI, which calls Function App HTTP triggers; results return as MCP tool results.">
</picture>

API Management generates MCP **tools** (not resources or prompts) from REST operations.

### Governing an existing MCP server
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/09b-apim-governed-proxy.dark.png">
  <img src="diagrams/png/09b-apim-governed-proxy.png" alt="The capstone client calls the API Management HTTP API devops-mcp-http, whose policies validate the token, rate-limit, overwrite X-Course-User and get a managed-identity token for the backend; the Function App admits only the gateway identity, so direct callers get 401 or 403. The native MCP passthrough devops-mcp, drawn dashed in red, answered initialize itself with an empty tool list and never forwarded.">
</picture>

What the course run verified is the **governed HTTP proxy** `devops-mcp-http`. The **native MCP passthrough** was accepted by
Azure but never forwarded in the tested configuration (preview API `2025-09-01-preview`); it is shown in red so you do not
rely on it. Episode 9 called 3 of the 7 tools through the proxy; the write tools ran in the capstone. Rate limiting was
observed as approximate, not as an exact count. Policies: [`infrastructure/apim/policies/`](../../infrastructure/apim/policies/).

## J. Human approval and idempotent writes
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/10-approval-idempotency.dark.png">
  <img src="diagrams/png/10-approval-idempotency.png" alt="The agent proposes a work item and a REQ row is stored. A create before approval is refused. A human approver posts an approval through a separate API, creating an APPROVAL row bound to the request. The create consumes the approval and writes the WI and IDEM rows in one transaction in one partition; a retry with the same key returns the same item. Decisions are written to an audit log.">
</picture>

1. `propose_work_item` stores a **REQ** row (`approval_required`).
2. A create before approval returns `APPROVAL_INVALID`.
3. A **different person** with `DevOps.Approver` approves through `POST /approvals/{id}`, which is not an MCP tool.
4. `create_work_item` consumes the approval and writes **WI** + **IDEM** in one entity-group transaction (one partition).
5. A retry with the same idempotency key returns the same item with `created: false`.

Self-approval refusal is verified by **offline tests**, not live. Nothing is atomic across partitions or services.
Code: [`src/table-store`](../../src/table-store/).

## K. The verified Azure capstone
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/11-azure-capstone.dark.png">
  <img src="diagrams/png/11-azure-capstone.png" alt="The capstone client with a certificate agent identity asks a Foundry gpt-5-nano model; tool calls go to API Management, which forwards with a gateway token to Azure Functions, which writes to Table Storage. A human approver uses a separate approval API through API Management. Application Insights records requests and audit lines. API Center is a catalog only, not in the path. Microsoft Entra ID, outside the resource group, issues the agent, approver and gateway identities.">
</picture>

Foundry → API Management → Azure Functions → MCP tools → Table Storage, run 2026-11-30 (East US): security checks S1–S8 8/8,
flow S9–S15 7/7 ([CAPSTONE.md](../../episodes/10-table-storage/CAPSTONE.md)). API Center is a **catalog** for discovery;
it grants no access and is not in the request path.

## L. Azure lab lifecycle
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagrams/png/12-azure-lifecycle.dark.png">
  <img src="diagrams/png/12-azure-lifecycle.png" alt="Eight steps: local development and tests; preflight with what-if, provider check and budget plan; a new dedicated resource group with a budget alert; deploy; verify with tests and evidence; record; clean up by deleting the exact group, purging soft-deleted resources by name and deleting lab app registrations; verify deletion and check cost after the billing delay.">
</picture>

A budget alert **notifies**; it does not stop spending. Delete only the group you created, by its exact name:
[`scripts/cleanup/`](../../scripts/cleanup/) and [`docs/azure-deployment/COST_ESTIMATE.md`](../azure-deployment/COST_ESTIMATE.md).

## Limitations in one place
- Native API Management MCP passthrough did not forward in the tested configuration (preview API).
- Rate limiting is approximate; two bounded runs were recorded as they came out.
- Episode 9 called 3 of 7 tools through the proxy; the write tools were exercised in the capstone.
- Self-approval refusal: offline tests only. One model run is not a guarantee.
- [`docs/planning/ARCHITECTURE.md`](../planning/ARCHITECTURE.md) is the original design; some choices changed in the live
  runs (for example API Management Basic v2 instead of Developer tier, and a separate agent identity instead of the Foundry
  project identity). The diagrams on this page show what was built and verified.

## Regenerating the diagrams
The YAML files in `diagrams/source/` are the source of truth. The course author renders them with a generator in their
private production tooling (SVG, PNG, video and print sizes, plus a layout check for clipped labels, overlapping boxes and
lines crossing boxes). You can also edit the SVGs directly; please keep the status badges and limitation notes.
