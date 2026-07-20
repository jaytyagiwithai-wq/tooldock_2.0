# Architecture

ToolDock keeps function semantics separate from transport behavior. Each
adapter reads the same immutable metadata and enters the same validation and
execution boundary.

```text
@dock.tool
    -> inspect function signature and resolved type hints
    -> frozen ToolSpec stored in ToolRegistry
    -> cached Pydantic input model and output adapter
    -> CLI, REST, or MCP adapter
    -> validated Python call
```

## Core objects

`ToolDock` is the public facade. It owns a `ToolRegistry` and delegates
inspection, schema generation, and execution to focused internal modules.

`ToolSpec` and `ParameterSpec` are frozen dataclasses. They form the
transport-neutral contract used by every adapter. Freezing them matters because
the schema caches are keyed by function identity and assume metadata does not
change after registration.

The schema engine creates Pydantic models dynamically. Compiled input models,
MCP output-envelope models, and output `TypeAdapter` instances are cached in
`WeakKeyDictionary` objects protected by an `RLock`. Weak keys avoid retaining
temporary functions forever; the lock protects server-side concurrent access.

## Execution pipeline

Every public call follows the same order:

1. Validate and coerce the input mapping.
2. Preserve validated Python objects such as nested Pydantic models.
3. Invoke the sync or async function.
4. Strictly validate its return value.
5. Let the active adapter serialize or display the result.

Validation and serialization are intentionally separate. Function parameters
receive Python objects, while transport boundaries receive JSON-compatible
values.

## Adapter scheduling

The CLI owns a short-lived event loop for a command invocation.

FastAPI runs ordinary synchronous endpoints in its worker pool, while async
endpoints remain on the server event loop.

The MCP adapter awaits async tools directly and offloads synchronous tools to a
worker thread. A blocking Python function therefore does not freeze protocol
traffic for unrelated MCP requests.

## Startup snapshots

`build_cli`, `build_api`, and `build_mcp` inspect the registry once. Register all
functions before constructing an adapter:

```python
dock = ToolDock()

@dock.tool
def first() -> str:
    return "ready"

app = build_api(dock)
```

Late registration does not mutate a running command tree, route table, or MCP
capability list. Dynamic plugins require a separate lifecycle and are outside
the 1.0 contract.

## Trust boundaries

Registration is an allowlist. ToolDock never scans a module and exposes every
callable automatically.

Inputs remain untrusted even when a client claims to have validated them. REST
and MCP hide runtime and output-contract details because exceptions can contain
credentials, paths, or private data. Local CLI output is more detailed because
the operator is the developer running the process.
