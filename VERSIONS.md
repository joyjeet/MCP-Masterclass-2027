# VERSIONS — MCP Masterclass 2027

Retrieved and tested 2026-11-29/30 (UTC) on macOS 26 (Darwin 25.6, x86_64). This file separates three things that
are easy to confuse:

- the **protocol revision the course targets** (2026-07-28);
- the **protocol each real integration actually negotiated** in a test;
- the **minimum versions the official documentation lists**, which are not a tested combination.

## 1. Protocol

| Item | Value | Evidence |
|---|---|---|
| Course target revision | **2026-07-28** (stateless: no `initialize`, no `Mcp-Session-Id`, `server/discover`, `resultType` on every result) | spec changelog, read 2026-11-29 |
| Python SDK ↔ Python SDK (stdio) | negotiated **2026-07-28** (`mode="auto"`), 2025-11-25 (`mode="legacy"`) | `scripts/smoke/py_stdio_smoke_result.json` |
| Python SDK client ↔ C# SDK server (stdio) | negotiated **2026-07-28** (auto and forced), 2025-11-25 (legacy) | `scripts/smoke/py_to_dotnet_smoke_result.json` |
| Python SDK client ↔ Microsoft Learn MCP Server (remote) | negotiated **2025-06-18**; server issues `Mcp-Session-Id`; forcing 2026-07-28 fails (`ListToolsResult` missing `resultType`, `ttlMs`, `cacheScope`) | `episodes/01-getting-started/evidence/` |
| VS Code 1.146 + Copilot ↔ Learn server | **NOT TESTED** (needs the owner's Copilot sign-in; recording item) | — |
| Azure Functions MCP extension | **NOT TESTED**; revision not stated in the docs read | Episode 6 gate |
| APIM existing-MCP pass-through | docs require backend "MCP version 2025-06-18 or later" | APIM docs, read 2026-11-29 |

Teaching consequence: the course explains 2026-07-28 and shows, with real evidence, that production servers still speak
2025-era revisions. Episodes never claim a 2026-07-28 connection without the negotiated version in the evidence.

## 2. Pinned and tested locally

| Component | Pinned version | Status | Lock |
|---|---|---|---|
| Python | 3.13.13 | TESTED | `src/python-client/.python-version` |
| `mcp` (Python SDK) | **2.3.0** (with `mcp-types` 2.3.0) | TESTED: client, stdio server, remote client | `src/python-client/uv.lock` |
| pytest | 9.2.0 | TESTED | `uv.lock` |
| uv | 0.13.10 | TESTED (installed into `.tools/`, not system-wide) | — |
| .NET SDK | 10.0.107 (LTS line) | TESTED (build + stdio interop) | `global.json` (rollForward latestPatch) |
| `ModelContextProtocol` (C# SDK) | **2.4.0** | TESTED (stdio server, tool call from Python) | `scripts/smoke/dotnet/SmokeServer/packages.lock.json` |
| `Microsoft.Extensions.Hosting` | 10.0.15 (kept on the .NET 10 line; `dotnet add` defaulted to 11.0.0) | TESTED | same |
| MCP Inspector | **2.17.0** | **TESTED** on Node 24.22.3 (no engine warning; `--cli tools/list` exit 0, 2026-11-30). Node 25.9 also worked but with `EBADENGINE` (unsupported) | `scripts/inspector/package-lock.json`, `scripts/smoke/inspector_node24.out` |
| Node.js for Inspector | **24.22.3 LTS** (engine `^22.23.4 || ^24.22.1 || >=26.12.1`) | **TESTED** — official tarball, SHA-256 verified against SHASUMS256.txt, extracted to `.tools/node24` (git-ignored; system Node untouched) | `scripts/setup/install_node24.sh` |
| VS Code | 1.146.0 | installed; MCP config written; Copilot NOT verified | `.vscode/mcp.json` |

## 3. Cloud tooling (Episodes 6–10) — not installed, not tested

| Tool | Documented minimum | Latest release seen 2026-11-29 | Status |
|---|---|---|---|
| Azure Functions Core Tools | 4.8.0 (Foundry page) | 4.17.0 (2026-11-20) | NOT INSTALLED |
| Azure Developer CLI (azd) | 1.23.0 (Foundry page) | 1.40.0 (2026-11-25) | NOT INSTALLED |
| Azurite | not versioned in docs | 3.38.0 (npm) | NOT INSTALLED |
| Azure CLI | — | installed 2.86.0 | present, not used |
| Functions template | `Azure-Samples/remote-mcp-functions-python` @ `d6d67a38ac9d74ba69fd35679e26ba759b8e69c4` | — | inspected, not run |
| Functions extension bundle | template uses **`Microsoft.Azure.Functions.ExtensionBundle.Preview` `[4.*, 5.0.0)`** | — | PREVIEW dependency — pin at Episode 6 |
| `azure-functions` (Python) | template uses `>=2.2.0b3` (beta) | — | BETA dependency — pin at Episode 6 |

Python version note: the Functions scenario quickstart lists Python 3.11; the Foundry page lists Python 3.13+. The
course uses 3.13 locally and will confirm the Functions Flex Consumption runtime version at Episode 6 before recording.

## 4. Rules
- Recorded demos use only the pinned versions above; no unbounded `latest`.
- GitHub Actions (when added) pin actions by commit SHA.
- A version change re-runs `scripts/smoke/*` and the episode tests, and updates this file.
