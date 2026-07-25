"""Public developer-facing API for ToolDock."""

import asyncio
import time
from collections.abc import Callable
from typing import Any, overload
from uuid import uuid4

from .executor import execute_tool
from .history import (
    ExecutionHistory,
    ExecutionRecord,
    current_execution_source,
    utc_now,
)
from .registry import ToolRegistry
from .schema import build_input_schema
from .specs import RiskLevel, ToolPolicy, ToolSpec


class ToolDock:
    """Expose ToolDock's subsystems through one small public object."""

    def __init__(self, *, history_size: int = 200) -> None:
        # Composition: ToolDock owns a registry instead of inheriting from it.
        self._registry = ToolRegistry()
        self._history = ExecutionHistory(history_size)

    @overload
    def tool(self, func: Callable[..., Any], /) -> Callable[..., Any]: ...

    @overload
    def tool(
        self,
        func: None = None,
        /,
        *,
        name: str | None = None,
        description: str | None = None,
        risk: RiskLevel = "unknown",
        idempotent: bool | None = None,
        open_world: bool | None = None,
        tags: tuple[str, ...] = (),
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]: ...

    def tool(
        self,
        func: Callable[..., Any] | None = None,
        /,
        *,
        name: str | None = None,
        description: str | None = None,
        risk: RiskLevel = "unknown",
        idempotent: bool | None = None,
        open_world: bool | None = None,
        tags: tuple[str, ...] = (),
    ) -> Callable[..., Any]:
        """Register directly or return a configurable tool decorator."""
        policy = ToolPolicy(
            risk=risk,
            idempotent=idempotent,
            open_world=open_world,
            tags=tuple(dict.fromkeys(tag.strip() for tag in tags)),
        )

        def register(target: Callable[..., Any]) -> Callable[..., Any]:
            return self._registry.register(
                target,
                name=name,
                description=description,
                policy=policy,
            )

        return register(func) if func is not None else register

    def get_spec(self, name: str) -> ToolSpec:
        """Return the registered metadata for one public tool name."""
        return self._registry.get(name)

    def list_tools(self) -> tuple[ToolSpec, ...]:
        """Return an ordered snapshot of all registered tool specifications."""
        return self._registry.all()

    def input_schema(self, name: str) -> dict[str, Any]:
        """Return the JSON Schema for one registered tool's input."""
        return build_input_schema(self.get_spec(name))

    async def execute(
        self,
        name: str,
        raw_input: dict[str, Any],
    ) -> Any:
        """Execute one tool and record privacy-safe operational metadata."""
        source = current_execution_source()
        call_id = uuid4().hex
        started_at = utc_now()
        started = time.perf_counter()

        try:
            result = await execute_tool(self.get_spec(name), raw_input)
        except asyncio.CancelledError:
            self._record_call(
                call_id,
                name,
                source,
                "cancelled",
                started_at,
                started,
                "CancelledError",
            )
            raise
        except Exception as error:
            self._record_call(
                call_id,
                name,
                source,
                "error",
                started_at,
                started,
                type(error).__name__,
            )
            raise

        self._record_call(call_id, name, source, "success", started_at, started)
        return result

    def recent_calls(self, limit: int = 50) -> tuple[ExecutionRecord, ...]:
        """Return newest privacy-safe execution records first."""
        return self._history.recent(limit)

    def clear_history(self) -> None:
        """Clear the in-memory flight recorder."""
        self._history.clear()

    def _record_call(
        self,
        call_id: str,
        name: str,
        source: str,
        status: str,
        started_at: Any,
        started: float,
        error_type: str | None = None,
    ) -> None:
        self._history.add(
            ExecutionRecord(
                call_id=call_id,
                tool_name=name,
                source=source,
                status=status,
                started_at=started_at,
                duration_ms=(time.perf_counter() - started) * 1000,
                error_type=error_type,
            )
        )
