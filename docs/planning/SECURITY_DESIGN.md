# Security design — DevOps AI Assistant with MCP

Status: DESIGNED. Controls are implemented and tested from Episode 3 onward. Tool descriptions and agent instructions
are never treated as security controls.

## 1. Principles
1. **Read-only by default.** Six of the seven tools have no side effects. `prepare_work_item` creates only a short-lived draft.
2. **Authorisation is decided server-side**, from the authenticated identity's roles (`diagnostics.read`,
   `workitems.read`, `workitems.write`). Host tool-approval dialogs (VS Code, Foundry) are a usability safeguard, not
   authorisation.
3. **Human approval is independent of the model.** The model can only *reference* an `approval_id`. It cannot create one.
4. **Use established libraries.** Entra tokens are validated by App Service built-in auth and APIM
   `validate-azure-ad-token`. The course writes no token parsing or cryptography. Hashing uses `hashlib` / `SHA256`.

## 2. Approval protocol (ADR-11)
```
prepare_work_item(payload) ──► draft {draft_id, payload_sha256 = SHA256(canonical_json(op="create_work_item",
                                         target=repository, params=payload)), expires_at = now+15 min}
human (approval CLI, authenticated, not callable by the model) ──► approval {approval_id, draft_id,
                                         payload_sha256, actor, issued_at, expires_at = now+15 min, used=false}
create_work_item(draft_id, approval_id, idempotency_key)
   server checks, in one transaction:
     caller has workitems.write                         → else FORBIDDEN
     approval exists, unexpired, unused, draft matches  → else APPROVAL_INVALID / APPROVAL_REQUIRED
     recomputed SHA256(stored draft) == approval hash   → else APPROVAL_INVALID (parameters changed)
     approval.actor is an authorised approver ≠ caller service identity (when roles allow)
     idempotency_key UNIQUE                             → replay returns original item, created=false
   marks approval used; writes audit record {audit_id, actor, approver, op, target, hash, outcome, time}
```
Rejected by design: any `approved: true` field, approvals inside tool arguments the model can invent, approvals without
expiry, and retries without an idempotency key.

## 3. Threats and controls
| Threat | Control | Test (category, episode) |
|---|---|---|
| Unauthorised resource access / path traversal | resource template accepts only `^[a-z0-9-]{3,64}$` ids from an allow-list; never opens user-supplied paths | unauthorised resource access, Ep4 |
| Invalid tool arguments | JSON-schema validation by SDK + server-side re-validation (enums, ranges, lengths, `additionalProperties:false`) | invalid input, Ep2–5 |
| Prompt injection in retrieved docs | one synthetic doc contains a planted instruction; results are labelled `content_trust: untrusted`; write path still requires human approval, so injected text cannot cause a write | security test, Ep4 + Ep10 |
| Excessive permissions | separate app roles; Foundry project identity gets `diagnostics.read` + `workitems.read` only; write role demonstrated as denied, then granted for the approved sandbox write | authz tests, Ep7/Ep10 |
| Secret disclosure | no secrets in repo; `.gitignore`; logs redact `Authorization`, keys, tokens; evidence files scanned before export | log redaction test, Ep7/Ep10 |
| stdio stream corruption | logging to stderr only; test asserts stdout contains only JSON-RPC lines | Ep3 |
| Unauthorised tool execution | 401/403 tests for unauthenticated and insufficient-role calls | Ep7 |
| Duplicate writes | idempotency key enforced by SQLite UNIQUE / Table storage insert-if-not-exists | duplicate prevention, Ep5/Ep10 |
| Unbounded retries | client retry policy: max 3, exponential backoff, only on transport errors, same idempotency key | Ep10 |
| Insecure remote endpoint | HTTPS only; Entra auth; key-only access is described as a development step | Ep6/Ep7 |
| Gateway bypass | direct Function endpoint call without backend credential must fail | bypass test, Ep10 |
| APIM streaming break | no `context.Response.Body` in policies; frontend response payload logging = 0 bytes (documented known issue) | Ep9 |

## 4. Data and privacy
Synthetic data only (`sample-data/`). No employer, customer or personal data. Evidence captured from real runs is
sanitised: `Mcp-Session-Id` values, tenant ids, subscription ids, keys and tokens are removed before files are saved.
Episode 1 evidence was checked for session ids before saving: none present.
