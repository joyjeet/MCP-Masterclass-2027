-- Sandbox work-item store shared by the Python devops_core, the Python approval CLI and the C# server (Episode 5).
-- SYNTHETIC sandbox only. One SQLite file; every write path runs inside BEGIN IMMEDIATE ... COMMIT.
PRAGMA journal_mode = WAL;
CREATE TABLE IF NOT EXISTS schema_info (version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS work_items (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, service TEXT NOT NULL, severity TEXT NOT NULL, state TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, created_by TEXT NOT NULL, source TEXT NOT NULL);
-- prepare_work_item output: an immutable proposal. payload_json is the canonical JSON, payload_sha256 its hash.
CREATE TABLE IF NOT EXISTS drafts (
  draft_id TEXT PRIMARY KEY, requested_by TEXT NOT NULL, payload_json TEXT NOT NULL, payload_sha256 TEXT NOT NULL,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL);
-- Issued ONLY by the human approval CLI. No MCP tool writes this table.
CREATE TABLE IF NOT EXISTS approvals (
  approval_id TEXT PRIMARY KEY, draft_id TEXT NOT NULL REFERENCES drafts(draft_id), operation TEXT NOT NULL,
  target TEXT NOT NULL, payload_sha256 TEXT NOT NULL, requester TEXT NOT NULL, approved_by TEXT NOT NULL,
  approved_at TEXT NOT NULL, expires_at TEXT NOT NULL, used_at TEXT, used_by_operation TEXT);
-- Idempotency: one row per completed operation. UNIQUE key => a second insert with the same key cannot happen.
CREATE TABLE IF NOT EXISTS operations (
  idempotency_key TEXT PRIMARY KEY, actor TEXT NOT NULL, operation TEXT NOT NULL, target TEXT NOT NULL,
  payload_sha256 TEXT NOT NULL, work_item_id TEXT NOT NULL REFERENCES work_items(id), audit_id TEXT NOT NULL,
  completed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit (
  audit_id TEXT PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL, outcome TEXT NOT NULL,
  detail_json TEXT NOT NULL);
