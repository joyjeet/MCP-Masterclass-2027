# Architecture — DevOps AI Assistant with MCP

> **Historical design document.** This was the plan written before the episodes were built. All ten episodes now exist
> and the Azure path was run and verified on 2026-11-30; some choices changed (for example API Management **Basic v2**
> instead of Developer tier, a separate certificate-based agent identity instead of the Foundry project identity, and a
> governed HTTP proxy because the native MCP passthrough did not forward). For the current, verified architecture see
> **[docs/architecture](../architecture/)**. Data is entirely fictional.

Original status line: DESIGNED (2026-11-30), before the episodes were built.

## 1. Scenario
A fictional company runs a sample **Orders API** that has a synthetic database-connection fault. A developer asks:
*"Investigate why the Orders API is unhealthy, retrieve relevant documentation and prepare a development work item for
review."* The agent discovers authorised tools, gathers evidence, drafts a work item and creates it only after an
independently enforced human approval.

## 2. The four roles (taught in Episode 1, used throughout)
| Role | In this course | Not to be confused with |
|---|---|---|
| **Model** | the LLM in Copilot (Ep1–5) or the Foundry agent's model (Ep8–10) | MCP does not provide a model |
| **Host** | VS Code, the Foundry agent runtime, or our Python script | — |
| **Client** | the MCP client inside the host (one per server connection); `mcp.Client` in our code | the model |
| **Server** | Microsoft Learn MCP (Ep1), our Python and C# servers, the Functions endpoint, the APIM endpoints | a REST API (APIM can *wrap* one) |

## 3. Components (minimum cohesive set)
```
                         ┌──────────────── local (Episodes 1-5, no Azure) ───────────────┐
 VS Code + Copilot ──────┤ stdio ─► python-server  (diagnostics: health, errors, docs,   │
 python-client (SDK) ────┤          resources docs://project/*, prompt investigate_...)  │
 MCP Inspector ──────────┤ stdio ─► dotnet-server  (health + work items, SQLite sandbox) │
                         │ shared: devops_core (pure Python logic) · contracts/*.json     │
                         │         sample-data/ (synthetic Orders API telemetry + docs)   │
                         └──────────────────────────────────────────────────────────────┘
                         ┌──────────────── Azure (Episodes 6-10, owner-authorized) ──────┐
 Foundry agent ─(Entra project MI)─► APIM (Developer tier) ─► Function app (Flex Consumption)
                         │   ├─ /mcp  governed pass-through to the Functions MCP endpoint │
                         │   └─ REST->MCP over the diagnostics REST operations (tools only)│
                         │ Function app: MCP extension tools calling devops_core           │
                         │             + HTTP-trigger diagnostics REST API (same app)       │
                         │             + work-item store in the app's own Storage account   │
                         │               (Table storage; idempotent insert)               │
                         │ API Center (Free plan): catalog entry — discovery, NOT access control
                         │ Application Insights: sanitized traces                          │
                         └──────────────────────────────────────────────────────────────┘
```

### Why this shape
- **One business-logic package (`devops_core`)**, imported by the stdio server (Ep3–4) and by the Functions extension
  adapter (Ep6). The Functions extension is a separate *hosting and transport adapter*, not the local SDK server
  redeployed. SDK self-hosting on Functions is documented as **preview** and is shown only as an optional aside.
- **The diagnostics REST API lives in the same Function app** as HTTP triggers, so Episode 9's REST→MCP scenario needs no
  extra compute resource.
- **Work items:** C# + SQLite locally (Ep5, cross-language interoperability). In Azure the write path runs in the Python
  Function app against Table storage in the storage account the template already creates, so no separate .NET cloud
  backend is deployed. Both implement the same contract and run the same contract tests.
- **APIM Developer tier:** the cheapest tier in the MCP-supported list (no SLA, suitable for learning). Created for the
  recording window and deleted afterwards.

## 4. Identity chain (target for Episode 10 — UNVERIFIED)
1. Foundry agent → APIM: Microsoft Entra token for the **project managed identity**, audience = API's Application ID URI;
   APIM `validate-azure-ad-token` checks tenant, audience and the app role (`diagnostics.read` / `workitems.write`).
2. APIM → Function app: backend credential (function key in an APIM named value backed by Key Vault, or managed
   identity if supported for the extension endpoint — decided in Episode 7 from the docs and a test).
3. Function app: re-checks the role claim forwarded by APIM for write operations, and the approval record.
4. Bypass check: the Function app's own endpoint must reject direct calls without the backend credential (tested).

Documented constraint: for Entra, **Functions supports only the project managed identity** (agent identity is not
supported) and relies on built-in authentication, which the tutorial marks **preview**. If the end-to-end chain is not
supported as designed, Episode 10 uses a documented alternative and says why on screen.

## 5. Protocol posture
The course targets MCP **2026-07-28** and shows the real negotiated revision every time. On 2026-11-30 the Microsoft Learn
server negotiated **2025-06-18**, and our SDK servers negotiated **2026-07-28**. APIM's existing-server mode requires
backend revision 2025-06-18 or later.

## 6. Out of scope (deliberately)
Container Apps (only mentioned as the private-network option the Foundry page names); a third language; real Azure
DevOps or GitHub writes; any customer or employer data; always-on resources.
