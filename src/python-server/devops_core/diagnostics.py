"""get_application_health and get_error_summary over synthetic telemetry."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from .data import SERVICES, load_json
from .errors import ToolFailure


def _service(service: object) -> str:
    if not isinstance(service, str) or service not in SERVICES:
        raise ToolFailure("INVALID_ARGUMENT", f"service must be one of {', '.join(SERVICES)}")
    return service


def get_application_health(service: str) -> dict:
    svc = _service(service)
    h = load_json("telemetry/health.json")
    s = h["services"][svc]
    return {"service": svc, "status": s["status"], "checks": [dict(c) for c in s["checks"]],
            "observed_at": h["observed_at"], "data_source": "synthetic"}


def get_error_summary(service: str, window_minutes: int = 60) -> dict:
    svc = _service(service)
    if isinstance(window_minutes, bool) or not isinstance(window_minutes, int) or not 5 <= window_minutes <= 1440:
        raise ToolFailure("INVALID_ARGUMENT", "window_minutes must be an integer between 5 and 1440")
    data = load_json("telemetry/errors.json")
    end = datetime.fromisoformat(data["window_end"].replace("Z", "+00:00"))
    start = end - timedelta(minutes=window_minutes)
    events = [e for e in data["events"] if e["service"] == svc
              and start < datetime.fromisoformat(e["at"].replace("Z", "+00:00")) <= end]
    counts = Counter(e["code"] for e in events)
    top = []
    for code, n in counts.most_common(5):
        mine = [e for e in events if e["code"] == code]
        top.append({"code": code, "message": mine[0]["message"], "count": n,
                    "first_seen": min(e["at"] for e in mine), "last_seen": max(e["at"] for e in mine)})
    return {"service": svc, "window_minutes": window_minutes, "total_errors": len(events), "top_errors": top,
            "data_source": "synthetic"}
