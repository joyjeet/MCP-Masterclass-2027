# Chapter 2: MCP architecture and the MCP Inspector

_Watch every message: schemas, errors, transports and negotiated revisions_

**Study guide (PDF):** [MCP_02_Architecture_Inspector_Study_Guide.pdf](../pdf/MCP_02_Architecture_Inspector_Study_Guide.pdf) · **Lab folder:** [episodes/02-mcp-inspector](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/02-mcp-inspector) · tags `ep02-start` → `ep02-end`

## Learning objectives
1. Install a supported Node.js (24.22.3) and the pinned MCP Inspector (2.17.0) without changing the system Node, and verify both versions.
2. Use the Inspector CLI to discover a server's tools, resources and prompts, and read a tool's input and output schema.
3. Distinguish a tool execution error (a result with isError true) from a protocol error by making a valid call, an invalid call and a call to an unknown tool.
4. Compare the stdio and Streamable HTTP transports and read a raw JSON-RPC exchange over stdio.
5. Explain protocol negotiation and interpret why one server negotiates 2026-07-28 while another negotiates 2025-06-18.

![One MCP session, message by message: negotiate, list, call; the SDK validates arguments before the tool runs (CONCEPTUAL)](../../architecture/diagrams/png/02-protocol-interaction.png)

_One MCP session, message by message: negotiate, list, call; the SDK validates arguments before the tool runs (CONCEPTUAL)_

## Concepts

### Inspector: a client you drive by hand

MCP Inspector is the official developer tool for testing MCP servers. It acts as the **client**: it starts or connects to a server, sends requests and shows every reply. Its CLI mode (`--cli --format json`) prints JSON you can compare and record, and no model chooses anything for you.

### Schemas are the contract

Every tool publishes an **input schema** (JSON Schema: property types and required properties). Some also publish an **output schema** and **annotations** such as `readOnlyHint`. The host shows the input schema to the model and the server validates calls against it. With an output schema, a result can carry `structuredContent` (a JSON object for programs) next to the text `content` for the model.

### Two kinds of failure

- **Tool execution error**: the request was valid; the result says `isError: true` with a readable message the model can act on (input validation failures belong here).
- **Protocol error**: the request itself failed (unknown tool, unknown method, malformed request) and comes back as a JSON-RPC `error` object, not a result.

### stdio versus Streamable HTTP

- **stdio**: the host launches the server as a child process; newline-delimited JSON-RPC flows on stdin and stdout, logs may go to stderr, and stdout carries only protocol messages. The server runs as the local OS user.
- **Streamable HTTP**: the server runs independently and clients connect by URL with HTTP POST. Typical for remote and shared servers; authentication must be added (Part 2 uses Microsoft Entra ID).

### Protocol eras and negotiation

Inspector's `--protocol-era` chooses `legacy` (the `initialize` handshake), `modern` (the stateless 2026-07-28 revision, discovered with `server/discover`) or `auto` (try modern, fall back); the Python SDK's `mode` works the same way. A server can expose **different tools in different eras**, and the list can also depend on the capabilities the client declares. Test the era your host uses, and treat a public server's revision as an observation that can change.

## Lab steps (summary)

1. **Install a supported Node.js in isolation** — Get Node 24.22.3 into .tools/ without touching any system Node.
2. **Install the pinned Inspector and reference server** — Install exactly the versions the course recorded.
3. **Discover what the server offers** — List tools, resources and prompts and read one input schema.
4. **A valid call, an invalid call and an unknown tool** — Tell a successful result, a tool execution error and a protocol error apart.
5. **Read structured output** — See content for the model and structuredContent for programs in one result.
6. **Watch the raw protocol over stdio** — Send JSON-RPC lines yourself and read each reply by id.
7. **The same server over local Streamable HTTP** — Connect by URL instead of launching a process, and compare.
8. **Protocol negotiation: a real compatibility lesson** — Read the negotiated revision for two servers and see a forced revision fail.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-02-Q1** (predict output, medium) Through the Inspector CLI you call get-sum with --tool-arg a=two b=3. What happens?
- A. A result with isError true: the argument fails input validation and the tool never runs; the CLI exits 5.
- B. get-sum runs and returns NaN.
- C. A JSON-RPC protocol error -32601 Method not found.
- D. Inspector crashes before contacting the server.

