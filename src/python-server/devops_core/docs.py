"""Allow-listed project documentation: search, index and read.

Security boundaries enforced HERE, in code (not by asking the model to behave):
- only documents listed in sample-data/docs/index.json can be read (allow-list);
- doc_id must match ^[a-z0-9-]{3,64}$, so paths, '..', slashes, schemes and null bytes are rejected before any file access;
- the resolved path must stay inside the docs folder (defence in depth);
- content is capped at MAX_DOC_BYTES, snippets at SNIPPET_CHARS;
- every result is labelled content_trust="untrusted": retrieved text is data, never instructions. The label alone does NOT
  stop prompt injection; what stops harm is that no tool lets text grant itself permissions (see workitems.py).
"""
from __future__ import annotations

import re

from .data import data_root, load_json
from .errors import ToolFailure

DOC_ID = re.compile(r"^[a-z0-9-]{3,64}$")
MAX_DOC_BYTES = 16 * 1024
SNIPPET_CHARS = 240
WORD = re.compile(r"[a-z0-9]+")


def index() -> list[dict]:
    return [dict(d, uri=f"docs://project/{d['doc_id']}") for d in load_json("docs/index.json")["documents"]]


def _allowed() -> dict[str, dict]:
    return {d["doc_id"]: d for d in index()}


def validate_doc_id(doc_id: object) -> str:
    if not isinstance(doc_id, str) or not DOC_ID.fullmatch(doc_id):
        raise ToolFailure("INVALID_ARGUMENT", "doc_id must match ^[a-z0-9-]{3,64}$ (no paths or URIs)")
    if doc_id not in _allowed():
        raise ToolFailure("NOT_FOUND", f"document '{doc_id}' is not in the approved documentation index")
    return doc_id


def read_doc(doc_id: str) -> str:
    did = validate_doc_id(doc_id)
    root = (data_root() / "docs").resolve()
    path = (root / f"{did}.md").resolve()
    if not path.is_relative_to(root):  # unreachable with the regex above; kept as defence in depth
        raise ToolFailure("FORBIDDEN", "document path escapes the documentation folder")
    raw = path.read_bytes()
    if len(raw) > MAX_DOC_BYTES:
        raise ToolFailure("PAYLOAD_TOO_LARGE", f"document exceeds {MAX_DOC_BYTES} bytes")
    return raw.decode("utf-8")


def search(query: object, max_results: object = 5) -> dict:
    if not isinstance(query, str) or not 2 <= len(query) <= 200:
        raise ToolFailure("INVALID_ARGUMENT", "query must be 2-200 characters")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 10:
        raise ToolFailure("INVALID_ARGUMENT", "max_results must be an integer between 1 and 10")
    terms = set(WORD.findall(query.lower()))
    if not terms:
        raise ToolFailure("INVALID_ARGUMENT", "query has no searchable words")
    results = []
    for d in index():
        text = read_doc(d["doc_id"])
        words = WORD.findall(text.lower())
        hits = sum(words.count(t) for t in terms) + 3 * len(terms & set(d["tags"])) + 2 * len(terms & set(WORD.findall(d["title"].lower())))
        if hits:
            low = text.lower()
            pos = min((low.find(t) for t in terms if low.find(t) >= 0), default=0)
            start = max(0, pos - 60)
            snippet = " ".join(text[start:start + SNIPPET_CHARS].split())
            results.append({"doc_id": d["doc_id"], "title": d["title"], "uri": d["uri"], "snippet": snippet,
                            "score": round(hits / (1 + len(words) / 200), 3)})
    results.sort(key=lambda r: (-r["score"], r["doc_id"]))
    return {"results": results[:max_results], "content_trust": "untrusted"}
