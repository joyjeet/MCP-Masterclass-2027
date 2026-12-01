# Chapter 9: Govern MCP with API Management and API Center

_A gateway enforces the rules; a catalog only records what exists_

**Study guide (PDF):** [MCP_09_APIM_API_Center_Study_Guide.pdf](../pdf/MCP_09_APIM_API_Center_Study_Guide.pdf) · **Lab folder:** [episodes/09-api-management](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/09-api-management) · tags `ep09-start` → `ep09-end`

## Learning objectives
1. Distinguish API Management's REST-to-MCP generated servers (tools only) from governing an existing MCP server, and state which governing path the course run verified.
2. Protect a generated MCP server with a subscription key and a rate-limit-by-key policy, and interpret a bounded 429 test whose counts are approximate.
3. Configure the governed HTTP proxy devops-mcp-http with validate-azure-ad-token, rate-limit-by-key, an overwritten X-Course-User header and authentication-managed-identity, and switch the backend so it admits only the gateway identity.
4. Register the MCP server in Azure API Center and explain why a catalog entry neither grants nor enforces access.
5. Apply the cost and cleanup rules for an hourly-billed gateway: same-day deletion of your own resource group and purge of the soft-deleted instance by exact name.

![REST to MCP: API Management generates MCP tools from operations of an imported REST API.](../../architecture/diagrams/png/09a-apim-rest-to-mcp.png)

_REST to MCP: API Management generates MCP tools from operations of an imported REST API._

![Governing the existing server: the verified HTTP proxy devops-mcp-http. The native passthrough devops-mcp is drawn dashed in red because it did not forward.](../../architecture/diagrams/png/09b-apim-governed-proxy.png)

_Governing the existing server: the verified HTTP proxy devops-mcp-http. The native passthrough devops-mcp is drawn dashed in red because it did not forward._

## Concepts

### Two different MCP features in API Management

- **REST API to MCP server.** API Management *generates* MCP tools from operations of a REST API you imported.
  A generated server exposes **tools only**: no resources and no prompts.
- **Existing MCP server.** API Management sits in front of an MCP server you already run and applies policies to
  it: authentication, rate limits, identity forwarding.

MCP servers in API Management need a supported tier (Developer, Basic, Standard, Premium and the v2 tiers; not
Consumption, not workspaces) and the preview ARM API version `2025-09-01-preview`, so property names can change.

### What the native passthrough did, and what the course uses

The native passthrough `devops-mcp` (type `mcp`) was accepted by Azure Resource Manager and the gateway validated
tokens for it, but in the tested configuration it **never forwarded** to the Function App: it answered `initialize`
itself (serverInfo "Azure API Management") and returned an empty tool list. Two other request shapes behaved the
same. Treat it as not working until you have checked it again.

The verified path is `devops-mcp-http`, an ordinary HTTP API with `POST`, `GET` and `DELETE` on `/mcp` and the
**same policy**. Streamable HTTP is ordinary HTTP on one URL, so a regular API can carry it; through it the
Function App's own server answers.

### A policy in four lines of intent

`devops-mcp.xml` does four things, in order:
1. `validate-azure-ad-token`: tenant, audience (`api://<app id>` and the bare app id, because v2.0 tokens carried the bare id) and allowed client applications;
2. `rate-limit-by-key`: per caller, keyed on the `oid` claim of the **validated** token;
3. `set-header X-Course-User` with `exists-action="override"`: claims from the validated token replace anything the client sent;
4. `authentication-managed-identity`: a fresh token for the backend as the gateway's user-assigned identity.

### Nobody bypasses the gateway

In gateway mode the Function App's App Service Authentication lists **only the gateway's client id** in
`allowedApplications`, so a valid token from anyone else is refused before code runs. `identity.py` checks the
same thing again (`COURSE_GATEWAY_CLIENT_ID`) and refuses any other caller as `BACKEND_BYPASS`. Only then does it
read the end user from `X-Course-User`, which the gateway always overwrites.

### Rate limits are approximate

The `rate-limit-by-key` documentation states that, because throttling is distributed, rate limiting is never
completely accurate. Design for "roughly N per window", test with a bounded number of requests, and never write a
retry loop that hammers the gateway.

