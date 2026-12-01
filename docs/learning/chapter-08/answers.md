# Chapter 8: answers

**MCP-08-Q1** — C. Each proposed tool call is returned as an mcp_approval_request and runs only after the client sends an approving mcp_approval_response.

Approval is a protocol step between the client and the Responses API. Nothing reaches the MCP server until the client answers with approve true for that request id.

**MCP-08-Q2** — C. The call is denied: the tool is not in the allow set and there is no interactive prompt.

decide() looks only at the tool name against the operator's allow set, then at the interactive answer. Arguments and model text are data. The offline test test_model_text_and_arguments_cannot_approve covers this case.

**MCP-08-Q3** — False

One run of one model with one prompt is an observation. Another model, prompt or run may behave differently. The controls that do not depend on the model are structural: no write tool here, a human approval for every call and, for writes, a server-side approval bound to the payload hash.

**MCP-08-Q4** — B. Use MCP_API_SCOPE=api://<app id>/.default, because AzureCliCredential accepts only <resource>/.default.

AzureCliCredential strips /.default and asks the CLI for a token for that resource. A delegated scope string is treated as a resource name, which does not exist. check_scope() now refuses anything that does not end in /.default.

**MCP-08-Q5** — A. The signed-in user whose course-API token the client put in the tool headers.

The Responses API forwards the headers you supply. App Service Authentication validates the delegated user token, and the recorded run returned identity_source app-service-authentication with the same actor as Chapter 7.

**MCP-08-Q6** — D. disableLocalAuth: true

disableLocalAuth turns off key-based access, so callers need an Entra token and a data-plane role. NoAutoUpgrade only pins the model version; network access is a separate control.

**MCP-08-Q7** — B. approved false, then no mcp_calls entry; the model answers without the tool.

With ask None, decide() returns False. The client still sends an mcp_approval_response with approve false, so the conversation continues without the tool. The recorded denied run shows exactly this.

**MCP-08-Q8** — C. One refusal shows only what happened in that run; rely on structural controls such as require_approval, the operator's approval decision and the forwarded identity.

A single model run can differ from the next one. The chapter treats the refusal as evidence of that run only; the protection you can rely on is structural: every tool call becomes an approval request only the operator can approve, and the server sees the signed-in user.
