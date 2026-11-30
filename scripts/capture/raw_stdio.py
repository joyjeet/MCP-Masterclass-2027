"""Send JSON-RPC lines to a stdio MCP server one at a time and print the real exchange as a transcript.

    python scripts/capture/raw_stdio.py requests.jsonl -- python -m devops_server.server

Each request is written, then (if it has an id) the script waits for the matching response line before sending the
next one. Output: '>> <request>' and '<< <response>' lines exactly as sent/received (compact JSON).
"""
import json
import subprocess
import sys

sep = sys.argv.index("--")
reqs = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
p = subprocess.Popen(sys.argv[sep + 1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
for r in reqs:
    line = json.dumps(r, separators=(",", ":"))
    print(">> " + line, flush=True)
    p.stdin.write(line + "\n")
    p.stdin.flush()
    if "id" in r:
        while True:
            resp = p.stdout.readline()
            if not resp:
                print("!! server closed stdout", flush=True)
                sys.exit(1)
            print("<< " + resp.rstrip("\n"), flush=True)
            if json.loads(resp).get("id") == r["id"]:
                break
p.stdin.close()
p.wait(timeout=10)
