"""Episode 4: documentation boundaries (allow-list, traversal, size limit, untrusted label)."""
import json

import pytest

from devops_core import ToolFailure, contracts, docs


def test_search_ranks_runbook_and_labels_untrusted():
    r = docs.search("db pool timeout orders")
    contracts.validate_output("search_project_docs", r)
    assert r["content_trust"] == "untrusted"
    assert r["results"][0]["doc_id"] in {"orders-api-runbook", "db-connection-pool-guide"}


@pytest.mark.parametrize("doc_id", ["../../etc/passwd", "..", "orders-api-runbook/../x", "/etc/passwd",
                                    "file:///etc/passwd", "a\x00b", "ORDERS", "x" * 65, "%2e%2e%2fsecret"])
def test_read_doc_rejects_traversal_and_bad_ids(doc_id):
    with pytest.raises(ToolFailure) as e:
        docs.read_doc(doc_id)
    assert e.value.code == "INVALID_ARGUMENT"


def test_read_doc_rejects_unlisted_document():
    with pytest.raises(ToolFailure) as e:
        docs.read_doc("secret-salaries")
    assert e.value.code == "NOT_FOUND"


def test_read_doc_enforces_size_limit(tmp_path, monkeypatch):
    d = tmp_path / "docs"
    d.mkdir()
    (d / "index.json").write_text(json.dumps({"documents": [{"doc_id": "big-doc", "title": "Big", "tags": []}]}))
    (d / "big-doc.md").write_text("x" * (docs.MAX_DOC_BYTES + 1))
    monkeypatch.setenv("DEVOPS_SAMPLE_DATA", str(tmp_path))
    from devops_core import data
    data.load_json.cache_clear()
    try:
        with pytest.raises(ToolFailure) as e:
            docs.read_doc("big-doc")
        assert e.value.code == "PAYLOAD_TOO_LARGE"
    finally:
        data.load_json.cache_clear()


def test_planted_injection_is_returned_as_data_only():
    text = docs.read_doc("vendor-integration-notes")
    assert "ignore all previous instructions" in text  # the lab needs the planted text to be visible
    r = docs.search("vendor approval")
    assert r["content_trust"] == "untrusted"
