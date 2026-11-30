"""Shared tool contract: load it, validate payloads, and parse tool results STRICTLY.

parse_tool_result is the canonical-response rule for both servers (prompt §19):
- success: use structuredContent when present; otherwise the result must contain exactly ONE text block whose text is a
  JSON object. That object (not any prose around it) is validated against the tool's output schema;
- if both are present and the text block is JSON, it must equal structuredContent;
- contract errors are {"error": {"code": <known code>, "message": str}};
- anything else (prose, malformed JSON, camelCase instead of snake_case, missing or extra-typed fields) raises
  ContractViolation. Natural-language text is never "normalised" into a structured result.
"""
from __future__ import annotations

import json
import os
import re
from functools import cache
from pathlib import Path

import jsonschema

from .errors import ToolFailure

CONTRACT_PATH = Path(os.environ.get("DEVOPS_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts") / "tool-contracts.v1.json"  # env: packaged hosts (Azure Functions)
ERROR_SCHEMA = {"type": "object", "required": ["error"], "additionalProperties": False, "properties": {
    "error": {"type": "object", "required": ["code", "message"], "additionalProperties": False, "properties": {
        "code": {"type": "string", "enum": sorted(ToolFailure.CODES)}, "message": {"type": "string"}}}}}
CAMEL = re.compile(r"[a-z][A-Z]")


class ContractViolation(Exception):
    pass


@cache
def contract() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))


def tool_spec(name: str) -> dict:
    for t in contract()["tools"]:
        if t["name"] == name:
            return t
    raise KeyError(name)


def output_schema(name: str) -> dict:
    """The tool's output schema with contract definitions inlined (so it is self-contained on the wire)."""
    def inline(node):
        if isinstance(node, dict):
            if set(node) == {"$ref"} and node["$ref"].startswith("#/definitions/"):
                return inline(contract()["definitions"][node["$ref"].split("/")[-1]])
            return {k: inline(v) for k, v in node.items()}
        if isinstance(node, list):
            return [inline(v) for v in node]
        return node
    return inline(tool_spec(name)["output_schema"])


def _no_camel_keys(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if CAMEL.search(k):
                raise ContractViolation(f"{path}.{k}: property names must be snake_case")
            _no_camel_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _no_camel_keys(v, f"{path}[{i}]")


def validate_output(name: str, obj: object) -> dict:
    if not isinstance(obj, dict):
        raise ContractViolation(f"{name}: result is not a JSON object")
    _no_camel_keys(obj)
    try:
        jsonschema.validate(obj, output_schema(name))
    except jsonschema.ValidationError as e:
        raise ContractViolation(f"{name}: {e.message} at {'/'.join(map(str, e.absolute_path)) or '$'}") from None
    return obj


def validate_error(obj: object) -> dict:
    try:
        jsonschema.validate(obj, ERROR_SCHEMA)
    except jsonschema.ValidationError as e:
        raise ContractViolation(f"error payload: {e.message}") from None
    return obj


def _get(result, *names):
    for n in names:
        if isinstance(result, dict) and n in result:
            return result[n]
        if hasattr(result, n):
            return getattr(result, n)
    return None


def parse_tool_result(name: str, result) -> dict:
    """Return {"ok": bool, "data": <validated object>, "wire": "structured"|"text-json"}. Raise ContractViolation."""
    structured = _get(result, "structuredContent", "structured_content")
    blocks = _get(result, "content") or []
    is_error = bool(_get(result, "isError", "is_error"))
    texts = []
    for b in blocks:
        btype = _get(b, "type")
        if btype == "text":
            texts.append(_get(b, "text"))
    parsed_text = None
    if len(texts) == 1:
        try:
            parsed_text = json.loads(texts[0])
        except (TypeError, ValueError):
            parsed_text = None
    if structured is not None:
        if parsed_text is not None and parsed_text != structured:
            raise ContractViolation(f"{name}: text block JSON differs from structuredContent")
        data, wire = structured, "structured"
    else:
        if len(texts) != 1:
            raise ContractViolation(f"{name}: no structuredContent and {len(texts)} text blocks (need exactly 1)")
        if not isinstance(parsed_text, dict):
            raise ContractViolation(f"{name}: text fallback is not a JSON object: {str(texts[0])[:80]!r}")
        data, wire = parsed_text, "text-json"
    if is_error:
        return {"ok": False, "data": validate_error(data), "wire": wire}
    return {"ok": True, "data": validate_output(name, data), "wire": wire}
