# MCP Masterclass 2027: Model Context Protocol from Fundamentals to Production with Microsoft AI

Hands-on course code for the YouTube course on [@joyjeetdm](https://www.youtube.com/@joyjeetdm). You build one coherent
project, a **DevOps assistant for a fictional company (Contoso Orders)**, in **Python and C#**, test it with real protocol
tools, then take it to **Azure**.

> Independent educational content. Not sponsored, endorsed or certified by Microsoft or the MCP project.
> All incident data is **synthetic**. Nothing here connects to a real production, employer or customer system.

## Two standalone masterclasses
| Part | Title | Episodes | Needs Azure? |
|---|---|---|---|
| 1 | **MCP Full Course for Developers — Python and C#** | 1–5 | **No** |
| 2 | **MCP on Azure — Deploy, Secure and Govern AI Agent Tools** | 6–10 | Yes (see [cost warning](#cloud-costs)) |

| # | Episode | Folder | Start / solution |
|---|---|---|---|
| 1 | MCP Explained: Connect AI Agents to Real Tools | [episodes/01-getting-started](episodes/01-getting-started/) | `ep01-start` / `ep01-end` |
| 2 | MCP Architecture Explained with MCP Inspector | [episodes/02-mcp-inspector](episodes/02-mcp-inspector/) | `ep02-start` / `ep02-end` |
| 3 | Build Your First MCP Server with Python | [episodes/03-python-server](episodes/03-python-server/) | `ep03-start` / `ep03-end` |
| 4 | MCP Tools, Resources, Prompts and Python Clients | [episodes/04-tools-resources-prompts](episodes/04-tools-resources-prompts/) | `ep04-start` / `ep04-end` |
| 5 | Build MCP Servers with C# and .NET | [episodes/05-dotnet-server](episodes/05-dotnet-server/) | `ep05-start` / `ep05-end` |
| 6 | Deploy an MCP Server to Azure Functions | [episodes/06-azure-functions](episodes/06-azure-functions/) | `ep06-start` / `ep06-end` |
| 7 | Secure MCP Servers with Microsoft Entra ID | [episodes/07-entra-identity](episodes/07-entra-identity/) | `ep07-start` / `ep07-end` |
| 8 | Connect MCP to Microsoft Foundry (human approval) | [episodes/08-foundry-agent](episodes/08-foundry-agent/) | `ep08-start` / `ep08-end` |
| 9 | Govern MCP Tools with Azure API Management and API Center | [episodes/09-api-management](episodes/09-api-management/) | `ep09-start` / `ep09-end` |
| 10 | Capstone: approval-gated DevOps assistant (Foundry → API Management → Functions → Table Storage) | [episodes/10-table-storage](episodes/10-table-storage/) ([CAPSTONE.md](episodes/10-table-storage/CAPSTONE.md)) | `ep10-start` / `ep10-end` |

**Watch Part 1 (Episodes 1–5, 2 h 2 min):** [MCP Full Course 2027 — Build MCP Servers with Python & C#](https://youtu.be/CGLqgLtRvOI)
· playlist [MCP Masterclass 2027](https://www.youtube.com/playlist?list=PLXhsy3riXwyw). Chapters in the video description
jump to each episode and lab step. Part 2 (Episodes 6–10, Azure) links are added here once it is public.

**Prefer shorter lessons?** The same Part 1 as five standalone modules, one per episode, in the YouTube course
[MCP Masterclass 2027 — Python, C# & Azure](https://www.youtube.com/playlist?list=PLVMOw9kx_Hjk) (released 1–4 December 2026;
Part 2 modules 6–10 join the same course).

## What you will learn
Connect an existing MCP server (Microsoft Learn) · inspect the protocol with MCP Inspector · build a Python MCP server
with tools, resources and prompts · write a capability-aware client · build the same contract in C# · prove Python ↔ C#
interoperability with contract tests · enforce security boundaries (allow-lists, traversal, size limits, prompt-injection
containment) · human approval + idempotency for the only write · then (Part 2) Azure Functions, Microsoft Entra ID,
Microsoft Foundry agents, Azure API Management and API Center.

## Free study guides and workbooks
Every chapter has a printable, searchable study guide (objectives, concepts, the lab with tested commands, code with
file and line references, troubleshooting, knowledge checks with separate answers, an exercise and a checklist), plus
two part workbooks, a complete handbook, a command cheat sheet, an architecture guide, an Azure setup and cleanup guide
and a capstone guide. Start here: **[docs/learning](docs/learning/README.md)**.

## Quick start (Part 1, local)
Prerequisites: Git, Python 3.13 + [uv](https://docs.astral.sh/uv/), .NET SDK 10.0.107+, Node.js 24 LTS (or run
`scripts/setup/install_node24.sh`). No account or key is needed.
```bash
git clone https://github.com/joyjeet/MCP-Masterclass-2027.git
cd MCP-Masterclass-2027
(cd scripts/inspector && npm ci)
(cd src/python-server && uv sync --locked && uv run pytest -q)
(cd src/dotnet-server && dotnet test)
```
Then open [Episode 1](episodes/01-getting-started/). Each episode README lists the starting tag, exact commands for
macOS / Linux / Windows (with which ones were actually tested), expected vs actual output, troubleshooting, an exercise and
a tested solution.

## Architecture
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/architecture/diagrams/png/00-course-overview.dark.png">
  <img src="docs/architecture/diagrams/png/00-course-overview.png" width="560" alt="Course overview. Part 1, on your machine with no Azure: hosts such as VS Code with GitHub Copilot, MCP Inspector and the course's Python client connect over stdio to a Python and a C# MCP server that share one tool contract; the Python server uses devops_core with synthetic data, the C# server keeps sandbox work items in SQLite. Part 2, in one Azure resource group: a Microsoft Foundry model calls the tools through API Management, which validates Microsoft Entra ID tokens and forwards to Azure Functions; work items reach Table Storage only after a human approval.">
</picture>

- **Part 1 (local):** hosts connect over stdio to a Python and a C# server that share
  [one tool contract](contracts/tool-contracts.v1.json); writes go to a SQLite sandbox after a human approval.
- **Part 2 (Azure):** Foundry → API Management → Azure Functions → MCP tools → Table Storage, run and verified on 2026-11-30.

Thirteen diagrams with numbered flows, security boundaries and limitations: **[docs/architecture](docs/architecture/)**.

## Repository map
| Path | Content |
|---|---|
| `src/python-server` | `devops_core` (business logic), DevOps + offline weather MCP servers, tests |
| `src/python-client` | Episode 1 probe + Episode 4 client |
| `src/dotnet-server` | C# server + xUnit tests |
| `contracts/` | tool contract, SQLite schema, canonical-hash vectors (shared by both languages) |
| `sample-data/` | synthetic telemetry and documents (one contains a **planted prompt injection** for Episode 4) |
| `episodes/NN-*/` | lab README, script, storyboard, recording plan, metadata, test results, evidence |
| `exercises/`, `solutions/` | exercises and separately tested solutions |
| `scripts/` | setup, Inspector pin, smoke tests, evidence capture |
| `docs/` | getting started, architecture, security, Azure setup and cleanup, troubleshooting |
| `docs/learning/` | study guides, workbooks, cheat sheet, knowledge checks (PDF + Markdown) |
| `workbook/` | earlier printable course workbook (Markdown) |

## Security
Read [SECURITY.md](SECURITY.md) and [docs/security](docs/security/). In short: read-only by default; the only write
needs a human-issued approval the model cannot create; retrieved text is data, never instructions; no secrets in the repo.

## Cloud costs
Part 2 creates billable Azure resources. **Budget alerts do not stop billing.** Follow
[docs/azure-setup](docs/azure-setup/) and always finish with the cleanup steps (delete the one resource group you created).

## Troubleshooting
Each episode has its own table. Cross-cutting issues: [docs/troubleshooting](docs/troubleshooting/).

## License and attribution
Original course code: MIT. Original course text and diagrams: CC BY 4.0. See [LICENSE](LICENSE), [LICENSE-CONTENT.md](LICENSE-CONTENT.md) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Built with the official MCP SDKs, MCP Inspector and the MCP reference
servers. Microsoft, Azure, GitHub Copilot and other names are trademarks of their owners.

## AI transparency
The course videos use AI-assisted scripting, synthetic narration (the channel owner's consented AI voice) and digitally
created visuals. Terminal output shown in the course comes from real runs saved under `episodes/*/evidence/`.
