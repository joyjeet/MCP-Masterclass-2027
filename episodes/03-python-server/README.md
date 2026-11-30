# Episode 3: Build Your First MCP Server with Python

> Part 1 (local, no Azure) · Difficulty: beginner–intermediate · 22 min video, 60–90 min hands-on
> Starting tag: `ep03-start` · Solution tag: `ep03-end` · Video: link added when the video is public

## Learning objectives
1. Create a Python MCP project with **pinned, locked** dependencies.
2. Build a two-tool server (an offline weather warm-up) with the official Python SDK (`mcp` 2.3.0, `MCPServer`).
3. Introduce the course capstone (a DevOps assistant for the **fictional** Contoso Orders platform) and its synthetic data.
4. Put business logic in a reusable package (`devops_core`) that knows nothing about MCP.
5. Implement `get_application_health` and `get_error_summary` against the shared tool contract.
6. Validate arguments twice: in the published schema **and** in your own code.
7. Log to **stderr** only, and prove stdout carries nothing but protocol messages.
8. Test it with Inspector, the SDK client and pytest (unit + integration).

## Prerequisites
Episode 2 setup (Node 24 + Inspector), Python **3.13**, [uv](https://docs.astral.sh/uv/) **0.13.x** (tested 0.13.10), Git. No Azure, no keys.

```bash
git checkout ep03-start
```

## Step 1: create the project and pin dependencies
```bash
mkdir -p src/python-server && cd src/python-server
echo 3.13 > .python-version
```
Create `pyproject.toml` (complete file: [`src/python-server/pyproject.toml`](../../src/python-server/pyproject.toml) at `ep03-end`):
```toml
[project]
name = "mcp-course-server"
requires-python = ">=3.13,<3.14"
dependencies = ["mcp==2.3.0", "jsonschema==4.26.0"]

[dependency-groups]
dev = ["pytest==9.*", "anyio"]
```
```bash
uv sync            # creates .venv and writes uv.lock (commit uv.lock)
uv sync --locked   # what learners and CI run: fails if the lock is out of date
```
Windows PowerShell (not run): same `uv` commands; activate with `.venv\Scripts\Activate.ps1` if you need a shell.
Actual: [`uv-sync-locked.json`](evidence/captures/uv-sync-locked.json), [`python-version.json`](evidence/captures/python-version.json).

## Step 2: warm-up, an offline weather server
The official MCP "build a server" tutorial builds a weather server with two tools that call a public forecast API.
We keep the **shape** (alerts by state, forecast by coordinates) but read invented fixtures from
`sample-data/weather/fixtures.json`, so the server is deterministic and works offline.

File [`weather_server/server.py`](../../src/python-server/weather_server/server.py), the core of it:
```python
mcp = MCPServer(name="offline-weather", version="0.3.0",
                instructions="Offline demo data only. Values are invented and are not real forecasts.")

@mcp.tool()
def get_alerts(state: Annotated[str, Field(pattern=r"^[A-Z]{2}$", description="Two-letter US state code, e.g. WA")]) -> str:
    """Active weather alerts for a US state (offline demo fixtures)."""
    ...
```
Why it matters: the function signature **is** the contract. The SDK turns the type hints and `Field(...)` constraints into
the `inputSchema` a host shows the model, and validates every call against it.

Run it through Inspector:
```bash
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m weather_server.server --method tools/list
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m weather_server.server --method tools/call --tool-name get_alerts --tool-arg state=WA
```
Expected: two tools; WA returns a "Wind Advisory". Actual: [`weather-tools-list.json`](evidence/captures/weather-tools-list.json),
[`weather-get-alerts.json`](evidence/captures/weather-get-alerts.json).

## Step 3: meet the capstone and its synthetic data
**Contoso Orders is fictional.** The incident (Orders API unhealthy because its database connection pool is exhausted
while it waits on a slow payments dependency) is invented for teaching. It is not a Microsoft or customer incident.

| File | Content |
|---|---|
| `sample-data/telemetry/health.json` | health checks for `orders-api` (unhealthy), `payments-api` (degraded), `inventory-api` (healthy) |
| `sample-data/telemetry/errors.json` | 237 synthetic error events on a fixed fictional timeline (generated with a fixed random seed) |
| `contracts/tool-contracts.v1.json` | the shared tool contract: names, input and output schemas, error codes, permissions |

## Step 4: business logic in `devops_core` (no MCP inside)
| File | Purpose |
|---|---|
| [`devops_core/errors.py`](../../src/python-server/devops_core/errors.py) | `ToolFailure(code, message)` with the contract's stable codes (`INVALID_ARGUMENT`, `NOT_FOUND`, ...) |
| [`devops_core/data.py`](../../src/python-server/devops_core/data.py) | finds `sample-data/` (override `DEVOPS_SAMPLE_DATA`) |
| [`devops_core/diagnostics.py`](../../src/python-server/devops_core/diagnostics.py) | `get_application_health`, `get_error_summary` |
| [`devops_core/contracts.py`](../../src/python-server/devops_core/contracts.py) | loads the contract; `validate_output` checks results against the output schemas |

Why a separate package: in Part 2 the **same** functions run inside Azure Functions. Hosts change; business logic and
its tests do not.

The validation inside `get_error_summary` repeats what the schema says (`5 <= window_minutes <= 1440`, and `True` is not
an integer). Why validate twice? The schema is advice to clients. Your code is the boundary. Not every SDK enforces every
schema keyword (Episode 5 shows a real example).

## Step 5: the MCP server
File [`devops_server/server.py`](../../src/python-server/devops_server/server.py). The pattern every tool follows:
```python
def _result(tool, fn, *args) -> CallToolResult:
    try:
        data = fn(*args)
        contracts.validate_output(tool, data)          # the server checks its own output against the contract
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(data, separators=(",", ":")))],
                              structured_content=data)
    except ToolFailure as e:                            # expected failure -> isError result, JSON text only
        return CallToolResult(content=[TextContent(type="text", text=json.dumps(e.to_dict()))], is_error=True)

@mcp.tool(title="Get application health", annotations=READ_ONLY)
def get_application_health(service: Annotated[Service, Field(description="Fictional service name")]) -> CallToolResult:
    """Current health checks for one fictional Contoso service (synthetic telemetry)."""
    return _result("get_application_health", diagnostics.get_application_health, service)
```
- `Service = Literal["orders-api", "payments-api", "inventory-api"]` becomes an `enum` in the input schema.
- `READ_ONLY` annotations tell hosts the tool changes nothing (`readOnlyHint`, `idempotentHint`).
- Successful results carry **`structuredContent` plus the same JSON as text**. Error results carry **only** the JSON text
  (Episode 5 explains why).
- The output schemas published on `tools/list` come from the contract file.

Logging: `main()` installs a stderr handler with a redaction filter (`mcp_course_logging.py`). **Never `print()` in a stdio
server**: stdout is the protocol channel.

## Step 6: test it
```bash
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server \
  --method tools/call --tool-name get_application_health --tool-arg service=orders-api
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server \
  --method tools/call --tool-name get_error_summary --tool-arg service=orders-api window_minutes=60
npx --prefix ../../scripts/inspector mcp-inspector --cli --format json uv run python -m devops_server.server \
  --method tools/call --tool-name get_error_summary --tool-arg service=billing-api
uv run pytest -q tests/test_diagnostics.py tests/test_server_integration.py
```
| Check | Expected | Actual |
|---|---|---|
| health for orders-api | `status: unhealthy`, 4 checks, `data_source: synthetic` | [devops-health.json](evidence/captures/devops-health.json) |
| errors, 60 min | top error `DB_POOL_TIMEOUT` | [devops-errors.json](evidence/captures/devops-errors.json) |
| unknown service | `isError: true` from schema validation (the SDK rejects it before your code runs) | [devops-bad-service.json](evidence/captures/devops-bad-service.json) |
| unit tests | all pass | [pytest-unit.json](evidence/captures/pytest-unit.json) |
| integration (real server process over stdio and local HTTP, all connect modes) | all pass | [pytest-integration.json](evidence/captures/pytest-integration.json) |
| stdout purity: raw JSON-RPC, every stdout line parses as JSON-RPC 2.0, logs on stderr | pass | [pytest-stdout-purity.json](evidence/captures/pytest-stdout-purity.json) |

The SDK client in the integration tests:
```python
async with Client(StdioServerParameters(command=sys.executable, args=["-m", "devops_server.server"])) as c:
    r = await c.call_tool("get_application_health", {"service": "orders-api"})
```

## Troubleshooting
| Symptom | Diagnosis | Resolution | Verify |
|---|---|---|---|
| Inspector: `Connection closed` | the server crashed at import, or wrote to stdout | run `uv run python -m devops_server.server` alone; read the traceback on stderr | Inspector lists tools |
| `JSONDecodeError` in the client | a `print()` in server code corrupts stdout | log with `logging` (stderr) | `pytest -k stdout` passes |
| `uv sync --locked` fails | `pyproject.toml` changed without re-locking | `uv lock`, commit `uv.lock` | `uv sync --locked` exit 0 |
| `FileNotFoundError ... sample-data` | started from an unexpected directory | run from `src/python-server` or set `DEVOPS_SAMPLE_DATA` | health call works |
| tool missing in a host | host caches the tool list | restart the server in the host | tool appears |

## Exercise
[`exercises/03/README.md`](../../exercises/03/README.md): add a structured `get_alert_count` tool and test it over a real
connection. Solution (tested): [`solutions/03/`](../../solutions/03/).

## Cleanup
Nothing runs in the background. `.venv/` is git-ignored.

## Official documentation
- Build an MCP server (official tutorial): https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server
- Python SDK: https://github.com/modelcontextprotocol/python-sdk
- Tools in the specification: https://modelcontextprotocol.io/specification/2026-07-28
