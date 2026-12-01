# Chapter 6: Remote MCP on Azure Functions

_Same tools, new host: Flex Consumption, a keyless resource group, and a system key that proves possession, not identity_

**Study guide (PDF):** [MCP_06_Azure_Functions_Study_Guide.pdf](../pdf/MCP_06_Azure_Functions_Study_Guide.pdf) · **Lab folder:** [episodes/06-azure-functions](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/06-azure-functions) · tags `ep06-start` → `ep06-end`

## Learning objectives
1. Host the same devops_core tools on Azure Functions with the MCP extension and verify that the success and error result shapes are unchanged.
2. Deploy resource-group-scoped Flex Consumption infrastructure with Bicep after a what-if preview, using a managed identity instead of storage keys.
3. Build a reproducible deployment package, deploy it, and connect MCP Inspector to /runtime/webhooks/mcp with the mcp_extension system key.
4. Explain what the system key proves and does not prove, and control cost by bounding scale, watching Cost Management and deleting your own resource group.

![Remote MCP on Azure Functions: Inspector calls /runtime/webhooks/mcp with the mcp_extension system key; tool triggers import the same devops_core](../../architecture/diagrams/png/06-azure-functions.png)

_Remote MCP on Azure Functions: Inspector calls /runtime/webhooks/mcp with the mcp_extension system key; tool triggers import the same devops_core_

## Concepts

### Only the host changes

`function_app.py` declares three read-only tools with `@app.mcp_tool(use_result_schema=True)` and `@app.mcp_tool_property(...)`. Each tool calls the **same** `devops_core` function as the stdio servers and wraps the result with the same `_result` helper: success is `structuredContent` plus identical JSON text; failure is the contract error as JSON text only, with `isError: true`.

The Functions MCP extension serves the tools over Streamable HTTP at `https://<app>.azurewebsites.net/runtime/webhooks/mcp`. The write tool `create_work_item` stays local in Part 1, and the human approval CLI is **never deployed**.

### Flex Consumption, bounded

The Bicep template creates a **Flex Consumption** plan (`FC1`) and a Python 3.13 function app. Flex Consumption bills per execution and memory use over time, and adds storage, Log Analytics and Application Insights charges. The template bounds what it can:

- `maximumInstanceCount` 10 limits scale-out, so a runaway client cannot create many instances;
- `instanceMemoryMB` 2048 (allowed values 512, 2048, 4096);
- a Log Analytics daily ingestion cap of 0.1 GB.

**Estimates are not bills.** Check Cost Management, remember that cost data lags by several hours, and treat a budget alert as a notification only: it does not stop spending. The course's cost assumptions are in `docs/azure-deployment/COST_ESTIMATE.md`; your costs depend on your region, usage and pricing at the time.

### Resource-group scope and a what-if preview

`main.bicep` declares `targetScope = 'resourceGroup'`. It creates no resource group, no subscription-level object and no Microsoft Entra object, which is why the official sample's subscription-scoped `infra/` folder is not used. You create your own group first, then deploy into it.

`az deployment group what-if` previews the change before anything is created. For a new, dedicated group the preview should list only `Create` operations inside that group. Use `--mode Incremental`; never use `--mode Complete` on a group that contains anything else, because Complete mode deletes resources that are not in the template.

### Identities instead of keys for storage and monitoring

The storage account sets `allowSharedKeyAccess: false`, so no account key can be used. The function app runs with a **user-assigned managed identity** that receives three data-plane roles on the course's own resources: Storage Blob Data Owner and Storage Table Data Contributor on the storage account, and Monitoring Metrics Publisher on Application Insights. Application Insights sets `DisableLocalAuth: true`.

App settings such as `AzureWebJobsStorage__credential: managedidentity` tell the Functions host to use the identity instead of a connection string with a key.

### What the system key proves, and what it does not

`host.json` keeps `extensions.mcp.system.webhookAuthorizationLevel` at `System`, so every request to the MCP endpoint must carry the `mcp_extension` **system key** in the `x-functions-key` header. Without it, or with a wrong key, the endpoint answers 401.

The key proves **possession**: the caller has the key. It does **not** say who the caller is, because everyone holding the key looks the same. A key can leak like any shared secret, and it gives no per-user audit trail or authorization. Chapter 7 puts Microsoft Entra ID in front of the endpoint and derives the caller from a platform-validated token.

## Lab steps (summary)

1. **Reuse devops_core in a Functions app** — Declare the three read-only tools as MCP tool triggers and keep the result contract.
2. **Read the resource-group-scoped template** — Confirm the template's scope and the parameters that bound scale and log ingestion.
3. **Create your own group, preview, then deploy** — Deploy only into a dedicated resource group, after a what-if that shows only creates.
4. **Package reproducibly and deploy with a remote build** — Build a fixed, safe package and deploy it so the platform installs the pinned requirements.
5. **Connect MCP Inspector with the system key** — Reach the remote Streamable HTTP endpoint without writing the key to disk.
6. **Verify the same contract remotely** — Show that a success and an error from Azure have the same shapes as from the stdio servers.
7. **Call the endpoint without the key** — Observe the 401 boundary and reason about what a valid key would and would not prove.
8. **Delete your resource group** — Stop charges by deleting exactly the group you created, then confirm it is gone.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-06-Q1** (mcq, easy) Which credential does MCP Inspector need to call the chapter's /runtime/webhooks/mcp endpoint, and in which header?
- A. The mcp_extension system key, in x-functions-key.
- B. The storage account key, in Authorization.
- C. The default host key, in x-api-key.
- D. No credential; the endpoint is public.

