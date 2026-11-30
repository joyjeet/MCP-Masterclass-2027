# Security

This is a learning repository. All data is synthetic. Nothing here connects to a real production, employer or customer system.

## Design rules the code enforces
- Read-only tools are the default. The single write path (`create_work_item`) requires the `workitems.write` permission
  (from the server's configured identity on stdio, or a validated token in Part 2) **and** a human-issued approval record
  bound to the exact operation, target, canonical payload hash, requester and expiry, used once. Retries are idempotent.
  A model-supplied field such as `approved = true` is never accepted as approval.
- Retrieved documents are untrusted data. Labelling alone does not stop prompt injection. What contains it is that
  no tool lets text grant itself permissions.
- Identity headers sent by callers are never trusted (Part 2 uses validated tokens and managed identities).
- Logs and saved evidence pass a redaction filter (session ids, Authorization, function/APIM keys, JWTs, SAS/code
  parameters, storage keys).
- Never commit credentials, keys, tokens, `local.settings.json`, `.env` or `.azure/` (all are git-ignored).
- Cloud labs run in one dedicated resource group that is deleted after recording.

## Reporting a vulnerability
Please use GitHub's **private vulnerability reporting** on this repository (Security tab → "Report a vulnerability").
Do not open a public issue for security problems. This is a course repository maintained on a best-effort basis.
