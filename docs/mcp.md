# MCP integration

ToolDock 1.0 exposes registered functions as MCP tools over stdio. It implements
the server-side tools capability only; resources and prompts are separate MCP
primitives and are not synthesized from functions.

## Run the example

From the repository root:

```console
uv run python -m examples.mcp_server
```

The process waits for an MCP client. It should not print a prompt.

## Client configuration

Use an absolute project path. A typical stdio configuration is:

```json
{
  "mcpServers": {
    "tooldock-shipping": {
      "command": "uv",
      "args": [
        "--directory",
        "C:\\absolute\\path\\to\\tooldock_1.0",
        "run",
        "python",
        "-m",
        "examples.mcp_server"
      ]
    }
  }
}
```

Client configuration locations vary by host. Restart the host after changing
its MCP configuration.

## Protocol behavior

`tools/list` exposes each function's name, docstring, input JSON Schema, and an
object-shaped output schema.

`tools/call` sends arguments through `dock.execute()`. ToolDock remains the
authoritative runtime validator rather than applying a second JSON Schema
validator with different coercion rules.

MCP structured output always uses one envelope:

```json
{
  "result": "the validated return value"
}
```

This accommodates Python functions returning scalars, lists, dictionaries,
models, or `None` while satisfying MCP's object-shaped structured-content
contract.

## Debugging

Use the MCP Inspector to discover and invoke the server:

```console
npx -y @modelcontextprotocol/inspector \
  uv --directory C:\absolute\path\to\tooldock_1.0 \
  run python -m examples.mcp_server
```

## Stdio logging rule

Stdout belongs to JSON-RPC framing. Any debug `print()` sent to stdout can
corrupt the connection. Server code and registered tools should use Python
logging or `print(..., file=sys.stderr)`.

Local stdio servers run with the user's operating-system permissions. Treat
paths, URLs, commands, and credentials in tool arguments as untrusted data.

## Remote MCP

Streamable HTTP is not included in the 1.0 adapter. A remote server requires an
explicit authentication, authorization, TLS, origin, session, and multi-user
isolation design. A host application can add that transport after establishing
those policies rather than inheriting unsafe defaults from the library.
