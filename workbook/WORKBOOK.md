# MCP Masterclass 2027 — Workbook

Free companion to the video course. Mobile-friendly: one column, short sections, copyable commands.

## Course roadmap
1 Connect (Learn MCP) → 2 Inspect (Inspector) → 3 Build (Python) → 4 Extend (resources, prompts, client) →
5 Port (C#) → 6 Deploy (Functions) → 7 Secure (Entra) → 8 Agent (Foundry) → 9 Govern (APIM, API Center) → 10 Capstone

## Prerequisite checklist
- [ ] Git, VS Code · [ ] GitHub Copilot access that allows MCP (or use the Python path) · [ ] Python 3.13 + uv
- [ ] (Ep2+) Node.js 24 LTS · [ ] (Ep5+) .NET 10 SDK · [ ] (Ep6+) Azure subscription you are allowed to spend on,
      Functions Core Tools, azd, Azurite — **paid services; see the cost chapter**

## Episode 1 — lab summary
Objectives, steps, commands for macOS / Linux / Windows, verification and troubleshooting: `episodes/01-getting-started/README.md`.
Key idea: model ≠ host ≠ client ≠ server. Check that answers are grounded in what tools returned. Check the negotiated
protocol revision.

## Episodes 2–10 — lab summaries
| Ep | Lab | Key idea | Verify |
|---|---|---|---|
| 2 | `episodes/02-mcp-inspector` | the protocol is JSON-RPC you can read | Inspector shows the negotiated revision |
| 3 | `episodes/03-python-server` | tools validate every argument server-side | `uv run pytest` green; Inspector lists tools |
| 4 | `episodes/04-tools-resources-prompts` | tools act, resources are read, prompts are templates | the Python client lists all three |
| 5 | `episodes/05-dotnet-server` | same contract in C#; writes need approval | `dotnet test` green; the approval flow refuses without `y` |
| 6 | `episodes/06-azure-functions` | remote MCP over Streamable HTTP on Flex Consumption | `tools/list` through `/runtime/webhooks/mcp` |
| 7 | `episodes/07-entra-identity` | identity comes from a validated token, never a header | spoofed headers ignored; roles from Entra |
| 8 | `episodes/08-foundry-agent` | the model proposes, you approve each tool call | denied calls never reach the server |
| 9 | `episodes/09-api-management` | REST→MCP (tools only), gateway governance, API Center is a catalog | `429` under load; direct backend calls refused |
| 10 | `episodes/10-table-storage` + `CAPSTONE.md` | approvals, idempotency, one-partition transactions; human approves every write | S1–S15 checks |

Windows: every Azure command in PowerShell 7 syntax is in `docs/azure-deployment/POWERSHELL.md`.

## Exercises and solutions
`exercises/NN/README.md` → tested solutions in `solutions/NN/` (CI runs them offline). Episode 9's exercise is a
gateway-configuration lint; Episode 10's closes an approval loop.

## Security checklist (applies from Episode 3)
- [ ] stdio servers log to stderr · [ ] validate every argument server-side · [ ] allow-list resources, no paths
- [ ] treat retrieved text as untrusted · [ ] read-only by default · [ ] writes need server-side role + human approval
- [ ] idempotency key on every write · [ ] no secrets in files or logs

## Cloud cost and cleanup checklists (Episodes 6–10)
See docs/azure-deployment/COST_ESTIMATE.md (with the course's own run costs). Set a budget alert first (it notifies; it
does not stop spending). Deploy API Management last and delete it the same day. Clean up with `scripts/cleanup/cleanup.sh`
(or `.ps1`), which checks the group's tags, deletes by exact name, purges only what you name, and verifies.

## Official links
modelcontextprotocol.io · github.com/modelcontextprotocol/python-sdk · github.com/modelcontextprotocol/csharp-sdk ·
github.com/modelcontextprotocol/inspector · github.com/MicrosoftDocs/mcp · github.com/microsoft/mcp-for-beginners
