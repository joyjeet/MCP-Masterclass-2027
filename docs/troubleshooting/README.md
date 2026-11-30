# Troubleshooting (cross-cutting)

| Symptom | Cause | Fix |
|---|---|---|
| `npm WARN EBADENGINE` | unsupported Node (25.x) | `scripts/setup/install_node24.sh`, put `.tools/node24/bin` first in PATH |
| stdio client: `Connection closed` / `JSONDecodeError` | server wrote to stdout or crashed | log to stderr only; run the server alone to read the error |
| `uv sync --locked` fails | lock out of date | `uv lock`, commit `uv.lock` |
| `.NET`: `You must install .NET to run this application` | apphost cannot find a Homebrew runtime | `dotnet run --project ...` or `dotnet <dll>`, or set `DOTNET_ROOT` |
| `dotnet test`: VSTest not supported | .NET 10 + xunit.v3 | keep the `test.runner` entry in `global.json` |
| Microsoft Learn server negotiates an older revision | that is what it supports on that day | use `auto` mode, don't force `2026-07-28` |
| Inspector rejects an error result | `structuredContent` on an `isError` result | send the JSON error as text only |
