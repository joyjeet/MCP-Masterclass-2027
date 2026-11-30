# Episode 5: Build MCP Servers with C# and .NET

> Part 1 (local, no Azure) · Difficulty: intermediate · 22 min video, 90 min hands-on
> Starting tag: `ep05-start` (= `ep04-end`) · Solution tag: `ep05-end` · Video: link added when the video is public

## Learning objectives
1. Create a .NET 10 MCP server with **locked** NuGet packages (`ModelContextProtocol` 2.4.0).
2. Use dependency injection and stderr logging in a stdio server.
3. Implement `get_application_health` with the **same canonical result** as the Python server.
4. Build a SQLite **sandbox** work-item repository: `get_work_item`, `list_work_items`, `prepare_work_item`.
5. Implement `create_work_item` with an **independently enforced human approval** and **idempotency**.
6. Connect Inspector, then the **Python** client, to the C# server.
7. Verify one strict canonical response schema across languages with xUnit and shared contract tests.

## Prerequisites
Episodes 3–4 (or `git checkout ep05-start`), **.NET SDK 10.0.107** (`global.json` pins it, with `rollForward: latestPatch`), Node 24 + Inspector.

| Platform | Install .NET 10 SDK | Tested |
|---|---|---|
| macOS | `brew install dotnet` or the official installer from dot.net | macOS (Homebrew 10.0.107): **yes** |
| Linux | the official `dotnet-install.sh --version 10.0.107` or distro packages | not run |
| Windows | `winget install Microsoft.DotNet.SDK.10` | not run |

## Step 1: project and locked packages
[`src/dotnet-server/DevOpsMcp.Server/DevOpsMcp.Server.csproj`](../../src/dotnet-server/DevOpsMcp.Server/DevOpsMcp.Server.csproj):
```xml
<TargetFramework>net10.0</TargetFramework>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors>
<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
...
<PackageReference Include="Microsoft.Extensions.Hosting" Version="10.0.15" />
<PackageReference Include="ModelContextProtocol" Version="2.4.0" />
<PackageReference Include="Microsoft.Data.Sqlite" Version="10.0.15" />
```
```bash
cd src/dotnet-server
dotnet restore --locked-mode     # fails if packages.lock.json does not match
dotnet build --no-restore
```
Actual: [dotnet-version](evidence/captures/dotnet-version.json), [restore](evidence/captures/dotnet-restore-locked.json),
[build](evidence/captures/dotnet-build.json).

## Step 2: host, DI and logging
[`Program.cs`](../../src/dotnet-server/DevOpsMcp.Server/Program.cs):
```csharp
var builder = Host.CreateApplicationBuilder(args);
builder.Logging.ClearProviders();
builder.Logging.AddConsole(o => o.LogToStandardErrorThreshold = LogLevel.Trace);   // stdout = protocol only
builder.Services.AddSingleton<Telemetry>();
builder.Services.AddSingleton(_ => new WorkItemStore(Environment.GetEnvironmentVariable("DEVOPS_DB") ?? "devops.sqlite"));
builder.Services.AddSingleton(_ => CallerIdentity.FromEnvironment());
builder.Services.AddMcpServer(...).WithStdioServerTransport().WithTools(ToolCatalog.Create());
```
`ToolCatalog` registers each method under its **contract name** with `UseStructuredContent = true` and
`OutputSchema = ContractSchemas.Output(name)`, read from `contracts/tool-contracts.v1.json`.

**Identity on stdio:** there is no network login, so the server's identity comes from whoever starts it
(`DEVOPS_MCP_ACTOR`, `DEVOPS_MCP_SCOPES`, default `diagnostics.read workitems.read`, so **no write permission**). It never
comes from the model. In Part 2 the same `CallerIdentity` is built from a validated Microsoft Entra token.

## Step 3: tools
[`DevOpsTools.cs`](../../src/dotnet-server/DevOpsMcp.Server/DevOpsTools.cs). DataAnnotations become schema keywords:
```csharp
public CallToolResult GetApplicationHealth(
    [Description("Fictional service name"), AllowedValues("orders-api", "payments-api", "inventory-api")] string service)
    => Run("get_application_health", () => telemetry.GetApplicationHealth(service));
```
`AllowedValues` → `enum`, `RegularExpression` → `pattern`, `Range` → `minimum/maximum`, `StringLength` → `minLength/maxLength`
(see [inspector-tools-list](evidence/captures/inspector-tools-list.json)).

