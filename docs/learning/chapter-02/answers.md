# Chapter 2: answers

**MCP-02-Q1** — A. A result with isError true: the argument fails input validation and the tool never runs; the CLI exits 5.

Inspector coerced "two" to null using the schema; the server's input validation rejected it and returned a tool result flagged isError true ("expected number, received null"). The tool function did not run, and the CLI exited with status 5.


**MCP-02-Q2** — D. With stdio the host launches the server as a child process; with Streamable HTTP the server runs independently and clients connect by URL.

Both transports carry the same JSON-RPC messages. stdio uses the child process's stdin and stdout; Streamable HTTP uses HTTP POST to a URL, and authentication has to be added because the caller is no longer the local user.


**MCP-02-Q3** — C. It stopped with an error: the server did not offer pinned protocol version 2026-07-28 via server/discover; exit 1.

In pin mode there is no fallback. The Learn server did not offer 2026-07-28, so Inspector failed loudly with exit status 1. Auto mode negotiates 2025-06-18 with this server.


**MCP-02-Q4** — False

The recorded reference server offered 23 tools when 2026-07-28 was negotiated and 16 with the 2025-11-25 legacy handshake. The list can also depend on client capabilities (roots: 16 versus 17 tools).


**MCP-02-Q5** — B. With a minimal environment (for example env -i with only PATH and HOME), and never call get-env on screen.

A stdio server inherits the environment it is started with; a tool that returns it would expose any tokens or keys in it. A minimal environment leaves nothing sensitive to return.


**MCP-02-Q6** — C. Put the course's Node 24.22.3 first in PATH: export PATH="$PWD/.tools/node24/bin:$PATH".

Inspector 2.17.0 declares engines ^22.23.4 || ^24.22.1 || >=26.12.1. The warning means another Node (for example 25.x) is first in PATH. Deleting the lockfile would also lose the pinned versions.


**MCP-02-Q7** — D. The Inspector CLI converts --tool-arg values using the tool's schema before sending, so the server never received the original value.

The Inspector CLI coerces --tool-arg values with the input schema, so the request it sends is not the one you typed. raw_stdio.py writes your exact JSON-RPC message to the server's stdin, so you see the server's own validation. When you debug validation, control the bytes on the wire.
