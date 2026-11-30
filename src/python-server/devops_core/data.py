"""Locate the synthetic sample data. Override with DEVOPS_SAMPLE_DATA (used by Azure Functions packaging)."""
from __future__ import annotations

import json
import os
from functools import cache
from pathlib import Path

SERVICES = ("orders-api", "payments-api", "inventory-api")


def data_root() -> Path:
    env = os.environ.get("DEVOPS_SAMPLE_DATA")
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "sample-data" / "telemetry").is_dir():
            return parent / "sample-data"
    # packaged copy next to the package (Azure Functions deployment)
    return here.parent / "sample_data"


@cache
def load_json(rel: str) -> dict:
    return json.loads((data_root() / rel).read_text(encoding="utf-8"))
