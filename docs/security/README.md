# Security guide

See [`SECURITY.md`](../../SECURITY.md) and the full design [`docs/planning/SECURITY_DESIGN.md`](../planning/SECURITY_DESIGN.md).

| Threat | Control in this course | Where it is tested |
|---|---|---|
| Path traversal / unapproved documents | regex + allow-list + resolved-path check + size cap | `tests/test_docs_security.py`, Episode 4 evidence |
| Prompt injection in retrieved data | data labelled untrusted **and** no tool can grant permissions; write needs human approval | Episode 4 + 5 evidence (`auto-approved` refused) |
| Model forging approval | approvals only from the human CLI (refuses non-interactive input), bound to payload hash, requester, expiry, single use | `test_approval_idempotency.py`, xUnit |
| Duplicate writes on retry or race | idempotency record checked first, atomic transaction, unique key | same + cross-language concurrency test |
| Secrets in logs/evidence | redaction filter; capture tool normalises paths | `src/python-client/tests/test_redact.py` |
| Spoofed identity headers (Part 2) | validated tokens, header stripping at the gateway, backend re-validation | Episode 7/10 tests |
