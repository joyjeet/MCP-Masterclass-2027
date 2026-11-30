import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import era_diff  # noqa: E402

pytestmark = pytest.mark.skipif(not era_diff.SERVER.exists(), reason="run `npm ci` in scripts/inspector first")


def test_both_eras_connect_and_differ():
    d = asyncio.run(era_diff.diff())
    assert d["legacy"]["negotiated"] == "2025-11-25" and d["modern"]["negotiated"] == "2026-07-28"
    assert d["modern"]["tools"] >= d["legacy"]["tools"] > 0
    assert d["only_modern"] or d["only_legacy"]  # the eras really differ for this server
