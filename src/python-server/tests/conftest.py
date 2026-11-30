import os
import sys
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[1]
REPO = SERVER_DIR.parents[1]
PY = sys.executable


def stdio_params(module: str):
    from mcp import StdioServerParameters
    return StdioServerParameters(command=PY, args=["-m", module], cwd=str(SERVER_DIR),
                                 env={**os.environ, "PYTHONPATH": str(SERVER_DIR)})