### API Center is a catalog

Azure API Center records **that** an MCP server exists, who owns it, which environment it runs in, its lifecycle
stage and its runtime URL. Calls never pass through API Center; it does not proxy, authenticate, authorize or
rate-limit anything. Those are API Management's job.

## Lab steps (summary)

1. **Preflight: providers, budget and cost** — Confirm the providers are registered and that you can delete everything the same day.
2. **Deploy API Management and the generated MCP server** — Deploy the gateway, the imported REST API and the MCP server generated from two of its operations.
3. **REST to MCP with a subscription key** — Call the generated MCP server through the gateway and inspect its capabilities.
4. **A bounded rate-limit test** — Observe 429 from a 5-per-60-seconds limit without looping.
5. **Why not the native passthrough** — Read the passthrough definition and the recorded behaviour so you do not rely on it.
6. **The governed HTTP proxy and its policy** — Read the policy line by line and the HTTP API that carries Streamable HTTP to the Functions endpoint.
7. **Gateway mode: the backend admits only the gateway** — Redeploy the Function App so App Service Authentication and identity.py accept only the gateway's managed identity.
8. **Security checks through the gateway** — Run the bounded security harness S1-S8 against devops-mcp-http.
9. **Register the server in Azure API Center** — Create the catalog entry, its version and deployment, then read it back.
10. **Monitoring and same-day cleanup** — Find gateway requests in Application Insights, then delete everything you created today.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-09-Q1** (mcq, easy) What does an MCP server that API Management generates from a REST API expose?
- A. Tools, resources and prompts derived from the OpenAPI description.
- B. Tools only, one per selected operation.
- C. Resources only, one per GET operation.
- D. Whatever the backend MCP server exposes.

**MCP-09-Q2** (true false, easy) In the course's tested configuration, the native MCP passthrough devops-mcp did not forward tool calls to the Function App.
- A. True
- B. False

**MCP-09-Q3** (predict output, medium) A policy allows 5 calls per 60 seconds per subscription. A bounded test sends 9 requests quickly. Which outcome is consistent with the documented behaviour?
- A. Roughly 5 succeed (for example 5 or 6), the rest get 429, and a request after the window succeeds.
- B. Exactly 5 succeed and exactly 4 get 429, every time.
- C. All 9 succeed, because limits apply only after a minute.
- D. The first 429 blocks the subscription until an administrator resets it.

**MCP-09-Q4** (security scenario, medium) A client with a valid agent token adds its own header X-Course-User claiming an approver identity. What reaches the backend?
- A. The client's header, because it arrived with a valid token.
- B. Both headers, and the backend picks the one with more roles.
- C. Nothing: the gateway returns 400 for duplicate identity headers.
- D. Only the X-Course-User the gateway built from the validated token; the client's value is overwritten.

**MCP-09-Q5** (configuration, medium) Which policy element gives the gateway its own token for the Function App backend?
- A. <authentication-managed-identity resource="api://{{course-api-app-id}}" client-id="{{course-gateway-client-id}}" />
- B. <validate-azure-ad-token>
- C. <set-header name="Authorization" exists-action="skip">
- D. <rate-limit-by-key>

**MCP-09-Q6** (architecture, easy) Where does Azure API Center sit in the request path of an MCP tool call?
- A. In front of API Management, checking tokens.
- B. Between API Management and the Function App, applying rate limits.
- C. Nowhere: it is a catalog that records the server, its owner, environment and runtime URL.
- D. Inside the Function App as an extension.

**MCP-09-Q7** (identify error, medium) After gateway mode is on, a learner calls the Function App's MCP endpoint directly with a valid token for api://<app id> from the Azure CLI and gets 403. What is wrong?
- A. The token has expired.
- B. Nothing: in gateway mode the backend admits only the gateway's client id, so direct calls are refused by design.
- C. The function key is missing.
- D. API Center has not approved the call.

**MCP-09-Q8** (mcq, easy) Which plan for API Management Basic v2 in this lab matches the course's cost rules?
- A. Leave it running for a week; a budget alert will stop it if costs rise.
- B. Delete every resource group whose name contains mcp.
- C. Scale it to zero units instead of deleting it.
- D. Delete your own resource group by its exact name the same day, then purge the soft-deleted instance you named.

