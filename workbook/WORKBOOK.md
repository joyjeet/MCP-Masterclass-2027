# MCP Masterclass 2027 — Workbook (draft, grows with each episode)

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

## Security checklist (applies from Episode 3)
- [ ] stdio servers log to stderr · [ ] validate every argument server-side · [ ] allow-list resources, no paths
- [ ] treat retrieved text as untrusted · [ ] read-only by default · [ ] writes need server-side role + human approval
- [ ] idempotency key on every write · [ ] no secrets in files or logs

## Cloud cost and cleanup checklists (Episodes 6–10)
See docs/planning/CLOUD_COST_ESTIMATE.md and AZURE_RESOURCE_PLAN.md. Set a budget alert first. Delete APIM the same day
you finish with it. Run `azd down` and confirm the resource group is empty.

## Official links
modelcontextprotocol.io · github.com/modelcontextprotocol/python-sdk · github.com/modelcontextprotocol/csharp-sdk ·
github.com/modelcontextprotocol/inspector · github.com/MicrosoftDocs/mcp · github.com/microsoft/mcp-for-beginners
