# Changelog

## 2026-12-02 — Part 1 video published (on `main`; tags not moved)
- README: link to the published Part 1 video (Episodes 1–5) and the course playlist. No code change.

## 2026-12-01 — Episode 1 host-path step matches the recorded session (on `main`; tags not moved)
- Chapter 1 lab step 2 objective is now "Inspect one MCP tool call and approve it if the host requests approval."
  (was "…approve one tool call…"). In the course's recorded VS Code + GitHub Copilot session, Copilot called the
  Microsoft Learn search tool without an approval prompt; whether a host asks depends on its permission level and
  saved approvals. Episode 5 shows the approval prompt for the course server's `prepare_work_item` tool.
- Episode 1 README steps 5–6 updated the same way; the host path is now recorded (2026-12-01) instead of "not run".
- `docs/learning` regenerated (chapter 1 page, PDFs, question bank provenance commit).

## 2026-12-01 — exercise check fix and study-guide update (on `main`; tags not moved)
- Solution 06: `test_functions_exercise.py` now puts `src/table-store` on its import path itself. The documented check
  `cd src/azure-functions && uv run pytest -q ../../solutions/06` failed on its own with
  `ModuleNotFoundError: No module named 'workitem_store'`; it passed in CI only because CI runs it together with
  `tests`. Found by running every exercise check separately. The tag `ep06-end` keeps the old file: run it there as
  `uv run pytest -q tests ../../solutions/06`.
- `docs/learning`: every chapter guide starts with a Quick start page (outcomes, starter tag, recorded commands,
  deliverable, an effort estimate); 13 advanced scenario questions added (82 in total); answer positions rebalanced
  (choice questions A 19, B 22, C 16, D 17 — previously almost always B or C; true/false 4 true, 4 false — previously all
  false). The first commit of this entry gave slightly different counts; these are the counts in `question_bank.json`; observed behaviour separated from protocol requirements
  in four explanations.

## 2026-11-30 — corrections after `ep10-end` (on `main`; tags not moved)
- Episode 9 README: the governed-proxy capture lists 7 tools and **calls 3** read-only tools; the README at `ep10-end`
  said all 7 were called. Corrected.
- Episode 9 README: states that the run-2 captures were taken from `5fcb4e8` with uncommitted capture-harness edits
  (`-dirty`), committed in `ep10-end`.

## 2026-11-30 — Episodes 9 and 10 (tags `ep09-start` … `ep10-end`)
- Episode 9: API Management Basic v2 template (REST → MCP generated tools, governed access to the existing Functions MCP
  server, approval API, policies), API Center registry template, PowerShell guide, cleanup scripts (bash + PowerShell),
  Exercise/Solution 09 (gateway lint, in CI). Live run 2026-11-30: generated tools, bounded rate limit, governance checks
  S1–S8 8/8, API Center `kind: mcp` read back.
- **Known limitation found live:** the native MCP passthrough (`apis` type `mcp`, API version `2025-09-01-preview`) was
  accepted but did not forward to the backend; the course uses a governed HTTP API in front of the Functions MCP endpoint
  instead. The service also required `mcpProperties.endpoints` as a dictionary, not the documented array.
- Episode 10 capstone (`CAPSTONE.md`, `capstone_e2e.py`): Foundry → API Management → Functions → Table Storage with an
  agent identity (certificate), a human approver, gateway-only backend access. Live S9–S15 7/7.
- Episodes 6–8 READMEs link the PowerShell guide; root README episode table updated.

## 2026-11-30 — public repository
- Published at https://github.com/joyjeet/MCP-Masterclass-2027 with tags `ep01-start` … `ep05-end` (Part 1 complete).
- **Known issue in published tags `ep01-end` … `ep05-end`** (found by the first CI run):
  - `src/python-client`: `uv run pytest` fails with `ModuleNotFoundError: No module named 'mcp_course_client'` in a fresh
    environment. Workaround at those tags: `uv run python -m pytest`. Fixed on `main` (`pythonpath` in the pytest config).
  - Windows: `tests/test_canonical.py::test_canonical_vectors_file` fails (file read with the Windows default encoding).
    Fixed on `main` (all course files are read as UTF-8).
  Published tags are never moved; these fixes live on `main`.
- Pre-publication history rewrite (before anything was public): no-reply author identity, local paths removed, channel
  production files moved out. Evidence keeps its original commit ids; see `docs/EVIDENCE_COMMIT_MAP.md`.
- Episodes 2–5: learner READMEs, exercises with tested solutions, evidence captured from clean commits; root docs, offline CI.

## Unreleased (2026-11-30)
- Episode 1 corrections: log/evidence redaction (`mcp_course_client/redact.py`, 3 tests), protocol re-check
  (Learn server still 2025-06-18 at 2026-11-30 08:53 UTC), disclosure wording aligned with the channel gate,
  capstone teaser replaced by a verified Part 1 local preview. The local, never-published tag `ep01-end` moved to the
  corrected commit (no published tag has ever been moved).
- Node 24.22.3 LTS (checksum-verified, isolated in `.tools/`) for MCP Inspector 2.17.0: engine warning gone.

## 2026-11-30 — Phase A + Episode 1 (tags `ep01-start`, `ep01-end`)
