# Episode 2: MCP Architecture Explained with MCP Inspector

> Part 1 (local, no Azure needed) · Difficulty: beginner · Estimated time: 18 min video, 30–40 min hands-on
> Starting tag: `ep02-start` · Solution tag: `ep02-end` · Video: link added when the video is public

## Learning objectives
By the end you can:
1. install a **supported** Node.js and the pinned MCP Inspector without touching other Node installs;
2. connect Inspector to a known-good server and discover its tools, resources and prompts;
3. read a tool's **input schema** and **output schema**;
4. make a valid tool call, an invalid one, and a call to a tool that does not exist, and interpret each error;
5. see the raw JSON-RPC messages a stdio server exchanges;
6. compare **stdio** with local **Streamable HTTP**;
7. explain protocol negotiation: why one server negotiates `2026-07-28` and another negotiates `2025-06-18`, and what
   happens when you force a revision the server does not support.

## Prerequisites
- Episode 1 (concepts: host, client, server, tools/resources/prompts).
- Git, Python 3.13 with [uv](https://docs.astral.sh/uv/) (used only for the small Python helper scripts), internet access
  for the one-time downloads and the Microsoft Learn comparison.
- No Azure subscription, no API keys.

## Get the starting state
```bash
git clone https://github.com/joyjeet/MCP-Masterclass-2027.git
cd MCP-Masterclass-2027
git checkout ep02-start
```

## Step 1: install a supported Node.js (isolated)
Inspector 2.17.0 declares `engines: ^22.23.4 || ^24.22.1 || >=26.12.1`. Node 25 runs it but is **unsupported**
(`npm` prints `EBADENGINE`). The course pins Node **24.22.3 LTS** and installs it into `.tools/` so your system Node is untouched.

| Platform | Command | Tested |
|---|---|---|
| macOS / Linux | `scripts/setup/install_node24.sh` then `export PATH="$PWD/.tools/node24/bin:$PATH"` | macOS: **yes** (2026-11-30). Linux: not run |
| Windows (PowerShell) | `winget install OpenJS.NodeJS.LTS --version 24.22.3` (or `nvm install 24.22.3; nvm use 24.22.3` with nvm-windows) | not run |

The script downloads the official tarball and checks it against `SHASUMS256.txt` before extracting.

Verify:
```bash
node --version        # expected: v24.22.3
```
Actual: [`evidence/captures/node-version.json`](evidence/captures/node-version.json).

## Step 2: install the pinned Inspector and reference server
```bash
cd scripts/inspector
npm ci                # installs exactly what package-lock.json pins
cd ../..
npx --prefix scripts/inspector mcp-inspector --cli --version
```
`package.json` pins `@modelcontextprotocol/inspector` **2.17.0** and the official reference server
`@modelcontextprotocol/server-everything` **2.4.0** (Apache-2.0/MIT, from github.com/modelcontextprotocol/servers).

> **Warning:** the reference server has a `get-env` tool that returns the server's environment variables. Never call it
> on camera, and start the server with a minimal environment, as every command below does.

In the commands below, `INSPECTOR` and `EVERYTHING` are shorthand:
```bash
# macOS / Linux
INSPECTOR="scripts/inspector/node_modules/.bin/mcp-inspector"
EVERYTHING="env -i PATH=$PWD/.tools/node24/bin:/usr/bin:/bin HOME=/tmp node scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js stdio"
```
```powershell
# Windows PowerShell (not run). There is no env -i: open a fresh shell with no secrets in its environment
$INSPECTOR = "scripts\inspector\node_modules\.bin\mcp-inspector.cmd"
$EVERYTHING = "node scripts\inspector\node_modules\@modelcontextprotocol\server-everything\dist\index.js stdio"
```

## Step 3: discover what the server offers
```bash
$INSPECTOR --cli --format json $EVERYTHING --method tools/list
$INSPECTOR --cli --format json $EVERYTHING --method resources/list
$INSPECTOR --cli --format json $EVERYTHING --method prompts/list
```
**Expected:** a JSON list of tools, each with `name`, `description`, `inputSchema`; some also have `outputSchema` and `annotations`.
**Actual:** [`tools-list.json`](evidence/captures/tools-list.json), [`resources-list.json`](evidence/captures/resources-list.json),
[`prompts-list.json`](evidence/captures/prompts-list.json).

Read `get-sum` in the tool list: `inputSchema.required` is `["a","b"]` and both are numbers. That schema is the
contract a host shows to the model, and it is what the server validates against.

Schema portability check (Inspector's `--strict` reports fields that some hosts may not accept):
```bash
$INSPECTOR --cli --strict $EVERYTHING --method tools/list
```
Actual: [`strict-schema-check.json`](evidence/captures/strict-schema-check.json).

## Step 4: a valid call, an invalid call, and an unknown tool
```bash
$INSPECTOR --cli --format json $EVERYTHING --method tools/call --tool-name get-sum --tool-arg a=2 b=3
$INSPECTOR --cli --format json $EVERYTHING --method tools/call --tool-name get-sum --tool-arg a=two b=3
$INSPECTOR --cli --format json $EVERYTHING --method tools/call --tool-name get-sum --tool-arg a=2
$INSPECTOR --cli --format json $EVERYTHING --method tools/call --tool-name delete-everything
```
| Call | Expected | Actual (2026-11-30) |
|---|---|---|
| `a=2 b=3` | text result with the sum, exit 0 | [call-get-sum-valid.json](evidence/captures/call-get-sum-valid.json) |
| `a=two` | a **tool result** with `isError: true` (input validation), CLI exit 5 | `Invalid input: expected number, received null`. Inspector coerces `--tool-arg` values using the schema, so `two` became `null` before sending ([json](evidence/captures/call-get-sum-invalid-type.json)) |
| missing `b` | tool result `isError: true` | `b: ... received undefined` ([json](evidence/captures/call-get-sum-missing-arg.json)) |
| unknown tool | an error, not a result | `tool_not_found` ([json](evidence/captures/call-unknown-tool.json)) |

The lesson: **"the tool ran and reported a problem"** (`isError: true` inside a result, which the model can read and
react to) is different from **"the request itself failed"** (a protocol error: unknown method, unknown tool).

## Step 5: structured output
```bash
$INSPECTOR --cli --format json $EVERYTHING --method tools/call --tool-name get-structured-content --tool-arg location=Chicago
```
The result has both `content` (text for the model) and `structuredContent` (a JSON object matching the tool's
`outputSchema`, for programs). Actual: [call-structured-content.json](evidence/captures/call-structured-content.json).

## Step 6: the raw protocol over stdio
`scripts/capture/raw_stdio.py` writes JSON-RPC lines to the server's stdin one at a time and prints exactly what comes back.
```bash
uv run --project src/python-client python scripts/capture/raw_stdio.py scripts/capture/ep02_raw_requests.jsonl -- \
  node scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js stdio
```
The requests file uses the legacy `initialize` handshake so you can see every message: `initialize` → `notifications/initialized`
→ a valid `tools/call` → an invalid one (`"a":"two"`, sent as a string this time) → an unknown tool → an unknown method.
Actual transcript: [raw-stdio-exchange.json](evidence/captures/raw-stdio-exchange.json). In the actual run, ids 2–3 came back as
`result` (id 3 with `isError: true`, `expected number, received string`), id 4 as JSON-RPC error `-32602 Tool no-such-tool not found`
and id 5 as `-32601 Method not found`.

On stdio, **stdout carries only protocol messages**. Anything else a server prints (a log line, a `print()`) corrupts
the stream. The reference server writes its banner to stderr for that reason.

## Step 7: the same server over local Streamable HTTP
```bash
env -i PATH="$PWD/.tools/node24/bin:/usr/bin:/bin" HOME=/tmp PORT=3001 \
  node scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js streamableHttp &
$INSPECTOR --cli --format json http://localhost:3001/mcp --method tools/call --tool-name get-sum --tool-arg a=2 b=3
kill %1
```
| | stdio | Streamable HTTP |
|---|---|---|
| Who starts the server | the host launches it as a child process | it runs independently; clients connect by URL |
| Messages | JSON-RPC lines on stdin/stdout | JSON-RPC over HTTP POST (optionally streamed responses) |
| Typical use | local tools on your machine | remote and shared servers (Part 2: Azure Functions) |
| Authentication | the OS user who started it | must be added (Part 2: Microsoft Entra ID) |

Actual: [http-tools-call.json](evidence/captures/http-tools-call.json).

## Step 8: protocol negotiation, a real compatibility lesson
Inspector's `--protocol-era` chooses `legacy` (the `initialize` handshake), `modern` (the stateless 2026-07-28 revision via
`server/discover`) or `auto` (try modern, fall back).
```bash
for era in legacy modern auto; do $INSPECTOR --cli --format json --protocol-era $era $EVERYTHING --method tools/list > era-$era.json; done
$INSPECTOR --cli --format json --protocol-era auto   https://learn.microsoft.com/api/mcp --method tools/list
$INSPECTOR --cli --format json --protocol-era modern https://learn.microsoft.com/api/mcp --method tools/list
```
To see the negotiated revision, use the SDK helper:
```bash
uv run --project src/python-client python scripts/capture/negotiate.py stdio scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js stdio
uv run --project src/python-client python scripts/capture/negotiate.py url https://learn.microsoft.com/api/mcp
```
**Actual on 2026-11-30** ([negotiate-reference-stdio.json](evidence/captures/negotiate-reference-stdio.json),
[negotiate-learn.json](evidence/captures/negotiate-learn.json), [learn-era-modern.json](evidence/captures/learn-era-modern.json)):

| Server | auto | legacy | forced 2026-07-28 |
|---|---|---|---|
| reference server 2.4.0 (local) | 2026-07-28, **23** tools | 2025-11-25, **16** tools | 2026-07-28, 23 tools |
| Microsoft Learn MCP server (public) | **2025-06-18** | 2025-06-18 | **fails**: Inspector: `server did not offer pinned protocol version 2026-07-28 via server/discover`; Python SDK: `ValidationError ... ListToolsResult ... cacheScope Field required` |

What to take away:
1. **Automatic selection works**: `auto` picked the newest revision each server supports.
2. **A server can expose different tools in different eras** (23 vs 16 here). Test the era your host actually uses.
   The list can also depend on **what the client declares**. Inspector's legacy list ([era-legacy.json](evidence/captures/era-legacy.json))
   has **17** tools: the extra one is `get-roots-list`, which this server offers only to clients that declare the `roots`
   capability. Inspector declares it, and the plain SDK client in `negotiate.py` does not. Verified by connecting the same SDK client twice,
   without and with `roots` ([roots-gating.json](evidence/captures/roots-gating.json)): 16 tools, then 17.
3. **Forcing a revision the server lacks fails loudly**, which is better than silently mis-parsing.
4. **Restore the supported configuration** by going back to `auto`.
5. The Learn server's revision is an observation from 2026-11-30, **not a permanent property**. Re-check before relying on it.

## Verification checklist
- [ ] `node --version` prints v24.22.3 and `npm ci` shows no `EBADENGINE` warning.
- [ ] `tools/list` lists `get-sum`; the valid call returns 5.
- [ ] You can explain why the invalid call is an `isError` result but the unknown tool is a protocol error.
- [ ] The raw transcript shows one response per request id.
- [ ] `negotiate.py` shows different negotiated revisions for the reference server and the Learn server.

## Troubleshooting
| Symptom | Diagnosis | Resolution | Verify |
|---|---|---|---|
| `npm WARN EBADENGINE` | Node 25.x or older 24.x in PATH | `export PATH="$PWD/.tools/node24/bin:$PATH"` | `node --version` → v24.22.3 |
| `Connection closed` immediately | the server crashed on start, or printed to stdout | run the server command alone and read stderr | the banner appears on stderr only |
| invalid-call output differs from the table | Inspector coerces `--tool-arg` by schema | send raw JSON with `raw_stdio.py` to see the server's own validation | transcript shows `"a":"two"` rejected |
| `EADDRINUSE :3001` | another process uses the port | `PORT=3002` and change the URL | Inspector connects |
| forced `modern` fails against Learn | expected: the server did not offer 2026-07-28 | use `--protocol-era auto` | negotiated 2025-06-18 |
| Windows: `env -i` not found | POSIX-only syntax | use the PowerShell variables above in a fresh shell with no secrets set | — |

## Exercise
[`exercises/02/README.md`](../../exercises/02/README.md): write `era_diff.py` that lists the tools that exist in only one
protocol era. Solution (tested): [`solutions/02/`](../../solutions/02/).

## Cleanup
`kill %1` (or close the terminal) to stop the HTTP server. `.tools/` and `scripts/inspector/node_modules/` are git-ignored;
delete them to free space.

## Official documentation
- MCP specification 2026-07-28: https://modelcontextprotocol.io/specification/2026-07-28
- MCP Inspector: https://github.com/modelcontextprotocol/inspector
- Reference servers: https://github.com/modelcontextprotocol/servers
- Microsoft Learn MCP server: https://github.com/MicrosoftDocs/mcp

## Files in this episode
`scripts/setup/install_node24.sh`, `scripts/inspector/package.json` + lockfile, `scripts/capture/{capture.py,raw_stdio.py,negotiate.py,ep02.sh,ep02_raw_requests.jsonl}`,
`exercises/02`, `solutions/02`. Every evidence file in `evidence/captures/` was produced by `scripts/capture/ep02.sh` on
macOS (x86_64). Local paths are shown as `<repo>` and `~`.
