# Changelog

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
