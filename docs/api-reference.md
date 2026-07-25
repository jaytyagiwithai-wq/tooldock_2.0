# Public API

The names below are exported from `tooldock` and follow semantic versioning.
Undocumented package internals may change between minor releases.

## `ToolDock`

```python
ToolDock(*, history_size: int = 200)
```

Owns one function registry and a bounded in-memory execution history. Set
`history_size=0` to disable retained records.

### `tool`

Both decorator forms return the original function:

```python
@dock.tool
def simple(value: int) -> int: ...

@dock.tool(
    name="public-name",
    description="Explicit description.",
    risk="read",                 # unknown | read | write | destructive
    idempotent=True,
    open_world=False,
    tags=("group",),
)
def configured(value: int) -> int: ...
```

The default policy deliberately uses `risk="unknown"`; Doctor keeps reporting
it until the developer makes an explicit decision.

### Registry and schema methods

- `list_tools()` returns an ordered tuple of `ToolSpec` objects.
- `get_spec(name)` returns one `ToolSpec`; unknown names raise `KeyError`.
- `input_schema(name)` returns JSON Schema for one tool's arguments.

### Execution and history

```python
result = await dock.execute(name, raw_input)
records = dock.recent_calls(limit=50)
dock.clear_history()
```

`execute` validates inputs, invokes sync or async user code, strictly validates
the result, and returns a typed Python value.

An `ExecutionRecord` includes only `call_id`, `tool_name`, `source`, `status`,
`started_at`, `duration_ms`, and `error_type`. It never contains inputs,
outputs, or exception messages.

## Builders

```python
build_cli(dock) -> typer.Typer
```

Builds one command group from the current registry.

```python
build_api(
    dock,
    *,
    title="ToolDock API",
    version=tooldock.__version__,
    prefix="/tools",
) -> fastapi.FastAPI
```

Builds a FastAPI app with one POST endpoint per tool.

```python
build_mcp(
    dock,
    *,
    name="ToolDock",
    version=tooldock.__version__,
    instructions=None,
) -> mcp.server.lowlevel.Server
```

Builds an MCP server with `tools/list` and `tools/call`.

```python
build_studio(
    dock,
    *,
    title="ToolDock",
    api_prefix="/tools",
    studio_prefix="/__tooldock__",
    project_ref=None,
) -> fastapi.FastAPI
```

Builds the REST API and adds local Studio, manifest, Doctor, call-history, and
invocation routes.

```python
build_manifest(dock, *, title="ToolDock", api_prefix="/tools") -> dict
```

Returns the complete JSON-compatible cross-interface contract.

```python
run_doctor(dock) -> DoctorReport
```

Analyzes the contract without executing user functions.

`run_mcp(server)` starts blocking stdio service.
`await serve_mcp_stdio(server)` is its async equivalent.

## Domain errors

- `ToolInputValidationError`: caller input broke the declared contract.
- `ToolOutputValidationError`: function output broke its return annotation.
- `ToolExecutionError`: user code raised an exception.

All inherit from `ToolDockError`. Validation errors retain the original
Pydantic `ValidationError`; execution errors retain the original exception for
protected application logging.

## Installed launcher

The `tooldock` command accepts `module:attribute` and
`path/to/file.py:attribute` registry references:

```text
tooldock dev
tooldock doctor
tooldock manifest
tooldock call
tooldock api
tooldock mcp
```

Run `tooldock COMMAND --help` for arguments and defaults.
