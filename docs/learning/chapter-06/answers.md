# Chapter 6: answers

**MCP-06-Q1** — A. The mcp_extension system key, in x-functions-key.

`host.json` sets the MCP webhook to the `System` authorization level, so requests need the `mcp_extension` system key, read with `--query systemKeys.mcp_extension` and sent as `x-functions-key`.


**MCP-06-Q2** — D. 401

The host rejects the request before any tool code runs. The course recorded 401 for no key and 401 for a made-up key.


**MCP-06-Q3** — False

The key proves possession only. Everyone who holds it looks the same, there is no per-user audit trail or authorization, and a leaked key works for anyone. Chapter 7 derives the caller from a validated Microsoft Entra token.


**MCP-06-Q4** — B. The zip entries have no Unix permission bits, so on Linux they extract with mode 000 and the host cannot read them.

`ZipInfo` defaults to no permission bits. The course packager sets `external_attr = 0o100644 << 16` (regular file, rw-r--r--), and a test checks every entry.


**MCP-06-Q5** — C. Set use_result_schema=True on @app.mcp_tool.

With string annotations (`from __future__ import annotations`) the extension's auto-detection of `CallToolResult` fails and the result is turned into its string form. Setting `use_result_schema=True` explicitly fixes it, and a test asserts `useResultSchema` on every binding.


**MCP-06-Q6** — B. Sends a notification when the threshold is reached; spending continues until you delete the resources.

Budget alerts notify; they do not stop spending. Cost data also lags by several hours. Deleting your own resource group by its exact name is what ends the charges.


**MCP-06-Q7** — C. The course template creates nothing outside the dedicated resource group: no resource group, no subscription-level object and no Microsoft Entra object.

The sample's infrastructure works at subscription scope and creates an Entra app registration. The course keeps Chapter 6 inside one group you create, which narrows the permissions needed and makes cleanup a single, exact delete. Authentication is added separately in Chapter 7.


**MCP-06-Q8** — D. The key proves only possession, not who the caller is: rotate it (then read the new value again) and add Microsoft Entra ID authentication for identity, as in Chapter 7.

A Functions key is a shared secret: anyone who has it is accepted. It identifies no user and carries no roles. Rotation invalidates the leaked value (clients must read the new key), and identity comes from Entra ID in Chapter 7.
