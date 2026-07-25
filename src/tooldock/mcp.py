"""Expose registered ToolDock functions through the Model Context Protocol."""

import json
import logging
from typing import Any

import anyio
import mcp.types as mcp_types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from ._version import __version__
from .errors import (
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from .facade import ToolDock
from .history import execution_source
from .schema import build_output_schema, serialize_output
from .specs import ToolSpec


logger = logging.getLogger(__name__)


def _tool_definition(dock: ToolDock, spec: ToolSpec) -> mcp_types.Tool:
    """Translate transport-neutral metadata into an MCP tool definition."""
    return mcp_types.Tool(
        name=spec.name,
        description=spec.description or None,
        inputSchema=dock.input_schema(spec.name),
        outputSchema=build_output_schema(spec),
        annotations=_mcp_annotations(spec),
    )


def _mcp_annotations(spec: ToolSpec) -> mcp_types.ToolAnnotations | None:
    """Translate declared policy into standard MCP safety hints."""
    policy = spec.policy
    if (
        policy.risk == "unknown"
        and policy.idempotent is None
        and policy.open_world is None
    ):
        return None

    read_only = {
        "unknown": None,
        "read": True,
        "write": False,
        "destructive": False,
    }[policy.risk]
    destructive = {
        "unknown": None,
        "read": False,
        "write": False,
        "destructive": True,
    }[policy.risk]
    return mcp_types.ToolAnnotations(
        readOnlyHint=read_only,
        destructiveHint=destructive,
        idempotentHint=policy.idempotent,
        openWorldHint=policy.open_world,
    )


def _text_content(json_value: Any) -> list[mcp_types.TextContent]:
    """Build the model-readable representation of a validated result."""
    if json_value is None:
        return []
    if isinstance(json_value, str):
        text = json_value
    else:
        text = json.dumps(json_value, ensure_ascii=False, indent=2)
    return [mcp_types.TextContent(type="text", text=text)]


def _error_result(message: str) -> mcp_types.CallToolResult:
    """Return a safe failure that an MCP client can inspect and correct."""
    return mcp_types.CallToolResult(
        content=[mcp_types.TextContent(type="text", text=message)],
        isError=True,
    )


def _input_error_message(error: ToolInputValidationError) -> str:
    """Render field errors without echoing untrusted input values."""
    details: list[str] = []
    for detail in error.validation_error.errors(
        include_url=False,
        include_input=False,
    ):
        location = ".".join(str(part) for part in detail["loc"]) or "input"
        details.append(f"- {location}: {detail['msg']}")
    return "\n".join([f"Invalid input for tool '{error.tool_name}'", *details])


async def _execute_mcp_tool(
    dock: ToolDock,
    spec: ToolSpec,
    arguments: dict[str, Any],
) -> Any:
    """Execute without letting synchronous tools block MCP's event loop."""
    if spec.is_async:
        with execution_source("mcp"):
            return await dock.execute(spec.name, arguments)

    return await anyio.to_thread.run_sync(
        lambda: anyio.run(_execute_sync_via_dock, dock, spec.name, arguments)
    )


async def _execute_sync_via_dock(
    dock: ToolDock,
    tool_name: str,
    arguments: dict[str, Any],
) -> Any:
    with execution_source("mcp"):
        return await dock.execute(tool_name, arguments)


def build_mcp(
    dock: ToolDock,
    *,
    name: str = "ToolDock",
    version: str = __version__,
    instructions: str | None = None,
) -> Server[Any]:
    """Build an MCP server from a snapshot of currently registered tools."""
    server: Server[Any] = Server(
        name=name,
        version=version,
        instructions=instructions,
    )
    specs = {spec.name: spec for spec in dock.list_tools()}
    definitions = [_tool_definition(dock, spec) for spec in specs.values()]

    @server.list_tools()
    async def list_tools() -> list[mcp_types.Tool]:
        return list(definitions)

    # ToolDock is the authoritative runtime validator. Disabling the SDK's
    # duplicate JSON Schema pass preserves Pydantic coercion consistently across
    # CLI, REST, and MCP while clients still receive the discovery schema.
    @server.call_tool(validate_input=False)
    async def call_tool(
        tool_name: str,
        arguments: dict[str, Any],
    ) -> tuple[list[mcp_types.TextContent], dict[str, Any]] | mcp_types.CallToolResult:
        spec = specs.get(tool_name)
        if spec is None:
            return _error_result(f"Unknown tool '{tool_name}'")

        try:
            output = await _execute_mcp_tool(dock, spec, arguments)
        except ToolInputValidationError as error:
            return _error_result(_input_error_message(error))
        except ToolOutputValidationError:
            return _error_result(f"Tool '{tool_name}' produced invalid output")
        except ToolExecutionError:
            return _error_result(f"Tool '{tool_name}' execution failed")
        except Exception:
            logger.exception(
                "Unexpected failure while executing MCP tool %s", tool_name
            )
            return _error_result(f"Tool '{tool_name}' execution failed")

        try:
            json_value = serialize_output(spec, output)
            content = _text_content(json_value)
        except Exception:
            logger.exception("Failed to serialize MCP tool output for %s", tool_name)
            return _error_result(f"Tool '{tool_name}' produced invalid output")

        return content, {"result": json_value}

    return server


async def serve_mcp_stdio(server: Server[Any]) -> None:
    """Serve MCP JSON-RPC over stdin/stdout until the client disconnects."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def run_mcp(server: Server[Any]) -> None:
    """Blocking entry point for launching a local stdio MCP server."""
    anyio.run(serve_mcp_stdio, server)
