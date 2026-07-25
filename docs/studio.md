# Studio and Doctor

ToolDock Studio is a local control plane generated from the same registry as
CLI, REST, and MCP.

## Start it

```console
tooldock dev my_tools.py:dock
```

The default process binds to `127.0.0.1:8000` and serves:

| Path | Purpose |
| --- | --- |
| `/__tooldock__` | Studio browser interface |
| `/__tooldock__/manifest` | Cross-interface contract |
| `/__tooldock__/doctor` | Portability and safety report |
| `/__tooldock__/calls` | Privacy-safe recent execution metadata |
| `/tools/{tool-name}` | Generated REST endpoints |
| `/docs` | Swagger UI |
| `/openapi.json` | OpenAPI document |

Use `--host` and `--port` to change the bind address. Studio has no built-in
authentication and is designed for trusted local development. Do not expose it
to an untrusted network.

## Flight recorder

Every call through CLI, REST, MCP, or Studio receives a source label. The
in-memory recorder stores:

- a random call ID;
- public tool name;
- source and completion status;
- aware UTC start time;
- elapsed milliseconds;
- exception class for failed calls.

Arguments, returned values, and exception messages are never stored. Records
are bounded to 200 by default and disappear with the process. Use
`ToolDock(history_size=...)` to change the bound or `history_size=0` to disable
retention.

## Doctor

Doctor catches cross-interface problems before a client does:

```console
tooldock doctor my_tools.py:dock
tooldock doctor my_tools.py:dock --json
tooldock doctor my_tools.py:dock --strict
```

Strict mode exits 1 when any finding remains, making it suitable for CI.

The initial rule set reports:

- an empty registry;
- a missing docstring or explicit description;
- undeclared risk;
- undeclared idempotency or open-world behavior;
- a signature the generated Typer CLI cannot represent;

Doctor never executes registered functions.

## Manifest

The manifest is not source-code generation. It is a portable snapshot of every
tool contract: input/output schemas, async status, policy, and coordinates for
CLI, REST, and MCP.

```console
tooldock manifest my_tools.py:dock > tools.manifest.json
```

This makes the contract usable in CI, internal catalogs, documentation tools,
and future deployment automation without parsing Studio HTML or OpenAPI.
