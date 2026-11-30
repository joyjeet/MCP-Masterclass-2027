"""(copy of src/python-client/mcp_course_client/redact.py; keep in sync - tested by test_redaction_copies_match) Redact secrets and session identifiers from logs and saved evidence.

Applied to every log record (RedactingFilter) and to every evidence document before it is written.
Patterns are deliberately broad: a false positive costs a few characters, a false negative leaks a credential.
"""
from __future__ import annotations

import logging
import re

MASK = "[REDACTED]"
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # HTTP headers carrying credentials or session identity (header: value / "header": "value")
    (re.compile(r'(?i)("?(?:authorization|mcp-session-id|x-functions-key|ocp-apim-subscription-key|x-api-key|cookie|set-cookie)"?\s*[:=]\s*"?)(?:bearer\s+|basic\s+)?[^\s",;]+'), r"\1" + MASK),
    # SDK log line "Received session ID: <id>"
    (re.compile(r"(?i)(session[ _-]?id\s*[:=]\s*)\S+"), r"\1" + MASK),
    # JWTs and base64url JSON blobs (eyJ...)
    (re.compile(r"\beyJ[A-Za-z0-9_\-]{8,}(?:\.[A-Za-z0-9_\-]{4,}){0,2}"), MASK),
    # query-string secrets
    (re.compile(r"(?i)([?&](?:code|sig|key|token|access_token|client_secret)=)[^&\s\"]+"), r"\1" + MASK),
    # Azure storage connection-string keys
    (re.compile(r"(?i)(AccountKey=)[^;\s\"]+"), r"\1" + MASK),
]


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text


class RedactingFilter(logging.Filter):
    """Rewrites each record's final message so no handler ever sees the raw secret."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:  # noqa: BLE001 - never break logging
            return True
        record.msg, record.args = redact(msg), None
        return True


def install_logging(level: int = logging.INFO) -> None:
    """Log to stderr (never stdout: stdio MCP servers use stdout for protocol messages) through the filter."""
    import sys
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
