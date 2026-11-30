"""Episode 5: canonical JSON + binding hash (shared vectors with C#)."""
import json

import pytest

from devops_core import contracts
from devops_core.canonical import binding_hash, canonical_json


def test_canonical_json_rules():
    assert canonical_json({"b": "1", "a": ["é", "x\n"]}) == '{"a":["\\u00e9","x\\n"],"b":"1"}'
    with pytest.raises(TypeError):
        canonical_json({"n": 1})
    p = {"title": "t1234", "description": "", "service": "orders-api", "severity": "sev2", "evidence": []}
    assert binding_hash(p) == binding_hash(dict(reversed(list(p.items()))))
    assert binding_hash(p) != binding_hash({**p, "severity": "sev1"})


def test_canonical_vectors_file():
    from pathlib import Path
    v = json.loads((Path(contracts.CONTRACT_PATH).parent / "canonical-vectors.v1.json").read_text(encoding="utf-8"))
    for case in v["vectors"]:
        assert canonical_json(case["value"]) == case["canonical"], case["name"]
        if "binding_sha256" in case:
            assert binding_hash(case["value"]) == case["binding_sha256"], case["name"]
