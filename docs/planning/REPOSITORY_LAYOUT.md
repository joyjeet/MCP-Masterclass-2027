# Repository layout — MCP-Masterclass-2027

Location: `MCP-Masterclass-2027` (local git, branch `main`, **no remote**). It is separate from the private
production app of the maintainer. No pre-existing course workspace was found on 2026-11-30.

```
MCP-Masterclass-2027/
  README.md  LICENSE (MIT, PROPOSED)  SECURITY.md  THIRD_PARTY_NOTICES.md  VERSIONS.md  CLAUDE.md  global.json  .gitignore
  .vscode/mcp.json                 Episode 1 workspace config (Microsoft Learn MCP server, no secrets)
  contracts/tool-contracts.v1.json shared tool/resource/prompt contract (both languages)
  docs/planning/                   architecture, ADRs, security, labs, tests, costs, release (sources of the result/ reports)
  episodes/NN-*/                   lab README (LAB.md in Ep1), TEST_RESULTS.md, evidence/ (sanitised actual outputs)
  src/python-client/               mcp_course_client (Ep1 probe; Ep4 full client) + uv.lock
  src/python-server/               Ep3-4 diagnostics server + devops_core            (planned)
  src/dotnet-server/               Ep5 C# server + SQLite + packages.lock.json       (planned)
  src/diagnostics-api/             OpenAPI spec for the REST operations (Ep9)        (planned)
  src/azure-functions/             Ep6 adapter derived from the pinned template      (planned)
  infrastructure/{functions,foundry,apim}/  bicep / policy XML, resource inventory  (planned)
  sample-data/                     synthetic telemetry, docs (incl. one planted prompt-injection doc)   (planned)
  scripts/smoke/                   compatibility smoke tests (Python, C#, Inspector) + results
  scripts/inspector/               pinned Inspector package.json + package-lock.json
  exercises/NN/  solutions/NN/     learner exercises and separately tested solutions
  workbook/                        course workbook sources                          (planned)
  .github/workflows/               offline CI only; actions pinned by SHA           (planned)
```

## Episode states
There is one canonical `src/`. Each episode is a pair of git tags: `epNN-start` (the state the viewer begins from) and
`epNN-end` (the solution). `episodes/NN-*/LAB.md` lists the exact changed files between the two tags. Tags are created
locally when an episode is accepted. Nothing is pushed until the owner approves publication.

## Never in the repo
Credentials, keys, tokens, `local.settings.json`, `.env`, `.azure/`, tenant or subscription ids, employer or customer data,
rendered media.
