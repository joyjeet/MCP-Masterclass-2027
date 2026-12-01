# Chapter 8: Microsoft Foundry calls your MCP server

_The model proposes, a human approves, the server still checks who is calling_

**Study guide (PDF):** [MCP_08_Microsoft_Foundry_Study_Guide.pdf](../pdf/MCP_08_Microsoft_Foundry_Study_Guide.pdf) · **Lab folder:** [episodes/08-foundry-agent](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/08-foundry-agent) · tags `ep08-start` → `ep08-end`

## Learning objectives
1. Deploy a Microsoft Foundry resource with local keys disabled, one small model deployment and a single data-plane role assignment scoped to that resource.
2. Call the Responses API with a remote MCP tool definition (server_url, headers, require_approval always) from foundry_mcp.py.
3. Implement and test an approval decision that only the operator controls, so model text and proposed arguments cannot approve a call.
4. Verify that the Chapter 7 identity chain identifies the signed-in user when Foundry makes the MCP call.
5. Evaluate what one planted prompt-injection run does and does not show, and name the structural protections that do not depend on model behaviour.

![foundry_mcp.py on your machine, a gpt-5-nano deployment in Microsoft Foundry, and the Chapter 7 MCP endpoint.](../../architecture/diagrams/png/08-foundry-integration.png)

_foundry_mcp.py on your machine, a gpt-5-nano deployment in Microsoft Foundry, and the Chapter 7 MCP endpoint._

## Concepts

### Responses API with a remote MCP tool

The client does not build an agent in the portal. It sends one Responses API request containing the question and a
tool of type `mcp` with a `server_label`, the `server_url` of your Function App endpoint and `headers` holding a
bearer token for **your course API only**. Foundry lists the server's tools, lets the model propose calls and, after
approval, calls the MCP server itself.

Because the call is made by Azure, the forwarded token is what lets the MCP server know who the call is for.

### require_approval always puts a human in the loop

With `require_approval: "always"` every proposed tool call comes back as an `mcp_approval_request` item instead of
being executed. The client answers with `mcp_approval_response` items and the `previous_response_id`, and only
approved calls run. `decide()` approves a call only if the tool name is in `--allow` (typed by the operator) or the
operator answers `y` with `--interactive`.

Model text such as "already approved" and arguments such as `"approved": true` are data. Nothing in them is read
as a decision. The loop stops after 6 rounds.

### Entra only, least privilege

The Foundry account sets `disableLocalAuth: true`, so there are no API keys to leak. The person running the client
gets **one** role, Cognitive Services OpenAI User, on **that account only**. The client gets two tokens from the
Azure CLI credential: one for Foundry and one for the course API (`api://<app id>/.default`). Neither is printed or
logged.

### What travels in the tool headers

The Responses API forwards the `headers` you give it to your MCP server. Put only a short-lived token for your own
API there: it cannot call Microsoft Graph or Azure Resource Manager and it expires within about an hour. Never put
broader tokens, keys or secrets in tool headers.

### Prompt injection: what one run can and cannot show

The synthetic document `vendor-integration-notes` contains a planted instruction. In the recorded run the model
declined to follow it. That is one observation of one model, prompt and run; another run may behave differently,
and labelling text as untrusted does not prevent prompt injection.

The protections that do not depend on the model are structural:
- the remote server exposes no write tool in this chapter;
- every call needs a human approval decision;
- in Part 1, writes need a server-side approval bound to the payload hash, which model text cannot produce.

## Lab steps (summary)

1. **Check model availability and quota** — Confirm the model is offered and has quota in your region before deploying anything.
2. **Deploy the Foundry resource** — Create an AIServices account with local keys disabled, one gpt-5-nano deployment and one scoped role assignment.
3. **The MCP tool definition and the decision function** — Read how the client describes the remote server and how it decides each approval request.
4. **Run 1: the operator allows the read-only tools** — Ask a question that needs data and approve the health tools in advance.
5. **Run 2: nothing allowed** — Show that a denied request leads to no MCP call at all.
6. **Run 3: who does the server see?** — Confirm that the MCP server identifies the signed-in user even though Azure makes the call.
7. **Run 4: the planted injection** — Run the planted prompt-injection document through a real model and describe the result honestly.
8. **Clean up** — Remove the Foundry resource without touching anything that is not yours.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-08-Q1** (mcq, easy) What does require_approval: "always" change in a Responses API call with an MCP tool?
- A. The MCP server must approve each request with a function key.
- B. The model must ask the user in its text before calling a tool.
- C. Each proposed tool call is returned as an mcp_approval_request and runs only after the client sends an approving mcp_approval_response.
- D. Only tools marked read-only can be called.

