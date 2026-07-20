import asyncio

import pytest

from tooldock.errors import (
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from tooldock.executor import execute_tool
from tooldock.inspector import inspect_function


def calculate_total(price: float, quantity: int = 1) -> float:
    """Calculate a total price."""
    return price * quantity


def test_executes_sync_function_with_validated_input() -> None:
    spec = inspect_function(calculate_total)

    result = asyncio.run(execute_tool(spec, {"price": "12.5", "quantity": "2"}))

    assert result == 25.0


def test_invalid_input_prevents_function_execution() -> None:
    calls: list[int] = []

    def charge_card(amount: int) -> str:
        calls.append(amount)
        return "charged"

    spec = inspect_function(charge_card)

    with pytest.raises(ToolInputValidationError) as exc_info:
        asyncio.run(execute_tool(spec, {"amount": "not-money"}))

    assert exc_info.value.tool_name == "charge_card"
    assert exc_info.value.validation_error.errors()[0]["loc"] == ("amount",)
    assert calls == []


async def fetch_status(item_id: int) -> dict[str, int | str]:
    """Fetch one item status asynchronously."""
    await asyncio.sleep(0)
    return {"item_id": item_id, "status": "ready"}


def test_executes_async_function_with_validated_input() -> None:
    spec = inspect_function(fetch_status)

    result = asyncio.run(execute_tool(spec, {"item_id": "42"}))

    assert result == {"item_id": 42, "status": "ready"}


def test_executor_rejects_result_that_breaks_return_annotation() -> None:
    def broken_count() -> int:
        return "42"  # type: ignore[return-value]

    spec = inspect_function(broken_count)

    with pytest.raises(ToolOutputValidationError) as exc_info:
        asyncio.run(execute_tool(spec, {}))

    assert exc_info.value.tool_name == "broken_count"


def test_executor_wraps_function_runtime_errors() -> None:
    def explode() -> str:
        raise RuntimeError("boom")

    spec = inspect_function(explode)

    with pytest.raises(ToolExecutionError) as exc_info:
        asyncio.run(execute_tool(spec, {}))

    assert exc_info.value.tool_name == "explode"
    assert isinstance(exc_info.value.original_error, RuntimeError)
