"""Solution 04: DevOps server + telemetry://services resource, and a capability-aware client helper."""
import json

from devops_core.data import SERVICES
from devops_server.server import mcp


@mcp.resource("telemetry://services", name="services", mime_type="application/json",
              description="Fictional services known to the diagnostics server")
def services() -> str:
    return json.dumps({"services": list(SERVICES), "data_source": "synthetic"})


async def read_services_if_listed(client) -> dict | None:
    listed = {str(r.uri) for r in (await client.list_resources()).resources}
    if "telemetry://services" not in listed:
        return None
    res = await client.read_resource("telemetry://services")
    return json.loads(res.contents[0].text)


if __name__ == "__main__":
    from mcp_course_logging import install_logging
    install_logging()
    mcp.run("stdio")
