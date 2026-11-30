"""A deliberately small MCP client over Streamable HTTP (JSON-RPC 2.0) for the Episode 9/10 security tests.

It exists so a test can control EVERY header (missing token, wrong token, forged identity headers) and see the raw HTTP
status a gateway returns, which a full SDK client hides behind exceptions. Tokens are passed in, never printed or logged.
"""
from __future__ import annotations

import json

import httpx

PROTOCOL = "2025-06-18"


def _parse(r: httpx.Response):
    if r.status_code >= 400 or not r.content:
        return None
    if r.headers.get("content-type", "").startswith("text/event-stream"):
        msgs = [json.loads(line[5:].strip()) for line in r.text.splitlines() if line.startswith("data:") and line[5:].strip()]
        return msgs[-1] if msgs else None
    return r.json()


class McpHttp:
    def __init__(self, url: str, headers: dict | None = None, timeout: float = 90):
        self.url, self.session = url, None
        self.http = httpx.Client(timeout=timeout, headers={"Accept": "application/json, text/event-stream",
                                                           "Content-Type": "application/json", **(headers or {})})
        self._id = 0

    def _post(self, body: dict) -> httpx.Response:
        h = {"Mcp-Session-Id": self.session} if self.session else {}
        if self.session:
            h["MCP-Protocol-Version"] = PROTOCOL
        return self.http.post(self.url, json=body, headers=h)

    def rpc(self, method: str, params: dict | None = None) -> tuple[int, dict | None]:
        self._id += 1
        r = self._post({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}})
        return r.status_code, _parse(r)

    def open(self) -> tuple[int, dict | None]:
        """initialize + notifications/initialized; returns (status of initialize, result)."""
        self._id += 1
        r = self.http.post(self.url, json={"jsonrpc": "2.0", "id": self._id, "method": "initialize",
                                           "params": {"protocolVersion": PROTOCOL, "capabilities": {},
                                                      "clientInfo": {"name": "mcp-course-e2e", "version": "1.0"}}})
        if r.status_code >= 400:
            return r.status_code, None
        self.session = r.headers.get("mcp-session-id")
        msg = _parse(r)
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return r.status_code, msg

    def tools(self) -> tuple[int, list[str]]:
        s, m = self.rpc("tools/list")
        return s, [t["name"] for t in ((m or {}).get("result") or {}).get("tools", [])]

    def call(self, name: str, args: dict) -> tuple[int, dict]:
        """Returns (http status, {"is_error", "data"}) where data is the tool's JSON (structuredContent or parsed text)."""
        s, m = self.rpc("tools/call", {"name": name, "arguments": args})
        res = (m or {}).get("result") or {}
        if not res:
            return s, {"is_error": True, "data": (m or {}).get("error")}
        data = res.get("structuredContent")
        if data is None:
            text = "".join(c.get("text", "") for c in res.get("content", []))
            try:
                data = json.loads(text)
            except ValueError:
                data = text[:500]
        return s, {"is_error": bool(res.get("isError")), "data": data}