**MCP-09-Q9** (architecture, hard) After putting the governed proxy devops-mcp-http in front of your Functions MCP endpoint, a tester calls the Function App URL directly with a valid user token, and the call succeeds. What is missing?
- A. Gateway mode on the backend (COURSE_GATEWAY_CLIENT_ID), so the Function App admits only the gateway's managed identity and direct calls that skip the gateway are refused.
- B. A higher rate limit on the gateway.
- C. Registering the server in API Center.
- D. A subscription key on the generated REST server.

**MCP-09-Q10** (identify error, hard) A test sends exactly N+1 requests within one rate-limit window and asserts that request N+1 returns 429. It fails intermittently. What is the right fix?
- A. Raise N until the test passes.
- B. Rate-limit counters are approximate; send a bounded number of requests, assert roughly N accepted, and wait for the window to reset between runs.
- C. Retry the test until it passes.
- D. Remove the rate limit from the policy.

## Exercise: A governance lint for your gateway configuration

Start from tag `ep09-end`. Read `infrastructure/apim/main.bicep`, `openapi-diagnostics.json` and `policies/*.xml`.
Write `lint(root)` that returns a list of problems (empty means OK). It must flag:
- a generated MCP tool whose `operationId` names an operation that is not in the OpenAPI file;
- an MCP API (`type: 'mcp'`) whose policy has no `rate-limit-by-key`;
- an API with `subscriptionRequired: false` whose policy has no `validate-azure-ad-token`;
- a policy that sets `X-Course-User` without `exists-action="override"`;
- a backend call that forwards the client's `Authorization` header instead of using `authentication-managed-identity`.

Test it against the real files (expect no problems) and against mutated copies (expect each problem). Then explain
what a lint cannot prove. This exercise runs entirely offline; no Azure resources are needed.

Hints:
1. Split main.bicep into resource blocks by matching braces after each resource line.
2. Map each apis/policies block to its parent API and the loadTextContent file it reads.
3. Collect OpenAPI operationIds from every path and method.

Verify: `cd src/foundry-client && uv sync --locked && uv run pytest -q ../../solutions/09`

- Starter: [exercises/09/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/09/README.md)
- Test: [solutions/09/test_gateway_lint.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/09/test_gateway_lint.py)
- Solution: [solutions/09/gateway_lint.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/09/gateway_lint.py)
- Finished chapter code: tag [`ep09-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep09-end)

## Completion checklist
- [ ] I can explain the difference between a generated MCP server and governing an existing one.
- [ ] I can state that the native passthrough did not forward in the tested configuration and name the verified alternative.
- [ ] I can read devops-mcp.xml and explain each of its four steps.
- [ ] I can show at least one 429 from a bounded test and explain why the count is approximate.
- [ ] I can explain why a direct call to the backend is refused in gateway mode.
- [ ] I can explain what the API Center entry records and what it does not do.
- [ ] My API Management instance and resource group were deleted the same day.

## References
- [MCP server support in API Management](https://learn.microsoft.com/azure/api-management/mcp-server-overview)
- [Expose a REST API as an MCP server](https://learn.microsoft.com/azure/api-management/export-rest-mcp-server)
- [Expose and govern an existing MCP server](https://learn.microsoft.com/azure/api-management/expose-existing-mcp-server)
- [validate-azure-ad-token policy](https://learn.microsoft.com/azure/api-management/validate-azure-ad-token-policy)
- [rate-limit-by-key policy](https://learn.microsoft.com/azure/api-management/rate-limit-by-key-policy)
- [set-header policy](https://learn.microsoft.com/azure/api-management/set-header-policy)
- [authentication-managed-identity policy](https://learn.microsoft.com/azure/api-management/authentication-managed-identity-policy)
- [API Management soft-delete](https://learn.microsoft.com/azure/api-management/soft-delete)
- [Register and discover MCP servers in Azure API Center](https://learn.microsoft.com/azure/api-center/register-discover-mcp-server)
- [Azure API Center overview](https://learn.microsoft.com/azure/api-center/overview)
