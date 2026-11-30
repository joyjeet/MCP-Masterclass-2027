# MCP-Masterclass-2027 — rules for Claude sessions

Course repo for "MCP — From Fundamentals to Production with Microsoft AI". Governance (requirements, decisions, tasks,
handoffs, result/ exports, validation ZIP) lives in the maintainer's private production repository (not published)
(`project_state/`, requirements MCPC-*, tasks T-MCPC-*). Do not create competing state here.

- Review gate: implement an episode only after the owner says "continue". Current gate: after Episode 1.
- No Azure resources, spend, remote repository, push or publication without explicit owner authorization.
- Pinned versions only (`VERSIONS.md`). A version change re-runs `scripts/smoke/*` and the episode tests.
- Every evidence file comes from a real run. Remove `Mcp-Session-Id`, tenant, subscription and key values before saving.
- stdio servers log to stderr only. Never `print()` in server code.
- Approval for writes = a human-issued record checked server-side (docs/planning/SECURITY_DESIGN.md). Never trust model fields.
- Label results PASS / FAIL / BLOCKED / NOT RUN; keep unit, mock, local, live-Azure and manual results separate.
- Tests: `cd src/python-client && ../../.tools/bin/uv run pytest -q tests ../../solutions/01` (`MCP_COURSE_OFFLINE=1` skips live tests).
- Publish planning reports to the production repo with `python -m videomaker.mcp_course publish` (run from that repo).
