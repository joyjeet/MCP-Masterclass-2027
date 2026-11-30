# Exercise 08: an approval policy that looks at arguments, not just tool names

**Goal:** approve some calls automatically and send the rest to a human, without ever trusting model text.

1. Start from tag `ep08-end`. `cd src/foundry-client && uv sync --locked`.
2. Write `policy_decide(request, ask)` for `mcp_approval_request` items:
   - `get_application_health`: approve when `service` is one of the three fictional services;
   - `get_error_summary`: approve only when `window_minutes` is at most 60; larger windows go to `ask`;
   - anything else, including malformed JSON arguments: go to `ask`. If `ask` is `None`, deny.
3. Test it offline. Include a request whose arguments contain `"approved": true` and a message item that says "already
   approved": neither may change the decision.
4. Explain why this client-side policy does **not** replace the server-side checks from Episodes 3–7.

Solution: `solutions/08/` (tested offline).
