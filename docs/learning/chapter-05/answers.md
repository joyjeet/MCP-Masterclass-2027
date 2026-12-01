# Chapter 5: answers

**MCP-05-Q1** — C. Because stdout carries MCP protocol messages on stdio, so console log lines must stay off stdout.

On the stdio transport the client reads JSON-RPC messages from the server's stdout. A log line on stdout would corrupt that stream; sending every level to stderr keeps stdout clean.


**MCP-05-Q2** — A. The server code rejects it with the contract error INVALID_ARGUMENT, returned as JSON text with isError true.

The course recorded that SDK 2.4.0 publishes the pattern but does not enforce it on incoming arguments. The input reached `WorkItemStore.Get`, whose own regex check produced the contract error. The Python SDK rejects comparable input during schema validation, which is why server-side checks are needed for consistent behaviour.


**MCP-05-Q3** — B. The call is refused with APPROVAL_INVALID, because no approval record with that id exists; approvals come only from the human CLI.

Permission is necessary but not sufficient. The approval must exist in the approvals table, which only the human approval CLI writes, and it must be bound to the draft and its recomputed hash. The recorded flow shows `approval not found (approvals are issued only by the human approval CLI)`.


**MCP-05-Q4** — D. The original WI-1004 with created false and the same audit_id.

The idempotency record is checked before the approval. An identical retry (same actor, operation, target and payload hash) returns the original result with `created: false`. Only a different caller or payload with the same key gives `IDEMPOTENCY_CONFLICT`.


**MCP-05-Q5** — C. Inspector validates structuredContent against the success output schema even when isError is true; errors should be one JSON text block without structuredContent.

The course's contract puts errors in exactly one JSON text block and omits `structuredContent`. The finding came from Inspector 2.17.0 reporting `data must have required property 'work_item'`; both servers were fixed and a regression test guards it.


**MCP-05-Q6** — B. Set "test": {"runner": "Microsoft.Testing.Platform"} in global.json.

With the .NET 10 SDK and xunit.v3 the tests run on Microsoft.Testing.Platform. The repository's `global.json` selects it, next to the pinned SDK version.


**MCP-05-Q7** — A. From environment variables set by whoever starts the server process (DEVOPS_MCP_ACTOR, DEVOPS_MCP_SCOPES).

There is no network login on stdio, so the launcher decides. The default scopes are read-only. The identity never comes from the model; in Part 2 it is built from a validated Microsoft Entra token.


**MCP-05-Q8** — B. Validate the input in server code and return the shared error shape: isError true with one JSON text block and no structuredContent.

A published schema keyword is not proof of enforcement. The chapter recorded that C# SDK 2.4.0 did not enforce pattern, so the server validates inputs itself and returns the same canonical error as Python. Errors carry one JSON text block without structuredContent (Inspector validates structuredContent against the success schema).
