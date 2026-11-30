# Security

This is a learning repository. All data is synthetic; nothing here connects to a real
production system, employer system or customer environment.

- Never commit credentials, keys, tokens, `local.settings.json`, `.env` or `.azure/` folders
  (all are in `.gitignore`). Course code reads secrets from the environment or Azure identity.
- Read-only tools are the default. The single write path (`create_work_item`) requires a
  server-side role check **and** a human-issued approval record bound to the exact operation,
  target, parameters, actor and expiry, plus an idempotency key enforced by the repository.
  A model-supplied field such as `approved = true` is never accepted as approval.
- Retrieved documents are treated as untrusted data, not instructions.
- Cloud labs run in a dedicated learning resource group and are deleted after recording.
- Report a security problem in the course code privately to the repository owner
  (contact method to be added before publication — owner decision MCPC-D06).
