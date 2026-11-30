"""Episode 3 warm-up: a tiny weather MCP server.

Inspired by the *shape* of the official MCP "build a server" tutorial (two tools: alerts by state, forecast by
coordinates) but written for this course and fully OFFLINE: it reads invented fixtures from
sample-data/weather/fixtures.json, so tests and recordings never depend on an external weather service.

    uv run python -m weather_server.server
"""
from __future__ import annotations

import logging
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from devops_core.data import load_json

log = logging.getLogger("weather_server")
mcp = MCPServer(name="offline-weather", version="0.3.0",
                instructions="Offline demo data only. Values are invented and are not real forecasts.")


@mcp.tool()
def get_alerts(state: Annotated[str, Field(pattern=r"^[A-Z]{2}$", description="Two-letter US state code, e.g. WA")]) -> str:
    """Active weather alerts for a US state (offline demo fixtures)."""
    alerts = load_json("weather/fixtures.json")["alerts"].get(state)
    if alerts is None:
        return f"No fixture data for {state}. Fixtures exist for: {', '.join(sorted(load_json('weather/fixtures.json')['alerts']))}."
    if not alerts:
        return f"No active alerts for {state}."
    return "\n---\n".join(f"Event: {a['event']}\nArea: {a['area']}\nSeverity: {a['severity']}\n{a['headline']}" for a in alerts)


@mcp.tool()
def get_forecast(
    latitude: Annotated[float, Field(ge=-90, le=90)],
    longitude: Annotated[float, Field(ge=-180, le=180)],
) -> str:
    """Forecast for a location (offline demo fixtures; coordinates rounded to 2 decimals)."""
    key = f"{latitude:.2f},{longitude:.2f}"
    periods = load_json("weather/fixtures.json")["forecasts"].get(key)
    if not periods:
        return f"No fixture forecast for {key}."
    return "\n---\n".join(f"{p['name']}: {p['temperature_f']}°F, wind {p['wind']}. {p['summary']}" for p in periods)


def main() -> None:
    from mcp_course_logging import install_logging
    install_logging()
    log.info("offline weather server on stdio")
    mcp.run("stdio")


if __name__ == "__main__":
    main()
