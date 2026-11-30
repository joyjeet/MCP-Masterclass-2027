# Episode 1 — test results (actual)

Machine: macOS 26 (Darwin 25.6, x86_64), Python 3.13.13, mcp 2.3.0, pytest 9.2.0. Run 2026-11-30 07:23 UTC; re-run with redaction 2026-11-30 08:53 UTC (11 passed: 3 redaction tests added).

| # | Test | Type | Result | Evidence |
|---|---|---|---|---|
| 1 | summarize_tools extracts inputs + required | unit | **PASS** | evidence/pytest_episode01.txt |
| 2 | summarize_result bounds excerpt, flags errors | unit | **PASS** | same |
| 3 | `.vscode/mcp.json` points at the Learn endpoint | unit | **PASS** | same |
| 4 | workspace config contains no key/token/secret/password | unit | **PASS** | same |
| 5 | live Learn server: discover + `microsoft_docs_search` | live integration (public server, no Azure) | **PASS** | same; evidence/learn_probe_auto.json |
| 6 | exercise solution: parse structured/text | unit | **PASS** | same |
| 7 | exercise solution: language mismatch report | unit | **PASS** | same |
| 8 | exercise solution: live `microsoft_code_sample_search` | live integration | **PASS** | evidence/exercise01_solution_output.json |
| 9 | offline mode (`MCP_COURSE_OFFLINE=1`) | unit only | **PASS** (6 passed, 2 skipped as designed) | evidence/pytest_episode01_offline.txt |
| 10 | legacy connect mode | live integration | **PASS** (negotiated 2025-06-18) | evidence/learn_probe_legacy.json |
| 11 | forced 2026-07-28 against Learn server | live integration, negative | **FAIL as expected** (ValidationError: resultType, ttlMs, cacheScope) | evidence/learn_probe_modern_only.summary.md |
| 12 | Copilot in VS Code discovers + calls Learn tools | manual product verification | **NOT RUN** (owner Copilot sign-in; recording item) | — |
| 13 | Windows PowerShell commands | manual | **NOT RUN** | — |
| 14 | Linux commands | manual | **NOT RUN** | — |
| 15 | Metadata passes the channel compliance gate (`compliance.enforce`) | unit (production repo) | **PASS** (containsSyntheticMedia=true, disclosure added) | this session's run, 2026-11-30 |

Actual observations worth teaching:
- the server negotiated **2025-06-18**, not the course target 2026-07-28;
- the server's GET and DELETE return 405, so it offers no standalone SSE stream and no session deletion;
- the code-sample `language` filter is a hint: asking for `python` returned 6 python, 3 bash and 1 shell.

Sanitisation: the SDK logs `Received session ID: …` at INFO on stderr. Since 2026-11-30 08:53 every log record passes `mcp_course_client.redact.RedactingFilter` (session ids, Authorization, function/APIM keys, JWTs, SAS/code params, storage keys), and evidence JSON passes `redact()` before it is written. evidence/learn_probe_auto.stderr.txt shows `Received session ID: [REDACTED]`. Evidence files were checked for session ids and none were found.
