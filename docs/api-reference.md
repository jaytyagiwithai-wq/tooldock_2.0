# Public API

ToolDock's supported public surface is exported from `tooldock`. Modules below
that package may change between minor releases unless documented here.

## `ToolDock`

```python
ToolDock()
```

### `tool(func)`

Registers a typed function and returns the same function, allowing normal
direct calls after decoration.

### `list_tools()`

Returns an ordered tuple of `ToolSpec` objects representing the current
registry snapshot.

### `get_spec(name)`

Returns one registered `ToolSpec`. Unknown names raise `KeyError`.

### `input_schema(name)`

Returns the JSON Schema generated for one tool's arguments.

### `await execute(name, raw_input)`

Validates a raw mapping, calls the registered sync or async function, validates
its result, and returns the validated Python value.

## Adapter builders

```python
build_cli(dock) -> typer.Typer
```

Builds a command group from the current registry.

```python
build_api(
    dock,
    *,
    title="ToolDock API",
    version=tooldock.__version__,
    prefix="/tools",
) -> fastapi.FastAPI
```

Builds a FastAPI application with one POST endpoint per tool.

```python
build_mcp(
    dock,
    *,
    name="ToolDock",
    version=tooldock.__version__,
    instructions=None,
) -> mcp.server.lowlevel.Server
```

Builds a low-level MCP server with `tools/list` and `tools/call` handlers.

```python
run_mcp(server) -> None
```

Runs an MCP server over stdio until its client disconnects.

```python
await serve_mcp_stdio(server) -> None
```

Async equivalent of `run_mcp` for applications that already manage an event
loop.

## Domain errors

- `ToolInputValidationError`: caller input broke the declared contract.
- `ToolOutputValidationError`: function output broke its return annotation.
- `ToolExecutionError`: the function raised an exception.

All inherit from `ToolDockError`. Validation errors expose the original
Pydantic `ValidationError`; execution errors retain the original exception for
protected logging.