**Real finding (2026-11-30):** the C# SDK 2.4.0 **publishes** these keywords but does **not enforce** `pattern` on incoming
arguments. `get_work_item` with `wi-1001` reached the server code, which rejected it with the contract error
`INVALID_ARGUMENT`. The Python SDK rejects the same kind of input during schema validation. Lesson: **validate in your
own code**, always.
Actual: [inspector-get-work-item-bad-pattern](evidence/captures/inspector-get-work-item-bad-pattern.json) and the test
`test_dotnet_server_validates_input_itself`.

## Step 4: the SQLite sandbox repository
[`WorkItemStore.cs`](../../src/dotnet-server/DevOpsMcp.Server/WorkItemStore.cs) uses the **shared** schema
[`contracts/workitems-schema.v1.sql`](../../contracts/workitems-schema.v1.sql) (also used by Python `devops_core` and
the Python approval CLI). Tables: `work_items`, `drafts`, `approvals`, `operations` (idempotency), `audit`.

`prepare_work_item` validates the payload, stores it as **canonical JSON**, and returns
`payload_sha256 = SHA-256(canonical({"operation","target","params"}))`. Canonical rules (sorted keys, no whitespace, Python-style
`\uXXXX` escaping, strings/arrays/objects only) are implemented in [`Canonical.cs`](../../src/dotnet-server/DevOpsMcp.Server/Canonical.cs)
and [`canonical.py`](../../src/python-server/devops_core/canonical.py), and both must reproduce
[`contracts/canonical-vectors.v1.json`](../../contracts/canonical-vectors.v1.json). (The DEL character `0x7f` vector caught
a real mismatch during development.) SHA-256 comes from the BCL. There is no custom cryptography.

## Step 5: human approval and idempotency (the only write)
The approval record is created **only** by the human approval CLI ([`devops_core/approval_cli.py`](../../src/python-server/devops_core/approval_cli.py)),
which is not an MCP tool. It refuses to run without an interactive terminal and asks you to type the payload hash prefix:
```bash
cd src/python-server
DEVOPS_DB=../dotnet-server/devops.sqlite uv run python -m devops_core.approval_cli show DRAFT-xxxxxxxxxxxx
DEVOPS_DB=../dotnet-server/devops.sqlite uv run python -m devops_core.approval_cli approve DRAFT-xxxxxxxxxxxx --requester user:alice
# optional: DEVOPS_APPROVER=human:reviewer-demo records a display name instead of your OS user name
```
`create_work_item(draft_id, approval_id, idempotency_key)` runs these checks **in this order**, inside one
`BEGIN IMMEDIATE` transaction:
1. caller authenticated and holds `workitems.write` (else `FORBIDDEN`);
2. **idempotency record exists?** Same actor + operation + target + payload hash → return the **original** result
   (`created: false`). This works even after the approval was consumed or expired, so a client whose response was lost can retry
   safely. Anything else → `IDEMPOTENCY_CONFLICT`;
3. approval exists, is for this draft/operation/target, its hash equals the hash **recomputed from the stored draft**, it is for
   this requester, unused and unexpired (else `APPROVAL_INVALID`);
4. consume approval + insert work item + insert idempotency record + audit row → `COMMIT` (all or nothing).

A model-supplied field such as `approved: true` does not exist in the schema and is never read.

## Step 6: connect Inspector and the Python client
```bash
cd src/dotnet-server
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server --method tools/list
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json dotnet run --project DevOpsMcp.Server \
  --method tools/call --tool-name get_work_item --tool-arg id=WI-1002
cd ../python-client && uv run python -m mcp_course_client.devops_client dotnet
```
Actual: [get-work-item](evidence/captures/inspector-get-work-item.json), [create without write scope → FORBIDDEN](evidence/captures/inspector-create-without-scope.json),
[Python client → C#](evidence/captures/python-client-to-dotnet.json) (negotiated 2026-07-28; no resources/prompts advertised,
so the client skips them).

## Step 7: the approval boundary end to end
```bash
cd src/python-server && uv run python ../../scripts/capture/ep05_approval_flow.py
```
Actual transcript ([approval-flow-demo.json](evidence/captures/approval-flow-demo.json)):
1. `prepare_work_item` on the C# server → draft + `payload_sha256`;
2. `create_work_item` with the planted value `auto-approved` → **`APPROVAL_INVALID`**;
3. `echo yes | approval_cli approve ...` → **refused, exit 3** (no interactive terminal);
4. approval issued. In this automated capture the CLI's library function stands in for the reviewer and is labelled
   `HARNESS-AS-REVIEWER`. In the video the reviewer runs the CLI interactively;
