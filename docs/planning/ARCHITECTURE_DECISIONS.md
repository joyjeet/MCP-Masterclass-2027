# Architecture decisions (ADRs) — MCP Masterclass 2027

Status keys: **ACCEPTED** (fixed by evidence), **PROPOSED** (awaiting owner review), **PENDING-VERIFY** (decided, must be
re-checked at the named episode before recording).

| ID | Decision | Status | Evidence / reason | Revisit |
|---|---|---|---|---|
| ADR-01 | Target protocol **2026-07-28**; always display the negotiated revision; teach legacy fallback | ACCEPTED | spec changelog; Learn server negotiated 2025-06-18; SDK smoke negotiated 2026-07-28 | each episode |
| ADR-02 | Python 3.13 + `mcp==2.3.0` (`MCPServer`, `mcp.Client`), uv lockfile | ACCEPTED | install + 3 smoke tests PASS | new SDK release → re-run smoke |
| ADR-03 | .NET 10 LTS (SDK 10.0.107) + `ModelContextProtocol` 2.4.0 + Hosting 10.0.15, NuGet lock file | ACCEPTED | build + interop PASS; Hosting 11.x avoided to stay on LTS | Ep5 |
| ADR-04 | Contract normalisation: structuredContent **and** a JSON text block in both languages | ACCEPTED | C# 2.4.0 returned text-only, Python returned structured | Ep5 |
| ADR-05 | Shared `devops_core` package; Functions **MCP extension** as a separate adapter; SDK self-hosting only as a preview aside | PENDING-VERIFY | tutorial: SDK hosting "currently in preview"; template uses **Preview extension bundle** + beta `azure-functions` | Ep6 |
| ADR-06 | Episode 6 uses the documented default key access first (`mcp_extension` system key, `x-functions-key`), then Episode 7 switches to built-in Entra auth (preview) | PENDING-VERIFY | scenario page says built-in auth "enabled by default", tutorial says key default; template host.json sets webhook level Anonymous — **contradiction must be resolved by a real deploy** | Ep6/Ep7 |
| ADR-07 | Foundry → Functions with **project managed identity** (Entra); OAuth identity passthrough explained, not built | PENDING-VERIFY | Functions supports only project MI for Entra | Ep8 |
| ADR-08 | APIM **Developer** tier for recording, deleted after; Standard v2 named as the production comparison | PROPOSED | retail price eastus: Developer $0.0658/h vs Basic v2 $0.20548/h vs Standard v2 $0.9589/h; Developer is in the MCP tier list | Ep9 (provisioning time unverified) |
| ADR-09 | APIM scenario A = REST→MCP over diagnostics REST ops (tools only); scenario B = govern existing Functions MCP server (tools + resources, not prompts) | ACCEPTED (doc-based) | APIM limitation text | Ep9 |
| ADR-10 | API Center **Free** plan for the catalog; explicitly "not runtime access control" | PROPOSED | retail price: Free $0/h, Standard $0.9575/h | Ep9 |
| ADR-11 | Approval = human-issued record bound to SHA-256 of canonical (operation, target, params), actor, expiry, single use; idempotency enforced by the store | ACCEPTED | prompt §10; uses hashlib + DB constraints, no custom crypto or token validation | Ep5/Ep10 |
| ADR-12 | Local work items: C# + SQLite (Microsoft.Data.Sqlite). Cloud work items: Python Function + Table storage in the template's storage account | PROPOSED | avoids a separate .NET cloud backend | Ep5/Ep10 |
| ADR-13 | Inspector 2.17.0 on **Node 24 LTS** for recordings | PENDING-VERIFY | engine `^22.23.4 || ^24.22.1 || >=26.12.1`; local Node 25.9 only warns | Ep2 |
| ADR-14 | Separate repo `MCP-Masterclass-2027`, public on GitHub under the owner's personal account; MIT code + CC BY 4.0 text | ACCEPTED (owner decisions: public repo + licence, after provenance check) | prompt §15; licence is the owner's choice | before publication |
| ADR-15 | Episode states as git tags `epNN-start` / `epNN-end` over one canonical `src/` | ACCEPTED | avoids ten diverging copies | every episode |
| ADR-16 | Episode 1 SDK path (`learn_probe.py`) for viewers without Copilot | ACCEPTED | real tool call PASS | — |
| ADR-17 | Third-party sample repos are format references only; no code reuse (all use 1.x/preview SDKs; techwithtim is unlicensed) | ACCEPTED | static inspection | — |
| ADR-18 | Replace the official weather example's network dependency with recorded offline fixtures for tests; live NWS call optional and US-only | PROPOSED | build-server page uses api.weather.gov | Ep3 |
