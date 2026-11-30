"""Canonical JSON + SHA-256 for approval binding. Identical rules are implemented in C# (Canonical.cs) and checked by
shared test vectors (contracts/canonical-vectors.v1.json).

Rules: object keys sorted by code point; no whitespace; strings escaped like Python json.dumps(ensure_ascii=True)
(\\" \\\\ \\b \\f \\n \\r \\t, other control characters, DEL (0x7f) and all non-ASCII characters as lowercase \\uXXXX, astral characters as surrogate
pairs); only strings, arrays and objects are allowed (no numbers/floats, so no number-formatting ambiguity).
SHA-256 comes from the standard library: no custom cryptography.
"""
from __future__ import annotations

import hashlib
import json

OPERATION = "create_work_item"
TARGET = "sandbox:workitems"


def _check(value: object) -> None:
    if isinstance(value, str):
        return
    if isinstance(value, list):
        for v in value:
            _check(v)
        return
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise TypeError("object keys must be strings")
            _check(v)
        return
    raise TypeError(f"canonical payloads may contain only strings, arrays and objects, not {type(value).__name__}")


def canonical_json(value: object) -> str:
    _check(value)
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def binding_hash(payload: dict, operation: str = OPERATION, target: str = TARGET) -> str:
    """Hash that an approval is bound to: operation + target + validated parameters."""
    doc = {"operation": operation, "target": target, "params": payload}
    return hashlib.sha256(canonical_json(doc).encode("ascii")).hexdigest()
