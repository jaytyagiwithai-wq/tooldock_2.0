"""Turn typed Python functions into CLI, REST, and MCP tools."""

from ._version import __version__
from .api import build_api
from .cli import build_cli
from .errors import (
    ToolDockError,
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from .facade import ToolDock
from .mcp import build_mcp, run_mcp, serve_mcp_stdio
from .specs import ParameterSpec, ToolSpec

__all__ = [
    "ParameterSpec",
    "ToolDock",
    "ToolDockError",
    "ToolExecutionError",
    "ToolInputValidationError",
    "ToolOutputValidationError",
    "ToolSpec",
    "__version__",
    "build_api",
    "build_cli",
    "build_mcp",
    "run_mcp",
    "serve_mcp_stdio",
]
