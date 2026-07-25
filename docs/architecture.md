# Architecture

ToolDock is a contract compiler around ordinary Python functions. Function
semantics stay independent of CLI, HTTP, MCP, and Studio behavior.

```text
@dock.tool(policy)
        │
        ▼
signature inspection ──> frozen ToolSpec ──> ToolRegistry
                               │
                               ▼
                   Pydantic schema + validators
                               │
             ┌─────────────────┼──────────────────┐
             ▼                 ▼                  ▼
          execute()         manifest           doctor
             │                 │                  │
       CLI / REST / MCP     Studio + code      CI findings
```

## Core contract

`ToolDock` is the public facade. It owns a `ToolRegistry` and a bounded
`ExecutionHistory`.

`ToolSpec`, `ParameterSpec`, and `ToolPolicy` are frozen dataclasses. Together
they describe callable identity, inputs, output, scheduling, documentation, and
declared safety without referring to any transport.

Registration is explicit and returns the original function. The configurable
decorator only replaces metadata on the immutable inspected spec:

```python
@dock.tool(name="public-name", risk="read", idempotent=True)
def internal_name(value: int) -> int:
    return value
```

## Schema and execution

The schema engine dynamically creates Pydantic input models. Compiled input
models, MCP output-envelope models, and output `TypeAdapter` objects are cached
in `WeakKeyDictionary` instances protected by an `RLock`. Weak keys avoid
retaining temporary functions; the lock protects concurrent server access.

Every call follows one pipeline:

1. Validate and coerce the untrusted input mapping.
2. Preserve typed Python values such as nested Pydantic models.
3. Invoke the sync or async function.
4. Strictly validate its returned value.
5. Let the active adapter serialize or display the validated result.

Validation and serialization are separate. User functions receive Python
objects, while transport boundaries receive JSON-compatible values.

## Adapter scheduling

The CLI owns a short-lived event loop for one invocation.

FastAPI runs ordinary `def` endpoints in its worker pool, while `async def`
endpoints remain on the server event loop.

The MCP adapter awaits async tools directly and offloads sync tools to a worker
thread. A blocking Python function therefore does not freeze unrelated protocol
traffic.

An execution-source `ContextVar` labels adapter calls as `cli`, `rest`, `mcp`,
or `studio` without adding a parameter to the public `execute()` method. The
label follows async tasks safely and preserves compatibility with subclasses.

## Control-plane modules

The manifest is the machine-readable join point. It combines input/output
schemas, policy, scheduling, and CLI/REST/MCP coordinates. Studio renders it;
automation can consume the same data through `tooldock manifest`.

Doctor inspects the manifest without running user code. Its findings cover
missing descriptions, undeclared risk, signatures Typer cannot represent, and
policy combinations that deserve review.

Studio adds control-plane routes to the generated FastAPI app. Its invocation
route re-enters `dock.execute()`, so the visual runner cannot bypass the shared
validator or error boundary.

The flight recorder stores only call ID, tool name, source, status, UTC start,
duration, and exception class. Arguments, outputs, and exception messages are
deliberately absent. Storage is in-memory, bounded, and thread-safe.

## Startup snapshots

CLI, REST, MCP, manifests, and Studio inspect the registry when built. Register
all functions first:

```python
dock = ToolDock()

@dock.tool(risk="read")
def first() -> str:
    """Return readiness."""
    return "ready"

app = build_studio(dock)
```

Late registration does not mutate a running command tree, route table, MCP
capability list, or browser manifest.

## Trust boundaries

Registration is an allowlist. ToolDock never scans a module and exposes every
callable automatically.

Policy fields are interoperable hints, not enforcement. Authentication,
authorization, rate limiting, confirmation, and business invariants remain
application responsibilities.

REST and MCP redact runtime and output-contract details because exceptions can
contain credentials, paths, private data, or returned secrets. The local CLI is
more verbose for its developer operator. Studio is intended for a trusted local
development machine and binds to `127.0.0.1` by default.
