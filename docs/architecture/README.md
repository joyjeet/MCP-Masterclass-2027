# Architecture

Full design, decisions and diagrams: [`docs/planning/ARCHITECTURE.md`](../planning/ARCHITECTURE.md) and
[`ARCHITECTURE_DECISIONS.md`](../planning/ARCHITECTURE_DECISIONS.md). Shared contract: [`contracts/tool-contracts.v1.json`](../../contracts/tool-contracts.v1.json).

Key ideas:
- **One contract, two languages.** Python and C# servers publish the same tool names and schemas and return the same canonical results
  (success: `structuredContent` + identical JSON text; error: one JSON text block, no `structuredContent`).
- **Business logic without MCP.** `devops_core` is reused by the stdio server, tests and (Part 2) Azure Functions.
- **One write, guarded.** `prepare_work_item` (draft) → human approval CLI (outside MCP) → `create_work_item` (idempotent, atomic).
- **Shared SQLite schema** (`contracts/workitems-schema.v1.sql`) lets the Python approval CLI approve drafts that the C# server created.
