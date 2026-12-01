# Third-party notices

| Category | Item | Licence | How it is used |
|---|---|---|---|
| Unmodified upstream library | `mcp` 2.3.0 / `mcp-types` 2.3.0 (modelcontextprotocol/python-sdk) | MIT | dependency (uv.lock) |
| Unmodified upstream library | transitive Python deps (pydantic, httpx2, starlette, uvicorn, anyio, pyjwt, …) | per package (see uv.lock) | dependency |
| Unmodified upstream library | `ModelContextProtocol` 2.4.0 (modelcontextprotocol/csharp-sdk) | MIT → Apache-2.0 transition (see upstream LICENSE) | NuGet dependency |
| Unmodified upstream library | `Microsoft.Extensions.Hosting` 10.0.15, `Microsoft.Data.Sqlite` 10.0.15 | MIT | NuGet dependencies (packages.lock.json) |
| Unmodified upstream library | `xunit.v3` 4.0.3 | Apache-2.0 | test dependency |
| Unmodified upstream library | `jsonschema` 4.26.0 | MIT | Python dependency (uv.lock) |
| Unmodified upstream tool | `@modelcontextprotocol/server-everything` 2.4.0 (modelcontextprotocol/servers) | MIT → Apache-2.0 transition (upstream LICENSE) | reference server for Episode 2, installed by `npm ci`; not redistributed |
| Unmodified upstream runtime | Node.js 24.22.3 | MIT | downloaded by `scripts/setup/install_node24.sh` from nodejs.org (checksum-verified); not redistributed |
| Unmodified upstream tool | `@modelcontextprotocol/inspector` 2.17.0 | MIT → Apache-2.0 transition | dev tool (package-lock.json) |
| External service | Microsoft Learn MCP Server, https://learn.microsoft.com/api/mcp | service under Microsoft Learn Terms of Use; repo docs CC BY 4.0, code MIT | called in Episode 1 |
| Adapted public sample (configuration) | `.vscode/mcp.json` snippet from MicrosoftDocs/mcp README @ f0a9478a954c | MIT (LICENSE-CODE) | 6-line configuration, attributed here |
| Idea reference (Ep3) | weather tutorial, modelcontextprotocol.io build-server (2026-07-28) | CC BY 4.0 docs | only the idea of two weather tools (alerts, forecast) is reused; code, data (invented offline fixtures) and text are original |
| Adapted public sample (planned, Ep6) | Azure-Samples/remote-mcp-functions-python @ d6d67a38ac9d | MIT | template-derived adapter; notice retained |
| External documentation references | MCP spec, Microsoft Learn pages, VS Code docs | cited, not reproduced | links |
| Format references only, no code used | WebDevSimplified/mcp-server-and-client (MIT), BarrileteChapin/FCC-MCP-Course (MIT), jamesmontemagno/MonkeyMCP (MIT), techwithtim/PythonMCPServer (**no licence: nothing reused**) | — | — |

Original course code: everything under `src/`, `scripts/`, `exercises/`, `solutions/`, `contracts/`, except the items
above. Original course text: `docs/`, `episodes/`, `workbook/`. Provenance details: `docs/planning/SOURCE_PROVENANCE.csv`.

## Microsoft architecture icons (diagrams only)
The diagrams in `docs/architecture/diagrams/` embed unmodified official icons from Microsoft's
[Azure architecture icons](https://learn.microsoft.com/azure/architecture/icons/) (Azure Public Service Icons V25) and the
Microsoft Entra architecture icons (October 2023). Microsoft permits their use in architectural diagrams, training materials
and documentation; they are not licensed under this repository's MIT or CC BY 4.0 terms, are not redistributed here as a
standalone icon set, and must not be cropped, flipped, rotated or distorted. Product names are trademarks of Microsoft.
Other components are drawn with neutral generic symbols; no third-party logo is reproduced.
