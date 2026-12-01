# Chapter 3: Build your first MCP server with Python

_Typed tools, a clean stdio channel, and proof_

**Study guide (PDF):** [MCP_03_Python_Server_Study_Guide.pdf](../pdf/MCP_03_Python_Server_Study_Guide.pdf) · **Lab folder:** [episodes/03-python-server](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/03-python-server) · tags `ep03-start` → `ep03-end`

## Learning objectives
1. Create a Python MCP server project with pinned, locked dependencies and check it with uv sync --locked.
2. Explain why a stdio MCP server must keep diagnostic logs out of stdout, and configure stderr-only logging.
3. Implement typed MCP tools with MCPServer so that type hints and Field constraints become the published input schema.
4. Separate business logic (devops_core) from the protocol adapter, validating input in both layers and output against the shared contract.
5. Verify the server with the Inspector CLI, the SDK client and pytest, and interpret a rejected argument.

![Inside the Python server: protocol adapter, SDK validation, thin tools, devops_core, result helper; logs on stderr (VERIFIED IMPLEMENTATION)](../../architecture/diagrams/png/04-python-server.png)

_Inside the Python server: protocol adapter, SDK validation, thin tools, devops_core, result helper; logs on stderr (VERIFIED IMPLEMENTATION)_

## Concepts

### The function signature is the contract

With the official Python SDK you register a tool by decorating a function with `@mcp.tool()` on an `MCPServer`. The SDK turns the **type hints** and `Field(...)` constraints into the JSON **input schema** that `tools/list` publishes (the docstring becomes the description) and validates every call against it before your function runs.

### stdout is the protocol channel

On stdio the host reads JSON-RPC from the server's **stdout**, one message per line. The specification lets the server log to **stderr** and says it MUST NOT write anything else to stdout. One `print()` inserts a line the client cannot parse, so the course server installs a stderr handler before it serves.

### Business logic without MCP

`devops_core` has **no MCP imports**: it loads the synthetic data, raises `ToolFailure(code, message)` with stable codes such as `INVALID_ARGUMENT` and returns plain dictionaries. The MCP server is a thin **adapter**. In Part 2 the same functions run inside Azure Functions: the host changes, the logic and its unit tests do not.

### Validate twice on the way in, once on the way out

The schema is **advice to clients** and the SDK's first check; your code is the boundary, because not every SDK enforces every keyword (Chapter 5). `devops_core` repeats the checks; a result helper validates each result against the shared contract.

### Result shape and annotations

- **Success**: `structuredContent` (matching the output schema) plus the same JSON in one text block.
- **Expected failure** (`ToolFailure`): `isError: true` with the JSON error text only, because strict clients such as MCP Inspector validate structuredContent against the success schema even when isError is true.
- **Annotations** (`readOnlyHint`, `idempotentHint`) tell hosts a tool changes nothing. They are hints, not enforcement.

## Lab steps (summary)

1. **Create the project and lock the dependencies** — Pin the SDK and the schema validator, then check the environment against the lock.
2. **Warm-up: an offline weather server** — Build a two-tool server whose type hints become the input schema.
3. **Meet the capstone data and devops_core** — Put business logic and its validation in a package that knows nothing about MCP.
4. **Write the tools and the shared result helper** — Register a typed, read-only tool whose results follow the contract shape.
5. **Publish the output schemas (a pinned-SDK workaround)** — Understand the one line that depends on SDK internals.
6. **Log to stderr only** — Keep stdout for protocol messages and prove it with a test.
7. **Call the server through Inspector** — See a structured result from your own server.
8. **Predict, then send an unknown service** — See the SDK reject an argument before your code runs.
9. **Run the unit and integration tests** — Prove the logic and the running server with pytest.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-03-Q1** (mcq, easy) Why must an MCP server using stdio keep ordinary diagnostic logs out of stdout?
- A. To improve Python performance.
- B. Because stderr automatically encrypts logs.
- C. Because Python cannot log to stdout.
- D. Because stdout carries MCP protocol messages.

