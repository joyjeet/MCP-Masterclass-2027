# Exercise 09: a governance lint for your gateway configuration

**Goal:** catch the configuration mistakes that would silently open an MCP server, before anything is deployed.

1. Start from tag `ep09-end`. Read `infrastructure/apim/main.bicep`, `openapi-diagnostics.json` and `policies/*.xml`.
2. Write `lint(root)` that returns a list of problems (empty = OK). It must flag:
   - a generated MCP tool (`apis/tools`) whose `operationId` names an operation that is not in the OpenAPI file;
   - an MCP API (`type: 'mcp'`) whose policy has no `rate-limit-by-key`;
   - an API with `subscriptionRequired: false` whose policy has no `validate-azure-ad-token`;
   - a policy that sets `X-Course-User` without `exists-action="override"` (a client could then supply its own);
   - a backend call that forwards the client's `Authorization` header instead of using `authentication-managed-identity`.
3. Test it against the real files (expect no problems) **and** against mutated copies (expect each problem above).
4. Explain what a lint like this cannot prove: it reads configuration; it does not show what the deployed gateway does.
   That is what the live checks in `episodes/10-table-storage/CAPSTONE.md` are for.

Solution: `solutions/09/` (tested offline, runs in CI).