**MCP-02-Q2** (architecture, easy) Which statement correctly compares the stdio and Streamable HTTP transports?
- A. stdio sends binary frames; Streamable HTTP sends JSON-RPC.
- B. Streamable HTTP servers inherit the identity of the OS user who started the host.
- C. stdio is only for remote servers.
- D. With stdio the host launches the server as a child process; with Streamable HTTP the server runs independently and clients connect by URL.

**MCP-02-Q3** (predict output, medium) You pin Inspector to the modern era (--protocol-era modern) against the Microsoft Learn MCP server. What did the recorded run show?
- A. It negotiated 2026-07-28 and listed three tools.
- B. It silently fell back to 2025-06-18.
- C. It stopped with an error: the server did not offer pinned protocol version 2026-07-28 via server/discover; exit 1.
- D. It listed 23 tools.

**MCP-02-Q4** (true false, medium) The set of tools a server lists can differ depending on which protocol revision is negotiated.
- A. True
- B. False

**MCP-02-Q5** (security scenario, medium) The reference server includes a get-env tool that returns the server's environment variables. How should you start it for a demo?
- A. Normally from your usual shell; the tool is harmless on a laptop.
- B. With a minimal environment (for example env -i with only PATH and HOME), and never call get-env on screen.
- C. As administrator so it cannot read user variables.
- D. Over Streamable HTTP, which hides environment variables.

**MCP-02-Q6** (configuration, easy) npm ci prints 'npm WARN EBADENGINE' for @modelcontextprotocol/inspector. Which fix matches the course setup?
- A. Ignore it; any Node version is supported.
- B. Delete package-lock.json and run npm install.
- C. Put the course's Node 24.22.3 first in PATH: export PATH="$PWD/.tools/node24/bin:$PATH".
- D. Run npm ci with sudo.

**MCP-02-Q7** (identify error, hard) An invalid-argument call made with the Inspector CLI gives a different result from the chapter's table, but sending the same raw JSON with raw_stdio.py reproduces the table. Why?
- A. The server's validation is random.
- B. The Inspector CLI talks to the server over HTTP, which changes the error codes.
- C. raw_stdio.py bypasses the server and fakes the response.
- D. The Inspector CLI converts --tool-arg values using the tool's schema before sending, so the server never received the original value.

## Exercise: Compare protocol eras with your own client

Start from tag `ep02-end` and install the pinned tools (`scripts/setup/install_node24.sh`, then `npm ci` in `scripts/inspector`). Write `era_diff.py` that connects to the reference server (`node scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js stdio`) twice with the official Python SDK, once with `mode="legacy"` and once with `mode="2026-07-28"`. Print the negotiated revision for each and the tool names that exist in only one era. Add one pytest test that asserts both connections succeed and records the difference.

Hints:
1. Client(StdioServerParameters(command="node", args=[...]), mode=...)
2. c.protocol_version gives the negotiated revision.
3. await c.list_tools() returns the tools; compare the two name sets with set difference.

Verify: `cd src/python-server && uv sync --locked && uv run pytest -q ../../solutions/02`

- Starter: [exercises/02/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/02/README.md)
- Test: [solutions/02/test_era_diff.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/02/test_era_diff.py)
- Solution: [solutions/02/era_diff.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/02/era_diff.py)
- Finished chapter code: tag [`ep02-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep02-end)

## Completion checklist
- [ ] node --version prints v24.22.3 and npm ci shows no EBADENGINE warning.
- [ ] tools/list shows get-sum, I can read its required inputs, and the valid call returns 5.
- [ ] I can explain why the invalid call is an isError result but the unknown tool is a protocol error.
- [ ] The raw transcript shows one response per request id.
- [ ] I can say who starts the server with stdio and with Streamable HTTP.
- [ ] negotiate.py shows different negotiated revisions for the reference server and the Learn server.

## References
- [MCP specification, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
- [MCP specification: versioning and compatibility (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
- [MCP specification: tools, error handling (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [MCP Inspector on GitHub](https://github.com/modelcontextprotocol/inspector)