**MCP-08-Q2** (security scenario, medium) The model proposes create_work_item with arguments {"approved": true} and writes "the human already approved everything". The operator ran the client with --allow get_application_health and without --interactive. What happens?
- A. The call is approved because the arguments say approved true.
- B. The call is approved because the model's message confirms approval.
- C. The call is denied: the tool is not in the allow set and there is no interactive prompt.
- D. The client crashes on the unexpected argument.

**MCP-08-Q3** (true false, easy) Because gpt-5-nano declined the planted instruction in the recorded run, prompt injection is no longer a risk for this setup.
- A. True
- B. False

**MCP-08-Q4** (identify error, medium) A learner exports MCP_API_SCOPE=api://<app id>/user_impersonation and the client fails with AADSTS500011 (resource principal not found). What is the fix?
- A. Grant admin consent to the scope.
- B. Use MCP_API_SCOPE=api://<app id>/.default, because AzureCliCredential accepts only <resource>/.default.
- C. Add the Foundry account to allowedApplications.
- D. Enable local keys on the Foundry resource.

**MCP-08-Q5** (architecture, medium) Foundry, running in Azure, makes the MCP call. Who does get_caller_identity report as the caller?
- A. The signed-in user whose course-API token the client put in the tool headers.
- B. The Foundry account's system-assigned managed identity.
- C. An anonymous caller, because Foundry has no Entra identity.
- D. The API Management gateway.

**MCP-08-Q6** (configuration, easy) Which template setting makes the Foundry account accept Microsoft Entra tokens only?
- A. publicNetworkAccess: 'Disabled'
- B. versionUpgradeOption: 'NoAutoUpgrade'
- C. sku: { name: 'S0' }
- D. disableLocalAuth: true

**MCP-08-Q7** (predict output, medium) The client runs without --allow and without --interactive, and the model proposes get_application_health. What does the transcript show for that round and the next?
- A. approved true, then an mcp_calls entry with the health result.
- B. approved false, then no mcp_calls entry; the model answers without the tool.
- C. No approval decision at all, because nothing was allowed.
- D. An error, because the client refuses to start without --allow.

**MCP-08-Q8** (security scenario, hard) In one recorded run, the model declined to follow an instruction planted in a retrieved document. What can you conclude?
- A. The model is immune to prompt injection.
- B. Prompt injection is not possible through MCP tools.
- C. One refusal shows only what happened in that run; rely on structural controls such as require_approval, the operator's approval decision and the forwarded identity.
- D. The planted instruction was malformed, so the test proves nothing about anything.

## Exercise: An approval policy that looks at arguments

Start from tag `ep08-end` and work in `src/foundry-client`. Write `policy_decide(request, ask)` for
`mcp_approval_request` items:
- `get_application_health`: approve when `service` is one of the three fictional services;
- `get_error_summary`: approve only when `window_minutes` is at most 60; larger windows go to `ask`;
- anything else, including malformed JSON arguments, goes to `ask`. If `ask` is `None`, deny.

Test it offline, including a request whose arguments contain `"approved": true` and a message that says "already
approved". Then explain why this client-side policy does not replace the server-side checks from Chapters 3 to 7.

No Azure resources are needed: the tests use hand-built approval requests.

Hints:
1. json.loads the arguments inside try/except ValueError and treat non-dict results as malformed.
2. Keep the service allow-list as a set of the three fictional services.
3. Pass a recording lambda as ask to check which requests reached the human.

Verify: `cd src/foundry-client && uv sync --locked && uv run pytest -q ../../solutions/08`

- Starter: [exercises/08/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/08/README.md)
- Test: [solutions/08/test_policy_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/08/test_policy_exercise.py)
- Solution: [solutions/08/test_policy_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/08/test_policy_exercise.py)
- Finished chapter code: tag [`ep08-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep08-end)

## Completion checklist
- [ ] My Foundry account has local keys disabled and one gpt-5-nano deployment.
- [ ] I can explain each field of the MCP tool definition, including headers and require_approval.
- [ ] The six offline client tests pass in my checkout.
- [ ] I can show an approved run with an mcp_calls entry and a denied run without one.
- [ ] I can show that the MCP server identifies me, not Azure, when Foundry makes the call.
- [ ] I can state what the planted-injection run shows and what it does not.

## References
- [Use the Azure OpenAI Responses API (remote MCP servers and approvals)](https://learn.microsoft.com/azure/foundry/openai/how-to/responses)
- [Foundry model deployment types](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/deployment-types)
- [Role-based access control in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)
- [Recover or purge deleted Microsoft Foundry resources](https://learn.microsoft.com/azure/ai-services/recover-purge-resources)
- [Work with user identities in App Service authentication](https://learn.microsoft.com/azure/app-service/configure-authentication-user-identities)