5. `create_work_item` with the real approval → `created: true`, `WI-1004`;
6. identical retry → `created: false`, same `WI-1004`, same `audit_id`; same key with a different payload → `IDEMPOTENCY_CONFLICT`.

## Step 8: one canonical response schema, both languages
Rule ([contract](../../contracts/tool-contracts.v1.json) `normalisation`): a **successful** result has `structuredContent` matching
the output schema **and** one text block with the same JSON. An **error** result has one JSON text block
`{"error":{"code","message"}}` and **no** `structuredContent`.

**Real finding (2026-11-30):** error results first carried `structuredContent` too. MCP Inspector 2.17.0 validates
`structuredContent` against the tool's `outputSchema` **even when `isError` is true**, and rejected it
(`data must have required property 'work_item'`). Evidence before the fix:
[inspector-error-structured-BEFORE-FIX.json](evidence/captures/inspector-error-structured-BEFORE-FIX.json). Both servers were
changed, and a regression test now checks it.

The strict parser `devops_core.contracts.parse_tool_result` accepts `structuredContent`, or exactly one text block that parses as
a JSON **object** and validates against the schema. It rejects prose, malformed JSON, missing fields, wrong types, wrong
enum values, camelCase names (`observedAt`), arrays instead of objects, and text that disagrees with `structuredContent`.
It never turns natural language into a "structured" result.
```bash
cd src/dotnet-server && dotnet test --no-build                                 # xUnit (MTP runner, see global.json)
cd ../python-server && uv run pytest -q tests/test_contracts.py tests/test_canonical.py tests/test_approval_idempotency.py tests/test_cross_language.py
```
| Suite | What it proves | Actual |
|---|---|---|
| xUnit (20) | canonical vectors, approval/idempotency matrix incl. 8 concurrent duplicates, result shapes, contract schemas | [dotnet-test](evidence/captures/dotnet-test.json) |
| Python approval tests (17) | valid / missing / expired / changed payload / wrong identity / replayed approval / lost response / key reuse / concurrency / mid-transaction failure rollback / audit / CLI refuses non-TTY | [pytest-approval-idempotency](evidence/captures/pytest-approval-idempotency.json) |
| cross-language (9) | identical canonical health results from Python and C#; Python client → C# in auto/legacy/2026-07-28; C# input validation; the full C# → Python CLI → C# approval flow with equal hashes; read-only identity refused; concurrent creates from **two server processes** → one item; error shape | [pytest-cross-language](evidence/captures/pytest-cross-language.json) |

## Troubleshooting
| Symptom | Diagnosis | Resolution | Verify |
|---|---|---|---|
| `You must install .NET to run this application` when starting `bin/.../DevOpsMcp.Server` | the native apphost cannot find a Homebrew-installed runtime | use `dotnet run --project DevOpsMcp.Server` or `dotnet <path>/DevOpsMcp.Server.dll`, or set `DOTNET_ROOT` | server starts |
| `Testing with VSTest target is no longer supported` | .NET 10 SDK + xunit.v3 needs Microsoft.Testing.Platform | keep `"test": {"runner": "Microsoft.Testing.Platform"}` in `global.json` | `dotnet test` runs |
| `NU1004` / lock mismatch in `--locked-mode` | a package version changed | `dotnet restore --force-evaluate`, review, commit the lock files | locked restore passes |
| Inspector: `data must have required property ...` on an error | the error result carries `structuredContent` | return a JSON text block only on errors | Inspector shows the error |
| `FORBIDDEN: caller lacks the workitems.write permission` | default scopes are read-only (by design) | start with `DEVOPS_MCP_SCOPES="diagnostics.read workitems.read workitems.write"` | create succeeds with approval |
| `APPROVAL_INVALID: approval was issued for a different requester` | `--requester` differs from `DEVOPS_MCP_ACTOR` | approve for the actor the server runs as | create succeeds |

## Exercise
[`exercises/05/README.md`](../../exercises/05/README.md): contract-test the C# server from Python, including
cross-language hashing. Solution (tested): [`solutions/05/`](../../solutions/05/).

## Cleanup
Delete the sandbox database: `rm src/dotnet-server/devops.sqlite*` (PowerShell: `Remove-Item src\dotnet-server\devops.sqlite*`).
Nothing else persists. `bin/` and `obj/` are git-ignored.

## Official documentation
- C# SDK: https://github.com/modelcontextprotocol/csharp-sdk
- Microsoft.Data.Sqlite transactions: https://learn.microsoft.com/dotnet/standard/data/sqlite/transactions
- MCP specification (tools, structured content, output schema): https://modelcontextprotocol.io/specification/2026-07-28
