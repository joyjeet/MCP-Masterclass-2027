# Exercise 06: prove the Azure Functions host did not change the contract

**Goal:** show, without Azure, that moving the tools from stdio to Azure Functions changed only the host.

1. Start from tag `ep06-end`. Create the Functions test environment: `cd src/azure-functions && uv sync --locked`.
2. Write pytest tests that:
   - call each Functions tool wrapper (`function_app._result`) and the Episode 3 stdio implementation (`devops_core`) with the
     same arguments, and check that both results pass `devops_core.contracts.parse_tool_result` and are **equal**;
   - check that an invalid service gives the contract error `INVALID_ARGUMENT` as **JSON text only** (no structured content)
     with `isError` set;
   - build the deployment package and check that every zip entry is a readable regular file, that the human approval CLI
     (`approval_cli.py`) is **not** in it, and that `host.json` keeps `webhookAuthorizationLevel` = `System`.
3. Optional, live: with your own deployment, `curl` the endpoint without `x-functions-key` and record the status code.
   Explain why a valid function key still tells the server nothing about **who** is calling (Episode 7).

Solution: `solutions/06/` (tested offline; the live step is not part of the automated solution).
