#!/usr/bin/env bash
# Episode 2 evidence: MCP Inspector CLI against the official reference server (@modelcontextprotocol/server-everything 2.4.0,
# pinned in scripts/inspector/package-lock.json) and the public Microsoft Learn MCP server. No course code is needed yet.
# NOTE: the reference server has a get-env tool that prints environment variables. It is never called here, and the
# server is started with a minimal environment (env -i) so nothing personal could appear on screen.
set -uo pipefail
R="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$R/.tools/node24/bin:$PATH"
PY="$R/src/python-client/.venv/bin/python"   # Episode 2 has no server project yet
B="$R/scripts/inspector/node_modules/.bin"
I="$B/mcp-inspector"
cap() { "$PY" "$R/scripts/capture/capture.py" --episode 02 "$@"; }
SHOWN="npx --prefix ../../scripts/inspector mcp-inspector --cli"
EV="npx @modelcontextprotocol/server-everything"
SAFE=(env -i "PATH=$R/.tools/node24/bin:/usr/bin:/bin" "HOME=/tmp")
srv=("${SAFE[@]}" node "$R/scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js" stdio)
cap --id node-version -- node --version
cap --id inspector-version -- "$I" --cli --version
cap --id tools-list --display "$SHOWN --format json $EV --method tools/list" -- "$I" --cli --format json "${srv[@]}" --method tools/list
cap --id call-get-sum-valid --display "$SHOWN --format json $EV --method tools/call --tool-name get-sum --tool-arg a=2 b=3" -- "$I" --cli --format json "${srv[@]}" --method tools/call --tool-name get-sum --tool-arg a=2 b=3
cap --id call-get-sum-invalid-type --display "$SHOWN --format json $EV --method tools/call --tool-name get-sum --tool-arg a=two b=3" -- "$I" --cli --format json "${srv[@]}" --method tools/call --tool-name get-sum --tool-arg a=two b=3
cap --id call-get-sum-missing-arg --display "$SHOWN --format json $EV --method tools/call --tool-name get-sum --tool-arg a=2" -- "$I" --cli --format json "${srv[@]}" --method tools/call --tool-name get-sum --tool-arg a=2
cap --id call-unknown-tool --display "$SHOWN --format json $EV --method tools/call --tool-name delete-everything" -- "$I" --cli --format json "${srv[@]}" --method tools/call --tool-name delete-everything
cap --id call-structured-content --display "$SHOWN --format json $EV --method tools/call --tool-name get-structured-content --tool-arg location=Chicago" -- "$I" --cli --format json "${srv[@]}" --method tools/call --tool-name get-structured-content --tool-arg location=Chicago
cap --id resources-list --display "$SHOWN --format json $EV --method resources/list" -- "$I" --cli --format json "${srv[@]}" --method resources/list
cap --id prompts-list --display "$SHOWN --format json $EV --method prompts/list" -- "$I" --cli --format json "${srv[@]}" --method prompts/list
cap --id strict-schema-check --display "$SHOWN --strict $EV --method tools/list" -- "$I" --cli --strict "${srv[@]}" --method tools/list
for era in legacy modern auto; do
  cap --id "era-$era" --display "$SHOWN --format json --protocol-era $era $EV --method tools/list" -- "$I" --cli --format json --protocol-era "$era" "${srv[@]}" --method tools/list
done
# raw JSON-RPC over stdio, one message at a time
cap --id raw-stdio-exchange --display "python raw_stdio.py ep02_raw_requests.jsonl -- $EV" -- "$PY" "$R/scripts/capture/raw_stdio.py" "$R/scripts/capture/ep02_raw_requests.jsonl" -- "${srv[@]}"
# Streamable HTTP transport of the same reference server (localhost)
"${SAFE[@]}" PORT=3001 node "$R/scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js" streamableHttp >/dev/null 2>&1 &
HP=$!; sleep 4
cap --id http-tools-call --display "$SHOWN --format json http://localhost:3001/mcp --method tools/call --tool-name get-sum --tool-arg a=2 b=3" -- "$I" --cli --format json http://localhost:3001/mcp --method tools/call --tool-name get-sum --tool-arg a=2 b=3
cap --id negotiate-reference-http --display "python negotiate.py url http://localhost:3001/mcp" -- "$PY" "$R/scripts/capture/negotiate.py" url http://localhost:3001/mcp
kill $HP 2>/dev/null
# compatibility lesson: the public Microsoft Learn MCP server (re-check on recording day)
cap --id learn-era-auto --display "$SHOWN --format json --protocol-era auto https://learn.microsoft.com/api/mcp --method tools/list" -- "$I" --cli --format json --protocol-era auto https://learn.microsoft.com/api/mcp --method tools/list
cap --id learn-era-modern --display "$SHOWN --format json --protocol-era modern https://learn.microsoft.com/api/mcp --method tools/list" -- "$I" --cli --format json --protocol-era modern https://learn.microsoft.com/api/mcp --method tools/list
cap --id negotiate-learn --display "python negotiate.py url https://learn.microsoft.com/api/mcp" -- "$PY" "$R/scripts/capture/negotiate.py" url https://learn.microsoft.com/api/mcp
cap --id roots-gating --display "uv run --project src/python-client python scripts/capture/roots_gating.py" -- "$PY" "$R/scripts/capture/roots_gating.py"
cap --id negotiate-reference-stdio --display "python negotiate.py stdio -- $EV" -- "$PY" "$R/scripts/capture/negotiate.py" stdio "$R/scripts/inspector/node_modules/@modelcontextprotocol/server-everything/dist/index.js" stdio
