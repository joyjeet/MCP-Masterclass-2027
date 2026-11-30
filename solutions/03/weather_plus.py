"""Solution 03: the offline weather server plus a structured get_alert_count tool."""
from typing import Annotated, TypedDict

from pydantic import Field

from devops_core.data import load_json
from weather_server.server import mcp


class AlertCount(TypedDict):
    state: str
    count: int


@mcp.tool()
def get_alert_count(state: Annotated[str, Field(pattern=r"^[A-Z]{2}$")]) -> AlertCount:
    """Number of active alerts for a US state (offline fixtures). Structured output."""
    alerts = load_json("weather/fixtures.json")["alerts"].get(state, [])
    return {"state": state, "count": len(alerts)}


if __name__ == "__main__":
    from mcp_course_logging import install_logging
    install_logging()
    mcp.run("stdio")
