"""Internal metadata specifications shared by ToolDock adapters."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal


RiskLevel = Literal["unknown", "read", "write", "destructive"]


@dataclass(frozen=True)
class ToolPolicy:
    """Cross-interface safety and discovery metadata for one tool."""

    risk: RiskLevel = "unknown"
    idempotent: bool | None = None
    open_world: bool | None = None
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.risk not in {"unknown", "read", "write", "destructive"}:
            raise ValueError(f"Unsupported tool risk level: {self.risk!r}")
        if any(not tag.strip() for tag in self.tags):
            raise ValueError("Tool policy tags cannot be empty")

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-compatible policy metadata."""
        return {
            "risk": self.risk,
            "idempotent": self.idempotent,
            "open_world": self.open_world,
            "tags": list(self.tags),
        }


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
    policy: ToolPolicy = ToolPolicy()
