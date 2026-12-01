# Episode 1 lab — Connect AI agents to real tools with MCP

**Start tag:** `ep01-start` (empty workspace). **End tag:** `ep01-end`. **Azure:** not needed. **Time:** about 15 min.

## Learning objectives
1. Tell the model, the host, the MCP client and the MCP server apart.
2. Name the three server primitives (tools, resources, prompts) and say which one this lab uses.
3. Connect VS Code (GitHub Copilot) to the public Microsoft Learn MCP server, or connect from Python if you have no Copilot.
4. Tell retrieved documentation apart from the model's own knowledge.
5. Read the protocol revision your client actually negotiated.

## Prerequisites
| Path | Needs |
|---|---|
| Host path | VS Code (tested 1.146.0), Git, a GitHub account with GitHub Copilot access that allows MCP servers (your plan or your organisation's policy may disable MCP) |
| SDK path (no Copilot) | Python 3.13, uv (tested 0.13.10), internet access to `https://learn.microsoft.com/api/mcp` |

## Files changed between `ep01-start` and `ep01-end`
`.vscode/mcp.json` · `src/python-client/pyproject.toml` · `src/python-client/uv.lock` · `src/python-client/.python-version` ·
`src/python-client/mcp_course_client/__init__.py` · `src/python-client/mcp_course_client/learn_probe.py` ·
`src/python-client/tests/test_learn_probe.py`

## A. Host path — VS Code + GitHub Copilot
1. Create `.vscode/mcp.json` in your workspace:
   ```json
   {
     "servers": {
       "microsoft-learn": {
         "type": "http",
         "url": "https://learn.microsoft.com/api/mcp"
       }
     }
   }
   ```
   This is the configuration published in the MicrosoftDocs/mcp README. The server needs no key, token or sign-in.
2. Open Chat, choose agent mode, and review the **server trust** request before accepting it. Only trust servers whose
   publisher and endpoint you recognise.
3. Open the tools picker and confirm that three tools appear: `microsoft_docs_search`, `microsoft_docs_fetch` and
   `microsoft_code_sample_search`.
4. Ask: *"Using the Microsoft Learn tools, what is the MCP endpoint path of an Azure Functions MCP extension server?"*
5. If the host asks for approval before the tool call, read the tool name and arguments, then approve it. Whether it
   asks depends on your permission level and approvals you saved earlier; in the course's recorded session Copilot
   called Microsoft Docs Search without asking. Episode 5 shows the approval prompt for a tool that prepares a
   change. Expand the call to inspect the arguments and the result.
6. **Verify:** the answer cites a learn.microsoft.com page that came back in the tool result. Expected answer:
   `/runtime/webhooks/mcp`. Recorded in the course's owner session on 2026-12-01 (VS Code + GitHub Copilot): the
   answer gave `/runtime/webhooks/mcp` and cited Microsoft Learn, "Connect to your MCP server".

## B. SDK path — the same calls from Python (no model involved)
macOS / Linux (**executed on macOS 2026-11-30; Linux not executed**):
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh       # official uv installer
cd src/python-client
uv sync                                                # installs the pinned mcp==2.3.0 from uv.lock
uv run python -m mcp_course_client.learn_probe "Azure Functions MCP extension remote server"
uv run pytest -q                                       # MCP_COURSE_OFFLINE=1 skips the live test
```
Windows PowerShell (**not executed**; commands from the uv documentation and standard venv layout):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
cd src\python-client
uv sync
uv run python -m mcp_course_client.learn_probe "Azure Functions MCP extension remote server"
uv run pytest -q
```

### Verify it works
- **Command:** `uv run python -m mcp_course_client.learn_probe "Azure Functions MCP extension remote server"`
- **Expected:** exit code 0; JSON with `"kind": "ACTUAL_EXECUTION"`, three tools, `"is_error": false`, a non-empty excerpt;
  diagnostics on stderr only.
- **Actual (2026-11-30 07:07 UTC, macOS):** exit 0; server `Microsoft Learn MCP Server` 1.0.0; 3 tools;
  `negotiated_protocol_version: "2025-06-18"`; result 22,461 characters, first hit "Tutorial: Host an MCP server on
  Azure Functions". Evidence: `evidence/learn_probe_auto.json`.
- **Tests (actual):** 5 passed (4 offline, 1 live). Evidence: `evidence/pytest_episode01.txt`.
- **Re-recorded with the capture harness (2026-12-01 UTC, clean tree at commit `11ed76b`):** same results — negotiated
  `2025-06-18`, 3 tools, `is_error: false`; `--mode 2026-07-28` exits 1 with the validation error; `uv run pytest -q`
  8 passed (the test suite has grown since the first recording). Evidence: `evidence/captures/*.json`.

### What the negotiated version tells you
The course targets MCP **2026-07-28**, which is stateless. This server answered with **2025-06-18**, and the SDK's
default `mode="auto"` fell back to the older handshake automatically. Forcing `--mode 2026-07-28` fails with a
validation error, because the reply lacks fields the new revision requires (`evidence/learn_probe_modern_only.summary.md`).
Real deployments mix revisions. Always check which one you got.

## Troubleshooting
| Symptom | Likely cause | Diagnose | Fix | Verify |
|---|---|---|---|---|
| `ModuleNotFoundError: No module named 'mcp_course_client'` from `uv run pytest` | at tags `ep01-end`…`ep05-end` the client is not on the test path (fixed on `main`) | run from `src/python-client` | `uv run python -m pytest -q`, or use `main` | tests collect and pass |
| No MCP tools in the Copilot tools picker | Copilot not signed in, or MCP disabled by plan or organisation policy | Accounts menu; Copilot status; ask your admin about the MCP policy | sign in or use the SDK path | the tools picker lists 3 tools |
| Server shows as stopped or untrusted | trust request declined | Chat → Customizations → MCP Servers | start the server and accept trust after checking the URL | server status "running" |
| `405 Method Not Allowed` in a browser | the endpoint is for MCP clients (Streamable HTTP POST), not browsers | — | use VS Code or the SDK | probe exit 0 |
| `ConnectError` / timeout | proxy or firewall blocks learn.microsoft.com | `curl -sI https://learn.microsoft.com` | configure the proxy (`HTTPS_PROXY`) or use another network | probe exit 0 |
| The model answers without calling a tool | it used its own training data | expand the response: no tool call shown | ask it explicitly to use the Microsoft Learn tools | tool call visible with a result |
| `ValidationError ... resultType` | forced a protocol revision the server doesn't speak | check `--mode` | use the default `auto` | negotiated version printed |

## Cleanup
Nothing to clean up: no cloud resources, no keys. Remove the `microsoft-learn` entry from `.vscode/mcp.json` to disconnect.

## Exercise
`exercises/01/README.md`, with its tested solution in `solutions/01/`.
