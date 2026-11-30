"""Solution to Exercise 1: call microsoft_code_sample_search and check what the language filter really returned.

    cd src/python-client && uv run python ../../solutions/01/code_sample_probe.py
"""
from __future__ import annotations

import asyncio
import json
import sys
from collections import Counter

from mcp import Client

LEARN_MCP_URL = "https://learn.microsoft.com/api/mcp"


def parse_samples(result) -> list[dict]:
    """Prefer structured content; fall back to the JSON text block."""
    data = result.structured_content
    if data is None:
        data = json.loads(result.content[0].text)
    return list(data.get("results", []))


def language_report(samples: list[dict], requested: str) -> dict:
    counts = Counter((s.get("language") or "unknown").lower() for s in samples)
    return {"requested": requested, "returned": dict(counts), "all_match": set(counts) <= {requested.lower()}}


async def run(query: str, language: str) -> dict:
    async with Client(LEARN_MCP_URL) as client:
        result = await client.call_tool("microsoft_code_sample_search", {"query": query, "language": language})
        samples = parse_samples(result)
        return {"count": len(samples), "links": [s.get("link") for s in samples], "languages": language_report(samples, language)}


if __name__ == "__main__":
    out = asyncio.run(run("Azure Functions MCP tool trigger", "python"))
    json.dump(out, sys.stdout, indent=2)
    print()
