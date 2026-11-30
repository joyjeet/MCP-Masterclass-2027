"""Redaction must remove credentials and MCP session identifiers from logs and evidence."""
import io
import logging

import base64

from mcp_course_client.redact import MASK, RedactingFilter, redact

# Fake JWT-shaped session id, built at runtime so the repository never contains a literal token-like value
# (secret scanners and the maintainer's export check flag those, even when fake).
FAKE_SESSION = base64.urlsafe_b64encode(b'{"clientInfo":{"name":"mcp"}}').decode().rstrip("=")
FAKE_PREFIX = FAKE_SESSION[:16]

SAMPLES = {
    f"Received session ID: {FAKE_SESSION}": FAKE_PREFIX,
    "Authorization: Bearer abc.def.ghi": "abc.def.ghi",
    '"authorization": "Bearer tok123456"': "tok123456",
    "Mcp-Session-Id: 3f9a7c1e-aaaa-bbbb-cccc-1234567890ab": "3f9a7c1e",
    "x-functions-key: Zm9vYmFyYmF6c2VjcmV0": "Zm9vYmFyYmF6c2VjcmV0",
    "Ocp-Apim-Subscription-Key=0123456789abcdef": "0123456789abcdef",
    "https://x.azurewebsites.net/api/f?code=SECRETCODE123&x=1": "SECRETCODE123",
    "DefaultEndpointsProtocol=https;AccountName=a;AccountKey=bXlrZXk=;": "bXlrZXk=",
}


def test_redact_removes_every_secret():
    for text, secret in SAMPLES.items():
        out = redact(text)
        assert secret not in out, (text, out)
        assert MASK in out


def test_redact_keeps_ordinary_text():
    s = "negotiated_protocol_version 2025-06-18; 3 tools; is_error false"
    assert redact(s) == s


def test_logging_filter_redacts_sdk_style_record():
    stream = io.StringIO()
    h = logging.StreamHandler(stream)
    h.addFilter(RedactingFilter())
    lg = logging.getLogger("mcp.client.streamable_http.test")
    lg.addHandler(h)
    lg.setLevel(logging.INFO)
    lg.info("Received session ID: %s", FAKE_SESSION + "abcdef")
    lg.removeHandler(h)
    assert FAKE_PREFIX not in stream.getvalue() and MASK in stream.getvalue()
