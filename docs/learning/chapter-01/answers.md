# Chapter 1: answers

**MCP-01-Q1** — B. The MCP client inside the host application.

The model only proposes a tool name and arguments. The host's MCP client turns that proposal into a tools/call request and sends it to the server. MCP does not include a model, and the model never talks to the server directly.


**MCP-01-Q2** — C. Tools

The lab discovers and calls tools only (microsoft_docs_search). Resources are data the application reads; prompts are templates the user picks. Both appear in Chapter 4.


**MCP-01-Q3** — C. It fails with exit status 1: a ValidationError because the reply lacks fields the newer revision requires.

With the revision pinned, the SDK validates the server's reply against the 2026-07-28 schema. Required fields (cacheScope, resultType, ttlMs) were missing, so the client stopped with exit status 1. Auto mode is the fix.


**MCP-01-Q4** — A. "microsoft-learn": {"type": "http", "url": "https://learn.microsoft.com/api/mcp"}

The server is remote, so the type is http (Streamable HTTP) and the address is the /api/mcp endpoint. The server needs no key; stdio is for servers the host starts as a local process.


**MCP-01-Q5** — C. A tool call is visible, and the answer cites a page that appears in that tool's result.

Only a visible tool call with a result that contains the cited page connects the answer to retrieved content. Confidence, length or naming a source can all come from training data.


**MCP-01-Q6** — B. That you recognise the server's publisher and its endpoint or command.

A trusted server can be offered your prompts' context and can run actions through its tools. Check who publishes it and exactly which URL or command will run. A familiar-sounding name is not evidence.


**MCP-01-Q7** — C. The endpoint serves MCP clients over Streamable HTTP POST, not browser page requests.

MCP clients POST JSON-RPC messages to the endpoint. A browser sends a plain GET for a page. The recorded probe also shows the server answering GET with 405 while POST requests succeed.

