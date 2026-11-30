# Lab specifications — all ten episodes (dependency-aware)

Each lab ends with an independently verifiable outcome. Episodes 1–5 need no Azure subscription. "Expected" means
designed behaviour. Only Episode 1 has actual results so far.

## Ep1 — MCP Explained: Connect AI Agents to Real Tools (15 min) — IMPLEMENTED
- **Start:** VS Code + Git (+ Copilot for the host path). **End tag:** `ep01-end`.
- **Build:** `.vscode/mcp.json` → Microsoft Learn MCP server; `src/python-client/mcp_course_client/learn_probe.py` (SDK path, no Copilot needed).
- **Verify:** real `microsoft_docs_search` call. SDK path: PASS (2026-11-30). Copilot path: owner recording.
- **Teaches:** model vs host vs client vs server; tools/resources/prompts; trust; retrieved vs model knowledge; negotiated protocol revision.
- **Exercise:** call `microsoft_code_sample_search` with a language filter (solution tested).

## Ep2 — MCP Architecture with MCP Inspector (18 min)
- **Start:** `ep01-end` + Node 24 LTS + pinned Inspector (`scripts/inspector`). The supplied known-good sample server is
  an early build of the Ep3 diagnostics server, tagged `ep02-sample`, so Ep2 does not depend on writing code.
- **Steps:** `npx` the pinned Inspector (CLI and web) → connect over stdio → `server/discover` vs legacy `initialize`
  (side-by-side, `--protocol-era`) → tools/list → schemas → valid call → invalid call (schema error vs tool `isError`) →
  stdio vs local Streamable HTTP → why `print()` corrupts stdio (live demo of the failure).
- **Verify:** discover and invoke tools without any model. Tests: Inspector CLI `--format json` assertions in CI.
- **Gate:** fetch the spec stdio and Streamable HTTP pages verbatim before writing narration.

## Ep3 — First MCP Server with Python (22 min)
- **Start:** `ep02-end`. **Build:** `uv init` → `mcp==2.3.0` → a short weather adaptation (attributed to the official
  tutorial; offline fixtures for tests; live NWS optional, US-only) → introduce the DevOps scenario →
  `sample-data/telemetry/*.json` → `devops_core.health` / `devops_core.errors` (pure functions) → `MCPServer` tools
  `get_application_health`, `get_error_summary` → stderr logging → Inspector + Copilot → pytest.
- **Verify:** both tools return results that validate against `contracts/tool-contracts.v1.json`; stdout-clean test.

## Ep4 — Tools, Resources, Prompts and Python Clients (25 min)
- **Start:** `ep03-end`. **Build:** synthetic docs (one with a planted injection line) → `docs://project/index` +
  template `docs://project/{doc_id}` with allow-list → `search_project_docs` → prompt `investigate_incident` → full
  `mcp_course_client` (discover, call, read resource, get prompt) → validation + rejection demos.
- **Verify:** client exercises all three primitives; traversal (`../../etc/passwd`, absolute URI) and unknown ids are
  rejected; injection text is returned as labelled untrusted data and triggers nothing.
- **Note:** VS Code resource/prompt support is shown only if verified on the recording machine (host capabilities vary).

## Ep5 — MCP Servers with C# and .NET (22 min)
- **Start:** `ep04-end` + .NET 10.0.107. **Build:** `dotnet new` → `ModelContextProtocol` 2.4.0 + Hosting 10.0.15 (lock
  file) → DI + stderr logging → `get_application_health` (same contract) → SQLite repository (Microsoft.Data.Sqlite) with
  seed items → `get_work_item`, `list_work_items`, `prepare_work_item` → optional `create_work_item` with approval CLI +
  idempotency → Inspector → Python client against the C# server → normalised comparison.
- **Verify:** xUnit + shared contract tests pass for **both** servers. Duplicate create returns `created=false`.
- **Known difference (tested):** C# returns text-only results by default → contract normalisation (ADR-04).

## Ep6 — Deploy to Azure Functions (25 min) — needs owner cost authorization
- **Start:** `ep04-end` (Python logic). Install Core Tools, azd and Azurite (pinned versions recorded).
- **Steps:** region and cost review → dedicated resource group `rg-mcpcourse-<suffix>` →
  `azd init --template remote-mcp-functions-python -e mcpserver-python` (pinned commit `d6d67a38`) → review the bicep and
  `host.json` (note the Preview extension bundle and the beta `azure-functions`) → Azurite + local run → adapter tools
  call `devops_core` → local MCP call → owner authorization → `azd up` → real endpoint → documented auth → remote tool call.
  Aside: SDK self-hosting is **preview**.
- **Verify:** a remote call returns `devops_core` output (a unique synthetic marker proves which code ran).
- **Gate:** resolve the auth-default contradiction (key vs built-in auth) with the deployed app.

## Ep7 — Secure with Microsoft Entra ID (20 min)
- **Steps:** inspect key access → limits of shared keys → built-in Entra auth (preview) → app registration, audience,
  app roles `diagnostics.read` / `workitems.write` → approved client identities → token via Azure CLI / VS Code sign-in
  (no secrets in code) → authorised OK → no token 401 → wrong role 403 → write needs `workitems.write` → bypass check
  (key path disabled) → sanitised audit log.
- **Verify:** only approved identities perform permitted actions. Tests are live integration and marked as such.

## Ep8 — Foundry agents (20 min)
- **Steps:** Foundry prerequisites and model cost → agent with sandbox instructions → connect the MCP endpoint
  (project managed identity, audience = Application ID URI) → tool discovery → investigate the synthetic incident →
  inspect real arguments and responses → denied write → explain OAuth identity passthrough (not built).
- **Verify:** agent run trace shows real remote tool calls. A screen recording is required (no invented portal screens).

## Ep9 — APIM + API Center (20 min)
- **Steps:** tier and cost review → Developer instance → import diagnostics OpenAPI → choose read-only operations →
  expose as MCP tools (tools only) → test → `rate-limit-by-key` → bounded 429 test (≤ 20 calls) → existing-MCP gateway
  over the Functions endpoint (tools + resources, not prompts) → API Center Free registration → comparison.
- **Verify:** gateway endpoint works; 429 observed within the bound; catalog entry visible.
- **Known issues to show:** response body logging breaks streaming; never read `context.Response.Body`.

## Ep10 — Production capstone (20 min)
- **Steps:** architecture → APIM `validate-azure-ad-token` → backend credential → identity chain test → Foundry via
  APIM → investigation → draft → unauthorised write rejected → human approval CLI → approved sandbox write →
  independent verification (Table storage query) → idempotent replay + bounded retries → sanitised monitoring →
  acceptance suite → cost review → `azd down` + APIM delete + inventory check → extension exercise.
- **Verify:** the acceptance suite passes. Production-readiness checklist states what is still missing for real enterprise
  use: private networking, Key Vault rotation, SLA tier, load testing, threat modelling, change management.
