"""Solution 09: offline lint for the Episode 9 API Management configuration (reads files; proves nothing about Azure)."""
from __future__ import annotations

import json
import re
from pathlib import Path


def _blocks(bicep: str) -> list[tuple[str, str, str]]:
    """(symbol, resource type, body) for every top-level `resource` block."""
    out = []
    for m in re.finditer(r"^resource (\w+) '([^']+)' = \{", bicep, re.M):
        depth, i = 1, m.end()
        while depth and i < len(bicep):
            depth += {"{": 1, "}": -1}.get(bicep[i], 0)
            i += 1
        out.append((m.group(1), m.group(2), bicep[m.end():i - 1]))
    return out


def lint(root: Path) -> list[str]:
    apim = root / "infrastructure" / "apim"
    bicep = (apim / "main.bicep").read_text()
    spec = json.loads((apim / "openapi-diagnostics.json").read_text())
    ops = {op["operationId"] for p in spec["paths"].values() for op in p.values()}
    blocks = _blocks(bicep)
    by_symbol = {s: (t, b) for s, t, b in blocks}
    api_names = {s: re.search(r"name: '([^']+)'", b).group(1) for s, t, b in blocks if t.split("@")[0].endswith("service/apis")}
    problems = []

    policy_of = {}
    for s, t, b in blocks:
        if t.split("@")[0].endswith("service/apis/policies"):
            parent = re.search(r"parent: (\w+)", b).group(1)
            f = re.search(r"loadTextContent\('([^']+)'\)", b).group(1)
            policy_of[parent] = (apim / f).read_text()

    for s, t, b in blocks:
        kind = t.split("@")[0]
        if kind.endswith("service/apis/tools"):
            op = re.search(r"operations/([\w-]+)'", b)
            if not op or op.group(1) not in ops:
                problems.append(f"tool {s}: operation {op.group(1) if op else '?'} is not in the OpenAPI file")
        if kind.endswith("service/apis"):
            pol = policy_of.get(s, "")
            if "type: 'mcp'" in b and "rate-limit-by-key" not in pol:
                problems.append(f"MCP API {api_names[s]}: no rate-limit-by-key")
            if "subscriptionRequired: false" in b and "validate-azure-ad-token" not in pol:
                problems.append(f"API {api_names[s]}: no subscription key and no validate-azure-ad-token")
    for parent, pol in policy_of.items():
        for m in re.finditer(r"<set-header[^>]*name=\"X-Course-User\"[^>]*>", pol, re.I):
            if 'exists-action="override"' not in m.group(0):
                problems.append(f"{api_names.get(parent, parent)}: X-Course-User set without exists-action=\"override\"")
        if "<backend>" in pol or "<inbound>" in pol:
            forwards = re.search(r"<set-header[^>]*name=\"Authorization\"[^>]*exists-action=\"(skip|append)\"", pol, re.I)
            if forwards or (by_symbol.get(parent) and "serviceUrl" in by_symbol[parent][1] and "authentication-managed-identity" not in pol
                            and "subscriptionRequired: false" in by_symbol[parent][1]):
                problems.append(f"{api_names.get(parent, parent)}: backend call does not use authentication-managed-identity")
    return problems
