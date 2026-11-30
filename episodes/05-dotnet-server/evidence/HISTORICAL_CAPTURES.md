# Historical capture kept on purpose

`captures/inspector-error-structured-BEFORE-FIX.json` is a **real failure** captured on 2026-11-30 during development, at
commit `87e7432` of the original development history (working tree not clean; that history was later rebuilt into the
linear episode tags, so the commit is not reachable from `ep05-end`). It still carries the id it was captured under
(`ep05-inspector-create-without-scope`), because evidence files are never edited by hand.

What it shows: MCP Inspector 2.17.0 rejected an **error** result that also carried `structuredContent`, because it validates
`structuredContent` against the tool's `outputSchema` even when `isError` is true. Both servers were then changed to send
errors as a JSON text block only. The after-fix result is `captures/inspector-create-without-scope.json` (captured at `ep05-end`).
