"""Internal metadata specifications shared by ToolDock adapters."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ParameterSpec:
    """Structured metadata describing one function parameter."""

    name: str
    annotation: Any
    default: Any
    required: bool
    kind: str


@dataclass(frozen=True)
class ToolSpec:
    """Transport-independent metadata describing one registered tool."""

    name: str
    description: str
    function: Callable[..., Any]
    parameters: tuple[ParameterSpec, ...]
    return_annotation: Any
    is_async: bool
