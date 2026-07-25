"""Privacy-safe execution history shared by every ToolDock interface."""

from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock


_execution_source: ContextVar[str] = ContextVar(
    "tooldock_execution_source",
    default="core",
)


def current_execution_source() -> str:
    """Return the adapter responsible for the current execution."""
    return _execution_source.get()


@contextmanager
def execution_source(source: str) -> Iterator[None]:
    """Temporarily label executions without changing ToolDock's public API."""
    if not source.strip():
        raise ValueError("Execution source cannot be empty")

    token = _execution_source.set(source)
    try:
        yield
    finally:
        _execution_source.reset(token)


@dataclass(frozen=True)
class ExecutionRecord:
    """Metadata about one execution without storing inputs or outputs."""

    call_id: str
    tool_name: str
    source: str
    status: str
    started_at: datetime
    duration_ms: float
    error_type: str | None = None

    def to_dict(self) -> dict[str, str | float | None]:
        """Return a JSON-compatible record for Studio and logging adapters."""
        return {
            "call_id": self.call_id,
            "tool_name": self.tool_name,
            "source": self.source,
            "status": self.status,
            "started_at": self.started_at.isoformat(),
            "duration_ms": round(self.duration_ms, 3),
            "error_type": self.error_type,
        }


class ExecutionHistory:
    """Bounded, thread-safe in-memory storage for execution metadata."""

    def __init__(self, max_records: int = 200) -> None:
        if max_records < 0:
            raise ValueError("History size cannot be negative")
        self._records: deque[ExecutionRecord] = deque(maxlen=max_records)
        self._lock = RLock()

    def add(self, record: ExecutionRecord) -> None:
        """Store one record when history is enabled."""
        with self._lock:
            self._records.append(record)

    def recent(self, limit: int = 50) -> tuple[ExecutionRecord, ...]:
        """Return newest records first without exposing mutable storage."""
        if limit < 0:
            raise ValueError("History limit cannot be negative")
        with self._lock:
            records = list(self._records)
        return tuple(reversed(records[-limit:])) if limit else ()

    def clear(self) -> None:
        """Remove all in-memory records."""
        with self._lock:
            self._records.clear()


def utc_now() -> datetime:
    """Return an aware UTC timestamp."""
    return datetime.now(timezone.utc)