**MCP-03-Q2** (predict output, medium) A client calls get_error_summary with service=billing-api. Service is Literal['orders-api', 'payments-api', 'inventory-api']. What happens?
- A. The function runs and devops_core raises INVALID_ARGUMENT.
- B. The SDK rejects the argument before the function runs and returns a result with isError true.
- C. The server crashes and the connection closes.
- D. The server returns an empty top_errors list.

**MCP-03-Q3** (identify error, easy) A learner adds print("server starting") at the top of main() in a stdio MCP server. The Inspector CLI now reports a closed connection or the client raises a JSON decode error. What is wrong?

- A. print() is too slow for MCP.
- B. The extra line is written to stdout, where the client expects only JSON-RPC messages.
- C. Inspector does not support Python servers.
- D. main() must be async.

**MCP-03-Q4** (mcq, medium) What does the parameter annotation Annotated[int, Field(ge=5, le=1440)] produce in the tool's published input schema?
- A. An integer property with minimum 5 and maximum 1440.
- B. Nothing; Field() only affects documentation.
- C. A string property that must contain a number.
- D. A required enum of the values 5 and 1440.

**MCP-03-Q5** (true false, easy) readOnlyHint=True in a tool's annotations is a hint for the host; it does not stop the tool's code from modifying data.
- A. True
- B. False

**MCP-03-Q6** (configuration, easy) After you edit dependencies in pyproject.toml, CI's uv sync --locked fails. What is the correct fix?
- A. Run uv lock (or uv sync) locally and commit the updated uv.lock.
- B. Remove --locked from the CI command.
- C. Delete uv.lock from the repository.
- D. Pin mcp with >= instead of ==.

**MCP-03-Q7** (identify error, hard) You add a debugging print() inside one tool. Afterwards the SDK client fails with a JSON decode error (or Inspector reports Connection closed) only when that tool is called, while unit tests that call devops_core directly still pass. What is the cause?
- A. The print() writes to stdout, which carries the protocol messages on stdio; the unit tests pass because they never use the stdio channel. Log with logging to stderr instead.
- B. devops_core has a bug that only the client can see.
- C. The pinned mcp==2.3.0 is incompatible with print().
- D. Inspector has a timeout shorter than the tool's run time.

## Exercise: Your first structured tool

From tag `ep03-end`, create `solutions_mine/weather_plus.py`: import the `mcp` server object from `weather_server.server` and add `get_alert_count(state)`, returning `{"state": "WA", "count": 1}` as a typed dict so the SDK publishes an `outputSchema`. Reject anything but two upper-case letters. Test it over stdio with the SDK `Client`: listed with an output schema, WA returns count 1 in `structuredContent`, `washington` is rejected.

Hints:
1. A TypedDict return type lets the SDK derive the output schema.
2. Annotated[str, Field(pattern=r"^[A-Z]{2}$")] rejects washington.
3. StdioServerParameters(command=sys.executable, args=[...], cwd=..., env={... PYTHONPATH ...}) starts your file.

Verify: `cd src/python-server && uv run pytest -q ../../solutions/03`

- Starter: [exercises/03/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/03/README.md)
- Test: [solutions/03/test_weather_plus.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/03/test_weather_plus.py)
- Solution: [solutions/03/weather_plus.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/03/weather_plus.py)
- Finished chapter code: tag [`ep03-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep03-end)

## Completion checklist
- [ ] uv sync --locked exits 0 in src/python-server.
- [ ] I can explain why a stdio server must never print() to stdout, and my server logs to stderr.
- [ ] The orders-api health call returns status unhealthy with data_source synthetic.
- [ ] I can predict and explain the billing-api rejection (isError true, exit 5).
- [ ] I know which line uses a private SDK attribute and why mcp is pinned to 2.3.0.
- [ ] Unit and integration tests pass, including the stdout purity test.

## References
- [MCP specification, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
- [MCP specification: stdio transport (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)
- [MCP specification: tools (2026-07-28)](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
