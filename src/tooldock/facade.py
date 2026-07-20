"""Public developer-facing API for ToolDock."""

from collections.abc import Callable
from typing import Any

from .executor import execute_tool
from .registry import ToolRegistry
from .schema import build_input_schema
from .specs import ToolSpec


class ToolDock:
    """Expose ToolDock's subsystems through one small public object."""

    def __init__(self) -> None:
        # Composition: ToolDock owns a registry instead of inheriting from it.
        self._registry = ToolRegistry()

    def tool(self, func: Callable[..., Any]) -> Callable[..., Any]:
        """Register a function as a tool and preserve the original function."""
        return self._registry.register(func)

    def get_spec(self, name: str) -> ToolSpec:
        """Return the registered metadata for one public tool name."""
        return self._registry.get(name)

    def list_tools(self) -> tuple[ToolSpec, ...]:
        """Return an ordered snapshot of all registered tool specifications."""
        return self._registry.all()

    def input_schema(self, name: str) -> dict[str, Any]:
        """Return the JSON Schema for one registered tool's input."""
        return build_input_schema(self.get_spec(name))

    async def execute(self, name: str, raw_input: dict[str, Any]) -> Any:
        """Validate input and execute one registered tool by name."""
        return await execute_tool(self.get_spec(name), raw_input)
