# MCP integration

ToolDock exposes registered functions as MCP tools over stdio. It implements
the tools capability; resources and prompts are separate MCP primitives and are
not synthesized from functions.

## Launch from an MCP client

Install ToolDock and point the client at the installed launcher:

```json
{
  "mcpServers": {
    "warehouse-tools": {
      "command": "tooldock",
      "args": [
        "mcp",
        "C:\\absolute\\path\\to\\tools.py:dock"
      ]
    }
  }
}
```

The process waits silently for its MCP client. It is not an interactive prompt.
Client configuration locations vary by host; restart the host after changing
its configuration.

You can also construct and run a server in Python with `build_mcp()` and
`run_mcp()`.

## Discovery and execution

`tools/list` exposes each public name, description, input JSON Schema,
object-shaped output schema, and declared safety hints.

ToolDock maps policies to standard MCP annotations:

| ToolDock policy | MCP annotation |
| --- | --- |
| `risk="read"` | `readOnlyHint: true`, `destructiveHint: false` |
| `risk="write"` | `readOnlyHint: false`, `destructiveHint: false` |
| `risk="destructive"` | `readOnlyHint: false`, `destructiveHint: true` |
| `idempotent=...` | `idempotentHint` |
| `open_world=...` | `openWorldHint` |

These annotations help clients plan and confirm actions, but the MCP
specification treats them as hints. Never use them as authorization.

`tools/call` sends arguments through `dock.execute()`. ToolDock remains the
authoritative runtime validator rather than applying a second JSON Schema pass
with different coercion behavior.

MCP structured output always uses one envelope:

```json
{
  "result": "the validated return value"
}
```

This supports Python functions returning scalars, lists, dictionaries, models,
or `None` while satisfying MCP's object-shaped structured-content contract.

## Debugging

Run ToolDock Doctor before connecting a client:

```console
tooldock doctor C:\absolute\path\to\tools.py:dock --strict
```

Use the MCP Inspector for discovery and live calls:

```console
npx -y @modelcontextprotocol/inspector \
  tooldock mcp C:\absolute\path\to\tools.py:dock
```

## Stdio rule

Stdout belongs to JSON-RPC framing. Debug `print()` calls on stdout can corrupt
the connection. Use Python logging or `print(..., file=sys.stderr)`.

Local stdio servers run with the user's operating-system permissions. Treat
paths, URLs, commands, credentials, and tool arguments as untrusted.

## Remote MCP

ToolDock's built-in MCP transport is local stdio. Remote MCP needs an explicit
authentication, authorization, TLS, origin, session, and multi-user isolation
design. Version 2.0 does not invent insecure remote defaults.
