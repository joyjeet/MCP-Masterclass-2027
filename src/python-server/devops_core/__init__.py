"""devops_core: business logic shared by every DevOps-assistant host (stdio server, Azure Functions, tests).

It knows nothing about MCP. Hosts translate its return values and ToolFailure errors into protocol results.
All data is SYNTHETIC (fictional Contoso Orders); see sample-data/README.md.
"""
from .errors import ToolFailure

__all__ = ["ToolFailure"]
