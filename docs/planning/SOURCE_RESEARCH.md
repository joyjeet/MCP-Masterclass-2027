# Source research — MCP Masterclass 2027

Retrieved 2026-11-29/30 (UTC). Per-source provenance (URL, date, commit/tag, licence, episodes, versions, preview flags,
compatibility, permitted reuse, validation status) is in `SOURCE_PROVENANCE.csv` (28 rows: the 20 required sources,
with 7A–7D counted separately, plus the Functions template and 4 YouTube policy pages). Official documentation is the
technical authority. Third-party repositories are supplementary.

## Access notes
- All 23 required URLs were accessible. GitHub repositories in the `microsoft`, `MicrosoftDocs` and `Azure-Samples`
  organisations refused the local `gh` token (organisation SAML enforcement). They were read through the public
  unauthenticated API and `git ls-remote` instead, and no SAML authorisation was requested.
- The build-server page was truncated by the fetch tool after about 40K characters. Its Python section was read verbatim,
  but the C# section came only as a summary and is **unverified**.
- Not yet read verbatim, and gated to the episode that needs them: the spec's stdio and Streamable HTTP sub-pages and
  `versioning` (Ep2); the mcp-for-beginners `02-Security` files in full (Ep4); the Functions `configure-authentication-mcp`
  and bindings pages (Ep6–7); the Foundry `mcp-authentication` page (Ep8).

## Findings that shape the course
1. **Spec 2026-07-28 is a breaking, stateless revision.** It removes `initialize` and `Mcp-Session-Id`, adds
   `server/discover`, requires a `resultType` on every result, moves Tasks into an extension, and introduces Multi
   Round-Trip Requests in place of server-initiated sampling, elicitation and roots. Roots, Sampling, Logging, HTTP+SSE
   and OAuth DCR are deprecated. Authorization: OAuth 2.1 draft, RFC 9728 protected resource metadata (MUST), RFC 8707
   resource indicators (MUST), audience validation (MUST).
2. **Real servers lag the spec.** The Microsoft Learn MCP server negotiated **2025-06-18** on 2026-11-30 and still issues
   session ids. Forcing 2026-07-28 fails validation. APIM existing-server mode requires 2025-06-18 or later. The SDK's
   `mode="auto"` (discover, then fall back to initialize) is what makes mixed estates work. This is taught explicitly.
3. **Python SDK 2.x API.** `from mcp.server import MCPServer`, `from mcp import Client`. The tutorial requires
   `mcp>=2.0.0`, and 1.x examples (`FastMCP` import paths) are obsolete for this course.
4. **stdio logging.** The tutorial says "Never write to stdout" and recommends `logging` (stderr). The changelog moves
   logging to stderr / OpenTelemetry.
5. **Azure Functions.** The MCP extension is the main path: Flex Consumption, endpoint `/runtime/webhooks/mcp`,
   `mcp_extension` system key in `x-functions-key`.
   - Preview: SDK self-hosting is **preview** (`/mcp`, feature flag `EnableMcpCustomHandlerPreview`). Built-in Entra MCP
     auth and protected resource metadata are also **preview**.
   - The official Python template uses the **Preview extension bundle** and beta `azure-functions>=2.2.0b3`, and includes
     tool, resource and prompt samples.
   - Doc contradiction: the scenario page says built-in auth is on by default, the tutorial says key auth is the default,
     and the template sets the webhook to Anonymous. Resolve this by deploying.
6. **Foundry.** Custom MCP tools support key, Entra **project managed identity**, OAuth identity passthrough and an
   unauthenticated mode that is not recommended. Functions supports only the project managed identity for Entra. API
   Center is the optional organisational catalog.
7. **APIM.** MCP is supported on Developer, Basic, Standard, Premium and the v2 tiers. Consumption is not listed, and
   workspaces are not supported.
   - REST→MCP exposes **tools only**. An existing MCP server can expose tools and resources, **not prompts**.
   - Streamable HTTP is current, and HTTP+SSE is deprecated.
   - Do not touch `context.Response.Body`, and set frontend response payload logging to 0 bytes.
   - Inbound validation uses `validate-azure-ad-token`. Outbound tokens use the credential manager with
     `get-authorization-context` and `set-header`.
8. **VS Code 1.146.** MCP servers are managed under Chat → Customizations, and server trust prompts apply. The page no
   longer shows JSON keys, so the course uses the `.vscode/mcp.json` snippet published in the MicrosoftDocs/mcp README
   (`"type": "http"`).
9. **Inspector 2.17.0.** Requires Node `^22.23.4 || ^24.22.1 || >=26.12.1` and defaults to the legacy protocol era, with
   `--protocol-era modern` available.
10. **Licensing.** MCP project repos are moving from MIT to Apache-2.0 (Python SDK still MIT). Microsoft samples are MIT.
    Learn docs content is CC BY 4.0. techwithtim has no licence, so its code cannot be reused.

## YouTube policy (applied to this course)
"Disclosing use of GenAI content" requires disclosure for realistic altered or synthetic content. It names "Cloning
one's own voice to create voice overs" and production assistance (scripts, thumbnails, infographics) as not requiring
the **altered-content label**. The channel's permanent rules still apply a viewer-facing AI-production transparency
statement and the existing `containsSyntheticMedia` decision. Pages 17124251 (music partners) and 9142671 (Content
Manager) do not apply to this tutorial channel. Monetization policy 1311392 (inauthentic or mass-produced content) is
the reason the course avoids template duplicates.
