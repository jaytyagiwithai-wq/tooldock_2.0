"""Domain errors shared by ToolDock's transport adapters."""

from pydantic import ValidationError


class ToolDockError(Exception):
    """Base class for failures produced by ToolDock's core."""


class ToolValidationError(ToolDockError):
    """Attach a validation phase and original Pydantic error to a tool name."""

    phase: str

    def __init__(self, tool_name: str, validation_error: ValidationError) -> None:
        self.tool_name = tool_name
        self.validation_error = validation_error
        super().__init__(f"{self.phase} validation failed for tool '{tool_name}'")


class ToolInputValidationError(ToolValidationError):
    """Raw adapter input did not satisfy a registered tool contract."""

    phase = "Input"


class ToolOutputValidationError(ToolValidationError):
    """A function result did not satisfy its declared return annotation."""

    phase = "Output"


class ToolExecutionError(ToolDockError):
    """A registered function raised during execution."""

    def __init__(self, tool_name: str, original_error: Exception) -> None:
        self.tool_name = tool_name
        self.original_error = original_error
        super().__init__(f"Execution failed for tool '{tool_name}'")
