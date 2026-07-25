"""Store the Python functions that ToolDock is allowed to expose."""

import inspect
import re
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from .inspector import inspect_function
from .specs import ToolPolicy, ToolSpec


_SUPPORTED_PARAMETER_KINDS = frozenset(
    {
        "POSITIONAL_OR_KEYWORD",
        "KEYWORD_ONLY",
    }
)
_PUBLIC_NAME = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def validate_tool_spec(spec: ToolSpec) -> None:
    """Reject metadata that ToolDock cannot safely expose through adapters."""
    for parameter in spec.parameters:
        if parameter.annotation is inspect.Parameter.empty:
            raise TypeError(
                f"Tool '{spec.name}' parameter '{parameter.name}' is missing an annotation"
            )

    if spec.return_annotation is inspect.Signature.empty:
        raise TypeError(f"Tool '{spec.name}' is missing a return annotation")

    for parameter in spec.parameters:
        if parameter.kind not in _SUPPORTED_PARAMETER_KINDS:
            raise TypeError(
                f"Tool '{spec.name}' parameter '{parameter.name}' has kind '{parameter.kind}', which is not supported"
            )


class ToolRegistry:
    """Own the set of functions registered as ToolDock tools."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(
        self,
        func: Callable[..., Any],
        *,
        name: str | None = None,
        description: str | None = None,
        policy: ToolPolicy | None = None,
    ) -> Callable[..., Any]:
        """Inspect and register a function, then return that same function."""
        spec = inspect_function(func)
        public_name = name or spec.name
        if not _PUBLIC_NAME.fullmatch(public_name):
            raise ValueError(
                "Tool names must contain only letters, numbers, underscores, or hyphens"
            )
        spec = replace(
            spec,
            name=public_name,
            description=spec.description
            if description is None
            else description.strip(),
            policy=policy or ToolPolicy(),
        )
        validate_tool_spec(spec)

        if spec.name in self._tools:
            raise ValueError(f"Tool '{spec.name}' is already registered")

        self._tools[spec.name] = spec
        return func

    def get(self, name: str) -> ToolSpec:
        """Return registered metadata by its public tool name."""
        return self._tools[name]

    def all(self) -> tuple[ToolSpec, ...]:
        """Return an ordered snapshot of every registered tool."""
        return tuple(self._tools.values())
