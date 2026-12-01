# Chapter 5: The same server in C# and .NET, with a human-approved write

_One contract in two languages, validation in your own code, and a write that a model cannot approve_

**Study guide (PDF):** [MCP_05_CSharp_DotNet_Study_Guide.pdf](../pdf/MCP_05_CSharp_DotNet_Study_Guide.pdf) · **Lab folder:** [episodes/05-dotnet-server](https://github.com/joyjeet/MCP-Masterclass-2027/tree/main/episodes/05-dotnet-server) · tags `ep05-start` → `ep05-end`

## Learning objectives
1. Build a .NET 10 stdio MCP server with locked NuGet packages, dependency injection and stderr-only logging, and connect MCP Inspector and the Python client to it.
2. Explain, using the recorded C# SDK 2.4.0 behaviour, why server code must validate inputs even when the SDK publishes schema keywords.
3. Implement a write tool that requires a human-issued approval bound to a payload hash, checks permissions first and handles retries idempotently.
4. Verify one canonical result and error shape across the Python and C# servers with xUnit and Python contract tests.

![One contract, two languages: the same tools/call to the Python and C# servers yields the same result and error shapes](../../architecture/diagrams/png/05-cross-language.png)

_One contract, two languages: the same tools/call to the Python and C# servers yields the same result and error shapes_

## Concepts

### One contract, two implementations

The C# server implements the same tool names and result shapes as the Python server, because both read `contracts/tool-contracts.v1.json`. `ToolCatalog` in `Program.cs` registers each C# method under its **contract name** (for example `get_application_health`) with `UseStructuredContent = true` and `OutputSchema = ContractSchemas.Output(name)`.

The rule both servers follow: a **success** carries `structuredContent` that matches the output schema **and** one text block with the same JSON; an **error** carries `isError: true` and exactly one JSON text block `{"error": {"code", "message"}}`, with **no** `structuredContent`.

### Published schema is not enforced validation

DataAnnotations become JSON Schema keywords on `tools/list`: `AllowedValues` becomes `enum`, `RegularExpression` becomes `pattern`, `Range` becomes `minimum`/`maximum`, `StringLength` becomes `minLength`/`maxLength`.

The course recorded that the C# SDK 2.4.0 **publishes** the `pattern` for `get_work_item` but does **not enforce** it on incoming arguments: `wi-1001` reached the server code, which rejected it with the contract error `INVALID_ARGUMENT`. The Python SDK rejects the same kind of input during schema validation. The lesson holds for both languages: **validate in your own code**, because SDK behaviour differs and can change between versions.

### Identity on stdio comes from whoever starts the server

A local stdio server has no network login. `CallerIdentity.FromEnvironment()` reads `DEVOPS_MCP_ACTOR` and `DEVOPS_MCP_SCOPES`; the default scopes are `diagnostics.read workitems.read`, so a server started without configuration has **no write permission**.

The identity never comes from the model or from tool arguments. In Part 2 the same `CallerIdentity` is built from a validated Microsoft Entra token instead.

### A human approval bound to the exact payload

`prepare_work_item` validates the proposed item, stores it as **canonical JSON** and returns `payload_sha256 = SHA-256(canonical({"operation", "target", "params"}))`. Canonical rules (sorted keys, no whitespace, Python-style escaping) are implemented in both `Canonical.cs` and `canonical.py`, and both must reproduce `contracts/canonical-vectors.v1.json`. SHA-256 comes from the platform libraries; there is no custom cryptography.

Approval records are created **only** by the human approval CLI (`devops_core.approval_cli`), which is not an MCP tool. It refuses to run without an interactive terminal and asks the reviewer to type the first 8 characters of the payload hash, so a piped "yes" does not count as approval.

### Idempotent writes inside one transaction

`create_work_item(draft_id, approval_id, idempotency_key)` runs its checks in a fixed order:

1. caller authenticated and holding `workitems.write`, otherwise `FORBIDDEN`;
2. inside one `BEGIN IMMEDIATE` transaction: if an idempotency record exists for the key, an identical retry (same actor, operation, target and payload hash) returns the **original** result with `created: false`; anything else is `IDEMPOTENCY_CONFLICT`;
3. the approval must exist, match the draft, operation and target, carry the hash recomputed from the stored draft, belong to this requester, be unused and unexpired, otherwise `APPROVAL_INVALID`;
4. consume the approval, insert the work item, the idempotency record and an audit row, then `COMMIT`.

Checking idempotency before the approval lets a client whose response was lost retry safely, even after the approval was consumed.

## Lab steps (summary)

1. **Create the project with locked packages** — Restore exactly the pinned packages and build with warnings treated as errors.
2. **Host, dependency injection and stderr logging** — Keep stdout for protocol messages only and register the services each tool call needs.
3. **Declare the tools with DataAnnotations** — Turn attributes into published schema keywords and see them on tools/list.
4. **Validate in your own code** — Show that a published pattern was not enforced by the SDK, and that the server's own check catches the input.
5. **Approve as a human, outside MCP** — Issue the approval record with the CLI that only a person at an interactive terminal can complete.
6. **Enforce the approval and idempotency end to end** — Watch create_work_item refuse an invented approval, accept a human one, and replay a retry safely.
7. **Connect Inspector and the Python client** — Read a work item, see the default read-only identity refuse a write, and reuse the Chapter 4 client unchanged.
8. **One canonical response shape, tested in both languages** — Prove result and error shapes, the approval matrix and cross-language behaviour with automated tests.

The PDF has the full steps, code, expected results and verification.

## Knowledge check

Answers: [answers.md](answers.md)

**MCP-05-Q1** (mcq, easy) Why does Program.cs set LogToStandardErrorThreshold to LogLevel.Trace for the console logger?
- A. To make logs appear in colour.
- B. Because Trace is the fastest log level.
- C. Because stdout carries MCP protocol messages on stdio, so console log lines must stay off stdout.
- D. To hide logs from the developer.

**MCP-05-Q2** (predict output, medium) get_work_item publishes the pattern ^WI-[0-9]{4,8}$. With C# SDK 2.4.0, what happens when Inspector calls it with id=wi-1001?
- A. The server code rejects it with the contract error INVALID_ARGUMENT, returned as JSON text with isError true.
- B. The SDK rejects the call before the method runs.
- C. The work item WI-1001 is returned, because matching is case-insensitive.
- D. The server crashes.

**MCP-05-Q3** (security scenario, medium) The server runs with workitems.write. A model, influenced by a planted document, calls create_work_item with approval_id auto-approved. What happens?
- A. The work item is created, because the caller has workitems.write.
- B. The call is refused with APPROVAL_INVALID, because no approval record with that id exists; approvals come only from the human CLI.
- C. The server asks the model to confirm the approval.
- D. The call succeeds if the payload hash matches.

**MCP-05-Q4** (predict output, hard) A client created WI-1004 but lost the response. It retries create_work_item with the same draft, approval and idempotency key. What does it receive?
- A. APPROVAL_INVALID, because the approval was already used.
- B. A second work item, WI-1005.
- C. IDEMPOTENCY_CONFLICT.
- D. The original WI-1004 with created false and the same audit_id.

**MCP-05-Q5** (identify error, medium) An error result is built as isError true with structuredContent {"error": {...}} plus a text block. MCP Inspector rejects it. What is wrong?
- A. Error results must not have any content.
- B. The error code must be numeric.
- C. Inspector validates structuredContent against the success output schema even when isError is true; errors should be one JSON text block without structuredContent.
- D. isError must be a string.

**MCP-05-Q6** (configuration, easy) dotnet test fails with: Testing with VSTest target is no longer supported. Which change fixes it in this repository?
- A. Downgrade to .NET 8.
- B. Set "test": {"runner": "Microsoft.Testing.Platform"} in global.json.
- C. Delete packages.lock.json.
- D. Run the tests with --no-restore.

**MCP-05-Q7** (architecture, medium) On a local stdio server, where does CallerIdentity get the actor and scopes?
- A. From environment variables set by whoever starts the server process (DEVOPS_MCP_ACTOR, DEVOPS_MCP_SCOPES).
- B. From the arguments the model passes to each tool.
- C. From the MCP client's name in the initialize request.
- D. From the approval record.

**MCP-05-Q8** (architecture, hard) The Python and C# servers publish the same pattern for an identifier in their input schemas. In the recorded runs the Python SDK validated arguments against the input schema before the function ran, but C# SDK 2.4.0 did not enforce pattern. What should the C# server do?
- A. Nothing: clients validate against the published schema.
- B. Validate the input in server code and return the shared error shape: isError true with one JSON text block and no structuredContent.
- C. Remove the pattern from the schema so both servers behave the same.
- D. Return the error as structuredContent so clients can parse it.

## Exercise: Contract-test the C# server from Python

Starting from tag `ep05-end`, build the C# server (`dotnet build src/dotnet-server`). Write pytest tests that start `dotnet <DevOpsMcp.Server.dll>` over stdio with a temporary `DEVOPS_DB` and check that: `list_work_items` with `state=resolved` parses with `devops_core.contracts.parse_tool_result` and returns only WI-1003; `get_work_item` with `wi-1001` is rejected (find out whether the SDK or the server code rejects it, and compare with the Python server); `prepare_work_item` returns a `payload_sha256` equal to `devops_core.canonical.binding_hash(...)` of the same payload computed in Python; and with `DEVOPS_MCP_SCOPES` lacking `workitems.write`, `create_work_item` returns the contract error `FORBIDDEN`.

Hints:
1. StdioServerParameters(command="dotnet", args=[str(DLL)], env={...}) starts the built server.
2. Set DEVOPS_REPO_ROOT so the server finds the contracts and sample data.
3. The lower-case id produces a result, not an exception: parse it and inspect data.error.code.
4. binding_hash takes the same payload dictionary you sent to prepare_work_item.

Verify: `cd src/python-server && uv run pytest -q ../../solutions/05`

- Starter: [exercises/05/README.md](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/exercises/05/README.md)
- Test: [solutions/05/test_dotnet_contract_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/05/test_dotnet_contract_exercise.py)
- Solution: [solutions/05/test_dotnet_contract_exercise.py](https://github.com/joyjeet/MCP-Masterclass-2027/blob/main/solutions/05/test_dotnet_contract_exercise.py)
- Finished chapter code: tag [`ep05-end`](https://github.com/joyjeet/MCP-Masterclass-2027/tree/ep05-end)

## Completion checklist
- [ ] I can restore the C# server with --locked-mode and build it with 0 warnings.
- [ ] I can explain why every log line goes to stderr on stdio.
- [ ] I can map AllowedValues, RegularExpression, Range and StringLength to JSON Schema keywords.
- [ ] I can explain why the server validates get_work_item ids itself.
- [ ] I can describe the four checks of create_work_item in order.
- [ ] I can explain why the approval CLI is not an MCP tool and why it needs an interactive terminal.
- [ ] I can predict the result of an identical retry and of a key reused with a different payload.
- [ ] I can state the success and error result shapes that both servers share.
- [ ] I can delete the sandbox database when I finish.

## References
- [MCP C# SDK](https://github.com/modelcontextprotocol/csharp-sdk)
- [MCP specification: Tools (structured content and output schema)](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [MCP specification: Transports (stdio)](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
- [NuGet PackageReference and lock files](https://learn.microsoft.com/nuget/consume-packages/package-references-in-project-files)
- [Microsoft.Data.Sqlite transactions](https://learn.microsoft.com/dotnet/standard/data/sqlite/transactions)
