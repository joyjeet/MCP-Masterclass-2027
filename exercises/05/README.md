# Exercise 05: contract-test the C# server from Python

**Goal:** prove the C# server keeps the shared contract, using the same strict parser the course uses.

1. Start from tag `ep05-end`. Build: `dotnet build src/dotnet-server`.
2. Write pytest tests that start `dotnet <DevOpsMcp.Server.dll>` over stdio with a temporary `DEVOPS_DB` and check:
   - `list_work_items` with `state=resolved` parses with `devops_core.contracts.parse_tool_result` and returns only WI-1003;
   - `get_work_item` with `wi-1001` (lower case) is rejected. Find out WHO rejects it: the SDK (schema) or the server code
     (contract error `INVALID_ARGUMENT`)? Compare with the Python server, and explain why server-side validation is required either way;
   - `prepare_work_item` returns a `payload_sha256` equal to `devops_core.canonical.binding_hash(...)` of the same payload
     computed in Python (cross-language hashing);
   - with `DEVOPS_MCP_SCOPES` lacking `workitems.write`, `create_work_item` returns the contract error `FORBIDDEN`.

Solution: `solutions/05/` (tested; needs the .NET SDK).
