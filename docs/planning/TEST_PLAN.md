# Test plan — MCP Masterclass 2027

Result vocabulary: **PASS / FAIL / BLOCKED / NOT RUN**. Test types are kept separate: unit, mock, local integration, live
Azure integration and manual product verification. A mock or local test never counts as cloud verification.

| Category | Type | Episode | Tool | Status 2026-11-30 |
|---|---|---|---|---|
| Probe summarisation (tools/result) | unit | 1 | pytest | **PASS** (2) |
| Workspace config valid + secret-free | unit | 1 | pytest | **PASS** (2) |
| Real Microsoft Learn tool call | live integration (public, no Azure) | 1 | pytest `-m live` | **PASS** |
| Copilot discovers + calls Learn tools | manual product verification | 1 | owner recording | NOT RUN |
| SDK protocol compatibility (Py↔Py, Py↔C#, Py↔Learn) | local / live integration | A | scripts/smoke | **PASS** (8/8 expected outcomes, incl. the expected forced-modern failure against Learn) |
| Inspector CLI tools/list | local integration | A/2 | Inspector 2.17.0 | **PASS** on unsupported Node 25 (warning) — re-run on Node 24 |
| Python unit tests (devops_core) | unit | 3–4 | pytest | NOT RUN (not built) |
| .NET unit tests | unit | 5 | xUnit | NOT RUN |
| Shared contract tests (both servers) | local integration | 5 | pytest + jsonschema, driving each server over stdio | NOT RUN |
| Tool discovery / invocation | local integration | 2–5 | mcp.Client, Inspector CLI | NOT RUN |
| Resource retrieval / prompt retrieval | local integration | 4 | mcp.Client | NOT RUN |
| Client interoperability (Py client ↔ C# server) | local integration | 5 | mcp.Client | smoke PASS; full NOT RUN |
| Invalid input / missing data | unit + integration | 2–5 | pytest/xUnit | NOT RUN |
| Unauthorised resource access (traversal) | unit + integration | 4 | pytest | NOT RUN |
| Unauthorised write | integration | 5, 10 | pytest | NOT RUN |
| Approved sandbox write | integration / live Azure | 5, 10 | pytest + independent store query | NOT RUN |
| Duplicate operation prevention | integration | 5, 10 | pytest | NOT RUN |
| Remote endpoint availability | live Azure | 6 | pytest `-m azure` | BLOCKED (no authorization) |
| Authentication / authorization (401/403/role) | live Azure | 7 | pytest `-m azure` | BLOCKED |
| APIM policy behaviour (429, token validation) | live Azure | 9–10 | pytest `-m azure` (bounded) | BLOCKED |
| Foundry integration | live Azure + manual | 8, 10 | run trace capture | BLOCKED |
| Monitoring and log redaction | unit + live | 7, 10 | pytest (redaction function) + App Insights query | NOT RUN |
| Cleanup verification | live Azure | 10 | `az resource list` against inventory | BLOCKED |

CI (planned): GitHub Actions runs **offline** unit, contract and local integration tests only, with actions pinned by
SHA. Live and Azure tests are never run automatically on public pull requests, and secrets are never printed. The `live`
marker test (public Learn server) can be skipped with `MCP_COURSE_OFFLINE=1`.
