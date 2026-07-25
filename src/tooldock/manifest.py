"""Generate a cross-interface manifest from one ToolDock registry."""

from typing import Any

from ._version import __version__
from .api import _normalized_prefix
from .cli import build_command_callback, validate_cli_callback
from .facade import ToolDock
from .schema import build_output_schema
from .specs import ToolSpec


def _cli_compatibility(dock: ToolDock, spec: ToolSpec) -> tuple[bool, str | None]:
    try:
        validate_cli_callback(spec, build_command_callback(dock, spec))
    except TypeError as error:
        return False, str(error)
    return True, None


def tool_manifest(
    dock: ToolDock,
    spec: ToolSpec,
    *,
    api_prefix: str = "/tools",
) -> dict[str, Any]:
    """Describe one tool across every generated interface."""
    cli_compatible, cli_reason = _cli_compatibility(dock, spec)
    command_name = spec.name.replace("_", "-")
    return {
        "name": spec.name,
        "description": spec.description,
        "async": spec.is_async,
        "input_schema": dock.input_schema(spec.name),
        "output_schema": build_output_schema(spec),
        "policy": spec.policy.to_dict(),
        "interfaces": {
            "cli": {
                "compatible": cli_compatible,
                "command": command_name,
                "reason": cli_reason,
            },
            "rest": {
                "compatible": True,
                "method": "POST",
                "path": f"{_normalized_prefix(api_prefix)}/{command_name}",
            },
            "mcp": {"compatible": True, "name": spec.name},
        },
    }


def build_manifest(
    dock: ToolDock,
    *,
    title: str = "ToolDock",
    api_prefix: str = "/tools",
) -> dict[str, Any]:
    """Return the portable contract consumed by Studio and automation."""
    return {
        "title": title,
        "version": __version__,
        "tool_count": len(dock.list_tools()),
        "tools": [
            tool_manifest(dock, spec, api_prefix=api_prefix)
            for spec in dock.list_tools()
        ],
    }
