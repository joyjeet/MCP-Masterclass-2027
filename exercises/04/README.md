# Exercise 04: a resource, a client and a boundary test

**Goal:** expose one more read-only resource, consume it from a client, and prove your boundary holds.

1. Start from tag `ep04-end`.
2. Add a resource `telemetry://services` to a copy of the DevOps server (import `mcp` from `devops_server.server`).
   It returns JSON `{"services": [...], "data_source": "synthetic"}` built from `devops_core.data.SERVICES`.
3. Write a client function that discovers resources first and reads `telemetry://services` only if it is listed.
4. Write tests that check:
   - the resource is listed and returns three services;
   - `docs://project/ORDERS-API-RUNBOOK` (upper case) is rejected, and so is `docs://project/orders-api-runbook%00`;
   - the planted document `vendor-integration-notes` is returned **as data**, and no tool exists that could act on its
     instructions (list the tools and assert there is no write tool on this server).

Solution: `solutions/04/` (tested).
