import os
import sys
from pathlib import Path

import pytest

SERVER_DIR = Path(__file__).resolve().parents[1]
REPO = SERVER_DIR.parents[1]
PY = sys.executable


def stdio_params(module: str):
    from mcp import StdioServerParameters
    return StdioServerParameters(command=PY, args=["-m", module], cwd=str(SERVER_DIR),
                                 env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})


@pytest.fixture
def store(tmp_path):
    from devops_core.workitems import WorkItemStore
    s = WorkItemStore(tmp_path / "wi.sqlite")
    yield s
    s.close()
