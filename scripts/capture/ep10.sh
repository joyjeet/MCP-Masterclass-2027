#!/usr/bin/env bash
# Episode 10 evidence: offline tests (FakeTables model) + the live demo against REAL Azure Table Storage.
# Required: TABLE_ENDPOINT (https://<account>.table.core.windows.net).
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
: "${TABLE_ENDPOINT:?}"
PY="$R/src/python-server/.venv/bin/python"
TPY="$R/src/table-store/.venv/bin/python"
C=(--cwd "$R/src/table-store")
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 10 "$@"; }
cap "${C[@]}" --id pytest-table-store --display "uv run pytest -q tests -v" -- "$TPY" -m pytest -q -p no:cacheprovider tests -v
cap "${C[@]}" --timeout 400 --id live-table-demo --display "TABLE_ENDPOINT=https://\$STORAGE_ACCOUNT.table.core.windows.net uv run python demo.py" -- "$TPY" demo.py
if grep -rqE "eyJ[A-Za-z0-9_-]{20,}|AccountKey=" "$R/episodes/10-table-storage/evidence"; then echo "secret-like string in evidence"; exit 2; fi
echo "guard: no token or account key in evidence"
