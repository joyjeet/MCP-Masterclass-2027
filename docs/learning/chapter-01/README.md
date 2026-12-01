# Chapter 1: MCP fundamentals: connect to an existing MCP server

_Roles, primitives, one real tool call, and the revision you actually got_

**Study guide (PDF):** [MCP_01_Fundamentals_Study_Guide.pdf](../pdf/MCP_01_Fundamentals_Study_Guide.pdf) · **Lab folder:** [episodes/01-getting-started](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/01-getting-started) · tags `ep01-start` → `ep01-end`

## Learning objectives
1. Distinguish the model, the host, the MCP client and the MCP server, and state which one sends a tool call.
2. Name the three MCP server primitives (tools, resources, prompts) and identify the one this lab uses.
3. Connect to the public Microsoft Learn MCP server from VS Code (GitHub Copilot) or from the Python SDK and run one tool call.
4. Distinguish an answer grounded in retrieved documentation from an answer produced from the model's own training data.
5. Read the negotiated protocol revision from a real connection and explain what happens when a revision is forced.

![MCP fundamentals: the model decides, the host's MCP client sends the call, a separate MCP server acts (CONCEPTUAL)](../../architecture/diagrams/png/01-mcp-fundamentals.png)

_MCP fundamentals: the model decides, the host's MCP client sends the call, a separate MCP server acts (CONCEPTUAL)_

## Concepts

### Four roles: model, host, client, server

The **host** is the application you type into (VS Code with GitHub Copilot, a Foundry-based app, or your own program). The **model** inside it may decide that a tool would help and produces a tool name plus arguments. The host's **MCP client** (one per server connection) sends that request to an **MCP server**, a separate program that owns the data or the action. MCP does not include a model, and the model never talks to the server directly.

### Three server primitives: tools, resources, prompts

- **Tools**: actions the model can ask the host to call, each with a name, a description and a JSON input schema.
- **Resources**: data the application reads and attaches as context.
- **Prompts**: reusable templates that the user picks, often with named arguments.

This chapter uses **tools only**; resources and prompts appear in Chapter 4.

### A remote server: discovery, then a call

The Learn server is remote: clients POST JSON-RPC to `https://learn.microsoft.com/api/mcp` (**Streamable HTTP**); a browser gets `405 Method Not Allowed`. A client first lists tools (`tools/list`: names, descriptions, input schemas), then sends `tools/call`. The result holds content blocks and an `isError` flag.

### Protocol revisions and negotiation

MCP is versioned by date. The course teaches **2026-07-28**, a stateless revision (`server/discover`); older revisions start with an `initialize` handshake. The SDK's default `mode="auto"` tries the newest and falls back. Read the negotiated revision: a public server's value on one day is an observation, not a property.

### Retrieved documentation versus model memory

A model can answer from training data with no source behind it. An answer is grounded when the host shows a **tool call** and the answer cites a page from its result. Trust only servers whose publisher and endpoint you recognise.

## Lab steps (summary)

1. **Look at the workspace configuration** — See the single file that tells VS Code about one MCP server.
2. **Host path: trust the server and ask a question (VS Code + GitHub Copilot)** — Connect a real host to the server, approve one tool call and inspect its arguments and result.
3. **SDK path: install uv and sync the pinned client** — Prepare the Python client that makes the same protocol calls without Copilot.
4. **Read the probe before you run it** — Identify the discovery call, the tool call and the negotiated revision in the client code.
5. **Run the probe against the Microsoft Learn MCP server** — Make one real discovery and one real tool call, and read what came back.
6. **Predict, then force the newer revision** — Observe what happens when a client insists on a revision the server does not offer.
7. **Run the tests** — Confirm the probe's helpers, the workspace configuration and the live call with pytest.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-01-Q1** (mcq, easy) In an MCP setup, which component sends the tools/call request to the MCP server?
- A. The language model, over its own network connection.
- B. The MCP server itself, after reading the user's question.
- C. The MCP client inside the host application.
- D. The user, by typing JSON-RPC into the chat.

**MCP-01-Q2** (mcq, easy) Which MCP server primitive does this chapter's lab use?
- A. Resources
- B. Tools
- C. Prompts
- D. All three equally

**MCP-01-Q3** (predict output, medium) In auto mode the Microsoft Learn MCP server negotiated 2025-06-18. You rerun the probe with --mode 2026-07-28. What does the recorded run show?

- A. It fails with exit status 1: a ValidationError because the reply lacks fields the newer revision requires.
- B. It succeeds and silently negotiates 2025-06-18 anyway.
- C. It succeeds with revision 2026-07-28 and the same three tools.
- D. It hangs until a network timeout.

**MCP-01-Q4** (configuration, easy) Which .vscode/mcp.json entry connects VS Code to the Microsoft Learn MCP server as configured in this course?
- A. "microsoft-learn": {"type": "stdio", "url": "https://learn.microsoft.com/api/mcp"}
- B. "microsoft-learn": {"type": "http", "url": "https://learn.microsoft.com", "apiKey": "YOUR_KEY"}
- C. "microsoft-learn": {"command": "learn-mcp", "args": ["--remote"]}
- D. "microsoft-learn": {"type": "http", "url": "https://learn.microsoft.com/api/mcp"}

**MCP-01-Q5** (mcq, medium) Which observation best shows that Copilot's answer came from retrieved documentation rather than the model's training data?
- A. The answer sounds confident and detailed.
- B. A tool call is visible, and the answer cites a page that appears in that tool's result.
- C. The answer is longer than usual.
- D. The answer mentions Microsoft Learn by name.

**MCP-01-Q6** (security scenario, medium) VS Code asks you to trust a new MCP server that a colleague added to the workspace. What should you check before accepting?
- A. Nothing: servers listed in the workspace are trusted automatically and safely.
- B. Only that the server name sounds official.
- C. That the server responds quickly.
- D. That you recognise the server's publisher and its endpoint or command.

**MCP-01-Q7** (identify error, easy) You open https://learn.microsoft.com/api/mcp in a browser and get 405 Method Not Allowed. What is the most likely explanation?
- A. The endpoint serves MCP clients over Streamable HTTP POST, not browser page requests.
- B. The Microsoft Learn MCP server is down.
- C. You need an API key in the URL.
- D. Your browser does not support JSON.

**MCP-01-Q8** (identify error, hard) Your SDK client forces protocol revision 2026-07-28 against the Microsoft Learn MCP server and the connection fails with a validation error that mentions resultType. In auto mode the same client connects. What is the best explanation and fix?
- A. The Microsoft Learn server requires an API key for newer revisions; add one.
- B. The validation error means the server is down; retry later.
- C. In this run the server did not offer 2026-07-28; auto mode negotiates the newest revision both sides support (2025-06-18 in the recorded run), so use auto.
- D. Forcing a revision only works over stdio; switch transport.

## Exercise: Find official code samples through MCP

The Microsoft Learn MCP server offers `microsoft_code_sample_search`, with an optional `language` input. Using Copilot chat or the SDK client in `src/python-client`, call it with `query = "Azure Functions MCP tool trigger"` and `language = "python"`. Print how many samples came back and the link of each one. Then **check, don't assume**: count the `language` value of every returned sample and decide whether the filter returned only Python. Finish with one sentence on relying on a tool's optional parameters.

Hints:
1. Reuse the Client(url) pattern from learn_probe.py.
2. Prefer structured_content; fall back to parsing the JSON text block.
3. collections.Counter counts the language values in one line.

Verify: `cd src/python-client && uv run pytest -q tests ../../solutions/01`

- Starter: [exercises/01/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/01/README.md)
- Test: [solutions/01/test_code_sample_probe.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/01/test_code_sample_probe.py)
- Solution: [solutions/01/code_sample_probe.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/01/code_sample_probe.py)
- Finished chapter code: tag [`ep01-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep01-end)

## Completion checklist
- [ ] I can name the model, host, MCP client and MCP server, and say which one sends tools/call.
- [ ] I read .vscode/mcp.json and know why it contains no key.
- [ ] My probe run exits with status 0 and lists three tools.
- [ ] I can find negotiated_protocol_version in the output and I noted today's value.
- [ ] I can explain the validation error from --mode 2026-07-28 and how auto mode avoids it.
- [ ] My test run (or the offline subset) passes.
- [ ] I can explain how to tell retrieved documentation from model memory.

## References
- [MCP specification, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
- [MCP specification: versioning and compatibility (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
- [MCP specification: tools (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [Understanding MCP servers (tools, resources, prompts)](https://modelcontextprotocol.io/docs/2026-07-28/learn/server-concepts)
- [Microsoft Learn MCP Server overview](https://learn.microsoft.com/en-us/training/support/mcp)
- [MicrosoftDocs/mcp on GitHub](https://github.com/MicrosoftDocs/mcp)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
