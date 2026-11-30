# Course blueprint — MCP: From Fundamentals to Production with Microsoft AI

**Status 2026-11-30:** Part 1 (Episodes 1–5, local, Python + C#) implemented and tested; each episode has tested
`epNN-start` / `epNN-end` tags and evidence captured from clean commits. Part 2 (Episodes 6–10, Azure) is in development.
Copilot interaction and Windows/Linux commands are not yet verified (see each episode's README).

Independent course by @joyjeetdm. Not sponsored, endorsed or certified by Microsoft or the MCP project.

## Promise
You start by connecting to an existing MCP server. Then you build a local Python server, expand it with resources and
prompts, implement a .NET server against the same contract, deploy the shared logic to Azure Functions, secure it with
Entra ID, connect it to a Foundry agent, and govern it with API Management and API Center. Every episode ends with
something you can verify yourself.

## Audience and assumptions
Developers new to MCP (Python first, C# second), cloud and AI engineers, Microsoft-stack architects. Basic programming
is assumed. MCP knowledge is not. Azure is needed only from Episode 6.

## Episodes (target ≈ 207 min; no filler)
| # | Title (working) | Min | Outcome you can verify | Azure |
|---|---|---|---|---|
| 1 | MCP Explained: Connect AI Agents to Real Tools | 15 | real Microsoft Learn MCP tool call (Copilot or SDK) | no |
| 2 | MCP Architecture Explained with MCP Inspector | 18 | discover + invoke tools with no model; see a schema error | no |
| 3 | Build Your First MCP Server with Python | 22 | two diagnostics tools pass contract tests | no |
| 4 | MCP Tools, Resources, Prompts and Python Clients | 25 | client uses all primitives; traversal + injection rejected | no |
| 5 | Build MCP Servers with C# and .NET | 22 | both languages pass one shared contract suite | no |
| 6 | Deploy an MCP Server to Azure Functions | 25 | remote call runs the shared logic | yes |
| 7 | Secure MCP Servers with Microsoft Entra ID | 20 | 200 / 401 / 403 proven by tests | yes |
| 8 | Connect MCP to Microsoft Foundry AI Agents | 20 | agent trace shows real remote tool calls | yes |
| 9 | MCP with Azure API Management and API Center | 20 | gateway works, bounded 429, catalog entry | yes |
| 10 | MCP Production Masterclass: the DevOps Assistant | 20 | acceptance suite + approved idempotent sandbox write + cleanup | yes |

Details: `LAB_SPECIFICATIONS.md` · dependencies: `EPISODE_DEPENDENCIES.csv` · architecture: `ARCHITECTURE.md` ·
decisions: `ARCHITECTURE_DECISIONS.md` · security: `SECURITY_DESIGN.md` · contracts: `contracts/tool-contracts.v1.json` ·
versions: `VERSIONS.md` · costs: `CLOUD_COST_ESTIMATE.md` · Azure inventory: `AZURE_RESOURCE_PLAN.md` · tests:
`TEST_PLAN.md` · sources: `SOURCE_RESEARCH.md`,
`SOURCE_PROVENANCE.csv`, `SDK_COMPATIBILITY.csv`.

## Pinned baseline (tested where marked)
MCP target 2026-07-28 · Python 3.13.13 + `mcp` 2.3.0 (TESTED) · .NET 10.0.107 + `ModelContextProtocol` 2.4.0 (TESTED) ·
Inspector 2.17.0 (works; needs Node 24 LTS for a supported setup) · VS Code 1.146.0 (Copilot not verified) · Core Tools
4.17.0 / azd 1.40.0 / Azurite 3.38.0 (latest seen; not installed).

## What is uncertain or preview (stated on screen when relevant)
- Functions SDK self-hosting (preview).
- Built-in Entra MCP auth and protected resource metadata on Functions (preview).
- The template's Preview extension bundle and beta Python package.
- The doc contradiction on the default auth mode.
- The Foundry MCP connection page linked as "(preview)".
- The end-to-end Foundry → APIM → Functions identity chain (unverified).
- APIM Developer provisioning time (unverified).
- Model price (not yet chosen).

## Owner decisions needed (MCPC-D01…D07)
- D01: licence (MIT code + CC BY 4.0 text proposed).
- D03: Azure spend authorization for Ep6–10, with subscription, region and a $25 budget alert.
- D04: release option A or B.
- D05: Copilot sign-in and Node 24 install on the recording Mac.
- D06: security contact for SECURITY.md.
- D07: the GitHub publication target when ready (repository name, visibility).
