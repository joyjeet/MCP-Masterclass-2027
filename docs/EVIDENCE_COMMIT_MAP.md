# Evidence commit map

Evidence files record the commit they were captured at (`git_commit`, `git_describe`). Before publication the history was
rewritten on 2026-11-30 to (1) replace the author e-mail with the GitHub no-reply address, (2) remove local file-system
paths from planning documents, and (3) move channel-production files (narration scripts, storyboards, recording plans,
YouTube metadata, competitor and release planning) out of this learning repository, and (4) replace a placeholder clone URL
with the real one. No source code, test, sample data or
evidence changed. Evidence files are never edited by hand, so they keep the original ids. This table maps them:

| Commit recorded in evidence | Commit in this history | Subject |
|---|---|---|
| `76d85d0` | `d17272c` | Episode 2: client-capability gating demo (get-roots-list appears only when the client decl |
| `3a2fc50` | `93b4ead` | Episode 3: Python MCP servers (offline weather warm-up, DevOps diagnostics on devops_core) |
| `8c6c1dc` | `a28b2c3` | Episode 4: approved docs boundary (allow-list, traversal, size), search tool, resources +  |
| `ad71048` | `8b0cd80` | Episode 5: C# MCP server (DI, stderr logging, SQLite sandbox work items, human approval +  |

`87e7432` (cited only by `episodes/05-dotnet-server/evidence/captures/inspector-error-structured-BEFORE-FIX.json`) belongs
to the earlier development history and is not part of this repository. See `episodes/05-dotnet-server/evidence/HISTORICAL_CAPTURES.md`.
Verify a mapping: `git diff --stat <new>^ <new>` shows the same source changes the evidence describes.
