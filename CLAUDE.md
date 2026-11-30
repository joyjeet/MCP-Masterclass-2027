# MCP-Masterclass-2027 — rules for Claude sessions

Public course repository for "MCP — From Fundamentals to Production with Microsoft AI". Course governance (requirements,
decisions, tasks, handoffs, validation archives) lives in the maintainer's private production repository, not here.

- Learner history is linear: `epNN-start` / `epNN-end` tags, each tested. **Never move a published tag**; corrections get a new
  tag (e.g. `ep03-end-r1`) and a CHANGELOG entry.
- Evidence (`episodes/*/evidence/captures/*.json`) comes only from real runs of `scripts/capture/*`, on a clean tree. Never edit it by hand.
  Remove session ids, keys, tenant/subscription ids and local paths (the capture tool normalises paths).
- Pinned versions only (`VERSIONS.md`, lock files). A version change re-runs the smoke tests and every episode's tests.
- stdio servers log to stderr only. Never `print()` in server code.
- Approval for writes = a human-issued record checked server-side. Never trust model-supplied fields.
- Label results PASS / FAIL / BLOCKED / NOT RUN; keep unit, mock, local, live-Azure and manual results separate.
- Azure (Part 2): only inside the one dedicated, recorded course resource group, through the maintainer's scope guard; CI never
  deploys. Never commit subscription/tenant ids, keys, `.azure/`, `local.settings.json`.
- Commit identity for this repository: the GitHub no-reply address. No private e-mail addresses, local paths or private repo names in files.
- Tests: `MCP_COURSE_OFFLINE=1`, then `src/python-server: uv run pytest -q tests ../../solutions/0{2,3,4,5}`,
  `src/python-client: uv run pytest -q tests ../../solutions/01`, `src/dotnet-server: dotnet test`.
