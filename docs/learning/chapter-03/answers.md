# Chapter 3: answers

**MCP-03-Q1** — D. Because stdout carries MCP protocol messages.

On the stdio transport the client reads newline-delimited JSON-RPC messages from the server's stdout. The specification says the server must not write anything to stdout that is not a valid MCP message; logs belong on stderr, which clients may capture or ignore.


**MCP-03-Q2** — B. The SDK rejects the argument before the function runs and returns a result with isError true.

The Literal becomes an enum in the input schema, and the SDK validates every call against it. The recorded run returned isError true with "Input should be 'orders-api', 'payments-api' or 'inventory-api'" and the server logged "rejected arguments"; the Inspector CLI exited 5. devops_core's own check is the second line of defence.


**MCP-03-Q3** — B. The extra line is written to stdout, where the client expects only JSON-RPC messages.

"server starting" is not a JSON-RPC message, so the client cannot parse the stream. Log to stderr instead.


**MCP-03-Q4** — A. An integer property with minimum 5 and maximum 1440.

The SDK turns type hints and Field constraints into JSON Schema: an integer with minimum and maximum. Hosts show this to the model, and the SDK validates calls against it.


**MCP-03-Q5** — False

Annotations are hints that help hosts decide how to present and approve a tool. They do not restrict what the code does; safety comes from what the code is written to do and from access controls.


**MCP-03-Q6** — A. Run uv lock (or uv sync) locally and commit the updated uv.lock.

--locked fails on purpose when the lock no longer matches pyproject.toml. Updating and committing uv.lock keeps every learner and CI run on the same package versions.


**MCP-03-Q7** — A. The print() writes to stdout, which carries the protocol messages on stdio; the unit tests pass because they never use the stdio channel. Log with logging to stderr instead.

On stdio the client reads newline-delimited JSON-RPC from the server's stdout, so any other text there corrupts the stream. Tests that call devops_core in-process never read that stream, which is why they stay green. The course's install_logging sends logs to stderr; the troubleshooting table lists both symptoms.
