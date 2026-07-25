"""Generate a Typer CLI from registered ToolDock functions."""

import asyncio
import json
from collections.abc import Callable
from functools import wraps
from typing import Any

import typer
from typer.main import get_command

from .errors import (
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from .facade import ToolDock
from .history import execution_source
from .schema import serialize_output
from .specs import ToolSpec


def format_cli_output(spec: ToolSpec, output: Any) -> str | None:
    """Convert a validated Python result into human-readable terminal text."""
    json_value = serialize_output(spec, output)

    if json_value is None:
        return None
    if isinstance(json_value, str):
        return json_value

    return json.dumps(json_value, ensure_ascii=False, indent=2)


def print_validation_error(
    error: ToolInputValidationError | ToolOutputValidationError,
) -> None:
    """Render structured Pydantic details without exposing a traceback."""
    typer.echo(str(error), err=True)

    for detail in error.validation_error.errors(include_url=False):
        location = ".".join(str(part) for part in detail["loc"])
        if not location:
            location = "return value"
        typer.echo(f"- {location}: {detail['msg']}", err=True)


def build_command_callback(
    dock: ToolDock,
    spec: ToolSpec,
) -> Callable[..., Any]:
    """Create one safe wrapper whose visible signature matches the tool."""

    @wraps(spec.function)
    def command(**raw_input: Any) -> None:
        try:
            with execution_source("cli"):
                output = asyncio.run(dock.execute(spec.name, raw_input))
        except ToolInputValidationError as error:
            print_validation_error(error)
            raise typer.Exit(code=2) from None
        except ToolOutputValidationError as error:
            print_validation_error(error)
            raise typer.Exit(code=1) from None
        except ToolExecutionError as error:
            original = error.original_error
            typer.echo(
                f"Tool '{spec.name}' failed: {type(original).__name__}: {original}",
                err=True,
            )
            raise typer.Exit(code=1) from None
        except Exception as error:
            typer.echo(
                f"Tool '{spec.name}' failed: {type(error).__name__}: {error}",
                err=True,
            )
            raise typer.Exit(code=1) from None

        rendered_output = format_cli_output(spec, output)
        if rendered_output is not None:
            typer.echo(rendered_output)

    return command


def validate_cli_callback(spec: ToolSpec, callback: Callable[..., Any]) -> None:
    """Fail while building if Typer cannot represent a tool's signature."""
    probe = typer.Typer()
    probe.command()(callback)

    try:
        get_command(probe)
    except RuntimeError as error:
        raise TypeError(
            f"Tool '{spec.name}' cannot be exposed through the CLI: {error}"
        ) from error


def build_cli(dock: ToolDock) -> typer.Typer:
    """Build a Typer application containing all currently registered tools."""
    app = typer.Typer(no_args_is_help=True)

    # A root callback keeps this app in command-group mode even when ToolDock
    # currently contains only one registered command.
    @app.callback()
    def root() -> None:
        """Run registered ToolDock functions from the terminal."""

    for spec in dock.list_tools():
        callback = build_command_callback(dock, spec)
        validate_cli_callback(spec, callback)
        command_name = spec.name.replace("_", "-")
        app.command(
            name=command_name,
            help=spec.description,
        )(callback)

    return app