**MCP-06-Q2** (predict output, easy) You POST a tools/list request to https://<app>.azurewebsites.net/runtime/webhooks/mcp with no x-functions-key header. What status code comes back?
- A. 200 with the tool list.
- B. 404
- C. 500
- D. 401

**MCP-06-Q3** (true false, easy) A valid mcp_extension key shows that the caller holds the key, but not which user is calling.
- A. True
- B. False

**MCP-06-Q4** (identify error, hard) After deployment the host never starts and the logs say Access to the path '/home/site/wwwroot/host.json' is denied. The package was written with zipfile.ZipInfo without setting external_attr. What is the error?
- A. host.json has invalid JSON.
- B. The zip entries have no Unix permission bits, so on Linux they extract with mode 000 and the host cannot read them.
- C. The function app needs a storage key.
- D. Python 3.13 is not supported on Flex Consumption.

**MCP-06-Q5** (configuration, medium) A remote tool returns text like meta=None content=[TextContent(...)] and no structuredContent. Which change restores the contract?
- A. Remove the return type annotation.
- B. Switch to the non-Preview extension bundle.
- C. Set use_result_schema=True on @app.mcp_tool.
- D. Return a plain string.

**MCP-06-Q6** (security scenario, easy) You set a budget alert on your lab resource group and then leave the deployment running for a week. What does the alert do?
- A. Stops all resources when the budget is reached.
- B. Sends a notification when the threshold is reached; spending continues until you delete the resources.
- C. Deletes the resource group automatically.
- D. Caps the bill at the budget amount.

**MCP-06-Q7** (architecture, medium) Why does the course use its own main.bicep with targetScope = 'resourceGroup' instead of the official sample's infra/ folder?
- A. Bicep cannot deploy Flex Consumption at subscription scope.
- B. Resource-group scope is cheaper.
- C. The course template creates nothing outside the dedicated resource group: no resource group, no subscription-level object and no Microsoft Entra object.
- D. The sample does not use Bicep.

**MCP-06-Q8** (security scenario, hard) The mcp_extension system key for your Function App appears in a public CI log. Calls with that key from an unknown address succeed. Which statement is correct?
- A. The calls must be from you, because only the owner can hold a system key.
- B. The calls are harmless because system keys are read-only.
- C. Deleting the CI log revokes the key.
- D. The key proves only possession, not who the caller is: rotate it (then read the new value again) and add Microsoft Entra ID authentication for identity, as in Chapter 7.

## Exercise: Prove the Azure Functions host did not change the contract

Starting from tag `ep06-end`, create the Functions test environment (`cd src/azure-functions && uv sync --locked`). Write pytest tests that call each Functions tool wrapper (`function_app._result`) and the stdio implementation in `devops_core` with the same arguments, and check that both pass `devops_core.contracts.parse_tool_result` and are equal; that an invalid service gives `INVALID_ARGUMENT` as JSON text only, with `isError` set; and that the built package has only readable regular files, does not contain `approval_cli.py`, and keeps `webhookAuthorizationLevel` at `System` in `host.json`. Optional live step with your own deployment: `curl` the endpoint without `x-functions-key`, record the status code, and explain why a valid key still says nothing about who is calling.

Hints:
1. Put src/azure-functions and src/python-server on sys.path before importing function_app and devops_core.
2. Convert the CallToolResult to a dict with content, structuredContent and isError before parsing.
3. The mode bits are external_attr >> 16; check stat.S_ISREG and read permission.
4. Run scripts/azure/package_functions.py from the test and open dist/functions.zip.

Verify: `cd src/azure-functions && uv run pytest -q ../../solutions/06`

- Starter: [exercises/06/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/06/README.md)
- Test: [solutions/06/test_functions_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/06/test_functions_exercise.py)
- Solution: [solutions/06/test_functions_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/06/test_functions_exercise.py)
- Finished chapter code: tag [`ep06-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep06-end)

## Completion checklist
- [ ] I can run the Functions offline tests and get 7 passed.
- [ ] I can explain why use_result_schema=True and the Preview bundle are set.
- [ ] I previewed the deployment with what-if and saw only creates inside my own group.
- [ ] I can explain how the template avoids storage keys and which identity it uses.
- [ ] I can deploy the package and list three mcpToolTrigger functions.
- [ ] I can connect Inspector with the mcp_extension key held in a shell variable, not a file.
- [ ] I can show that an invalid service returns INVALID_ARGUMENT as JSON text with isError true.
- [ ] I can show a 401 without the key and explain why a valid key is not an identity.
- [ ] I deleted my resource group by its exact name and confirmed az group exists returns false.
- [ ] I know a budget alert notifies but does not stop spending, and I will check Cost Management after the billing delay.

## References
- [Azure Functions MCP extension](https://learn.microsoft.com/azure/azure-functions/functions-bindings-mcp)
- [Azure Functions Flex Consumption plan](https://learn.microsoft.com/azure/azure-functions/flex-consumption-plan)
- [Official sample: remote-mcp-functions-python (MIT)](https://github.com/Azure-Samples/remote-mcp-functions-python)
- [Bicep what-if operation](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-what-if)
- [ARM template what-if operation](https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if)
- [Azure Functions deployment technologies](https://learn.microsoft.com/azure/azure-functions/functions-deployment-technologies)
