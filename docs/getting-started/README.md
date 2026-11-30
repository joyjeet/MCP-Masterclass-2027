# Getting started

1. Install: Git, Python 3.13, [uv](https://docs.astral.sh/uv/) 0.13+, .NET SDK 10.0.107+ (`global.json`), Node.js 24 LTS
   (`scripts/setup/install_node24.sh` installs a checksum-verified copy into `.tools/`). Optional: VS Code with GitHub Copilot (Episode 1).
2. Clone and check out the episode you want: `git checkout ep03-start` (each episode README names its tags).
3. Restore pinned dependencies: `uv sync --locked` (Python), `dotnet restore --locked-mode` (C#), `npm ci` in `scripts/inspector`.
4. Run the tests the episode README lists. Expected and actual results are kept separate in each README.

Offline mode: set `MCP_COURSE_OFFLINE=1` to skip the tests that call the public Microsoft Learn MCP server.
