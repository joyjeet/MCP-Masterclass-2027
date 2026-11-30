"""Episode 1 - connect to an existing remote MCP server without an AI model.

This is the SDK path for learners who do not have GitHub Copilot: it performs the
same discovery and tool call that VS Code performs, and prints what came back.

    uv run python -m mcp_course_client.learn_probe "Azure Functions MCP extension"

Diagnostics go to stderr (logging); the evidence document goes to stdout or --out.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from importlib.metadata import version
from typing import Any

from mcp import Client

LEARN_MCP_URL = "https://learn.microsoft.com/api/mcp"
SEARCH_TOOL = "microsoft_docs_search"
log = logging.getLogger("learn_probe")


def summarize_tools(tools: list[Any]) -> list[dict[str, Any]]:
    """Reduce tool definitions to what a learner needs to see: name, purpose, inputs."""
    out = []
    for t in tools:
        schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {}
        props = schema.get("properties", {}) if isinstance(schema, dict) else {}
        out.append({
            "name": t.name,
            "description": (t.description or "").strip().split("\n")[0][:200],
            "inputs": {k: (v.get("type") if isinstance(v, dict) else None) for k, v in props.items()},
            "required": list(schema.get("required", [])) if isinstance(schema, dict) else [],
        })
    return sorted(out, key=lambda d: d["name"])


def summarize_result(result: Any, max_chars: int = 600) -> dict[str, Any]:
    """Keep the evidence small: error flag, content types, a bounded text excerpt."""
    texts, kinds = [], []
    for block in getattr(result, "content", []) or []:
        kinds.append(getattr(block, "type", type(block).__name__))
        if getattr(block, "text", None):
            texts.append(block.text)
    joined = "\n".join(texts)
    return {
        "is_error": bool(getattr(result, "is_error", False) or getattr(result, "isError", False)),
        "content_types": kinds,
        "text_chars": len(joined),
        "excerpt": joined[:max_chars],
        "has_structured_content": getattr(result, "structured_content", None) is not None,
    }


async def probe(url: str, query: str, mode: str = "auto") -> dict[str, Any]:
    started = datetime.now(timezone.utc)
    log.info("connecting to %s (mode=%s)", url, mode)
    async with Client(url, mode=mode, read_timeout_seconds=60) as client:
        info = client.server_info
        tools = (await client.list_tools()).tools
        log.info("discovered %d tools", len(tools))
        names = {t.name for t in tools}
        if SEARCH_TOOL not in names:
            raise RuntimeError(f"{SEARCH_TOOL} not offered by server; tools: {sorted(names)}")
        result = await client.call_tool(SEARCH_TOOL, {"query": query})
        return {
            "kind": "ACTUAL_EXECUTION",
            "executed_at_utc": started.isoformat(timespec="seconds"),
            "endpoint": url,
            "client": {"sdk": "mcp (Python)", "sdk_version": version("mcp"), "connect_mode": mode},
            "negotiated_protocol_version": client.protocol_version,
            "server_info": {"name": getattr(info, "name", None), "version": getattr(info, "version", None)},
            "tools": summarize_tools(tools),
            "call": {"tool": SEARCH_TOOL, "arguments": {"query": query}},
            "result": summarize_result(result),
        }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("query", nargs="?", default="Azure Functions MCP extension")
    ap.add_argument("--url", default=LEARN_MCP_URL)
    ap.add_argument("--mode", default="auto", help='"auto" (discover, fall back to initialize) or "legacy"')
    ap.add_argument("--out", help="write the evidence JSON here instead of stdout")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    evidence = asyncio.run(probe(a.url, a.query, a.mode))
    text = json.dumps(evidence, indent=2, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        log.info("evidence written to %s", a.out)
    else:
        sys.stdout.write(text + "\n")
    return 0 if not evidence["result"]["is_error"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
