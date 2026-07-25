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
from .doctor import DoctorFinding, DoctorReport, run_doctor
from .facade import ToolDock
from .history import ExecutionRecord
from .manifest import build_manifest
from .mcp import build_mcp, run_mcp, serve_mcp_stdio
from .specs import ParameterSpec, ToolPolicy, ToolSpec
from .studio import build_studio

__all__ = [
    "DoctorFinding",
    "DoctorReport",
    "ExecutionRecord",
    "ParameterSpec",
    "ToolDock",
    "ToolDockError",
    "ToolExecutionError",
    "ToolInputValidationError",
    "ToolOutputValidationError",
    "ToolPolicy",
    "ToolSpec",
    "__version__",
    "build_api",
    "build_cli",
    "build_mcp",
    "build_manifest",
    "build_studio",
    "run_doctor",
    "run_mcp",
    "serve_mcp_stdio",
]
