# Chapter 9: answers

**MCP-09-Q1** — B. Tools only, one per selected operation.

Generated servers expose tools only. The recorded capabilities were tools true, resources false, prompts false, with get-health and get-errors mapped from two operations.

**MCP-09-Q2** — False

It answered initialize itself with serverInfo Azure API Management and an empty tool list, and Application Insights showed no backend call. The verified path is the HTTP proxy devops-mcp-http with the same policy.

**MCP-09-Q3** — A. Roughly 5 succeed (for example 5 or 6), the rest get 429, and a request after the window succeeds.

Rate limiting is distributed and not completely accurate. The two recorded runs accepted 5 and 6 requests respectively, then returned 429, then 200 after the window.

**MCP-09-Q4** — D. Only the X-Course-User the gateway built from the validated token; the client's value is overwritten.

set-header with exists-action override replaces the value with claims from the jwt that validate-azure-ad-token produced. Check S4 recorded the forged header as ignored.

**MCP-09-Q5** — A. <authentication-managed-identity resource="api://{{course-api-app-id}}" client-id="{{course-gateway-client-id}}" />

authentication-managed-identity obtains a token for the named resource as the user-assigned identity and sends it to the backend, which admits only that client id. Forwarding the client's own Authorization header would defeat gateway mode.

**MCP-09-Q6** — C. Nowhere: it is a catalog that records the server, its owner, environment and runtime URL.

API Center is design-time inventory. It does not proxy, authenticate, authorize or rate-limit; API Management does those at runtime.

**MCP-09-Q7** — B. Nothing: in gateway mode the backend admits only the gateway's client id, so direct calls are refused by design.

allowedApplications now lists only the gateway identity, and identity.py refuses any other validated client as BACKEND_BYPASS. The recorded checks show direct calls refused with 401 or 403.

**MCP-09-Q8** — D. Delete your own resource group by its exact name the same day, then purge the soft-deleted instance you named.

Basic v2 is billed hourly from creation. Budget alerts notify but do not stop spending. Cleanup deletes only your dedicated group, by exact name after a tag check, and purges only the instance you name.

**MCP-09-Q9** — A. Gateway mode on the backend (COURSE_GATEWAY_CLIENT_ID), so the Function App admits only the gateway's managed identity and direct calls that skip the gateway are refused.

A gateway only governs traffic that passes through it. In gateway mode the backend accepts tokens only for the gateway identity, so direct calls fail with 401 or 403, which the chapter lists as expected. API Center is a catalog and enforces nothing.

**MCP-09-Q10** — B. Rate-limit counters are approximate; send a bounded number of requests, assert roughly N accepted, and wait for the window to reset between runs.

With a limit of 5 calls per 60 seconds, one course run accepted exactly 5 requests and a second accepted 6 before returning 429. The rate-limit-by-key documentation says: "Because of the distributed nature of throttling architecture, rate limiting is never completely accurate." Test the behaviour with bounded requests, not an exact count.
