import os, sys, pathlib, asyncio
from types import SimpleNamespace as NS
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from code_sample_probe import language_report, parse_samples, run


def test_parse_prefers_structured_then_text():
    assert parse_samples(NS(structured_content={"results": [{"a": 1}]}, content=[])) == [{"a": 1}]
    assert parse_samples(NS(structured_content=None, content=[NS(text='{"results": [{"b": 2}]}')])) == [{"b": 2}]


def test_language_report_detects_mismatch():
    r = language_report([{"language": "python"}, {"language": "shell"}], "python")
    assert r == {"requested": "python", "returned": {"python": 1, "shell": 1}, "all_match": False}


@pytest.mark.live
@pytest.mark.skipif(os.environ.get("MCP_COURSE_OFFLINE") == "1", reason="offline run requested")
def test_live_code_sample_search():
    out = asyncio.run(run("Azure Functions MCP tool trigger", "python"))
    assert out["count"] > 0 and all(l and l.startswith("https://learn.microsoft.com") for l in out["links"])
    assert "returned" in out["languages"]  # the result is reported, never assumed
