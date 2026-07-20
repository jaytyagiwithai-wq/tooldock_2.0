"""Execute registered ToolDock functions through the shared validation layer."""

from typing import Any

from pydantic import ValidationError

from .errors import (
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from .schema import validate_input, validate_output
from .specs import ToolSpec


async def execute_tool(spec: ToolSpec, raw_input: dict[str, Any]) -> Any:
    """Validate input and execute either a synchronous or asynchronous tool."""
    try:
        validated_input = validate_input(spec, raw_input)
    except ValidationError as error:
        raise ToolInputValidationError(spec.name, error) from error

    try:
        if spec.is_async:
            raw_output = await spec.function(**validated_input)
        else:
            raw_output = spec.function(**validated_input)
    except Exception as error:
        raise ToolExecutionError(spec.name, error) from error

    try:
        return validate_output(spec, raw_output)
    except ValidationError as error:
        raise ToolOutputValidationError(spec.name, error) from error
