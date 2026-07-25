"""Installed command for launching any ToolDock registry."""

import hashlib
import importlib
import importlib.util
import json
import sys
from pathlib import Path

import typer
import uvicorn

from .api import build_api
from .doctor import run_doctor
from .facade import ToolDock
from .history import execution_source
from .manifest import build_manifest
from .mcp import build_mcp, run_mcp
from .schema import serialize_output
from .studio import build_studio


app = typer.Typer(
    no_args_is_help=True,
    help="Launch one typed Python registry as CLI, REST, MCP, and Studio.",
)


def load_dock(reference: str) -> ToolDock:
    """Load ``module:attribute`` or ``path/to/file.py:attribute``."""
    module_ref, separator, attribute = reference.rpartition(":")
    if not separator or not module_ref or not attribute:
        raise ValueError("Expected a reference like 'my_app:dock'")

    path = Path(module_ref)
    if path.suffix == ".py" or path.exists():
        resolved = path.expanduser().resolve()
        if not resolved.is_file():
            raise ValueError(f"Python file does not exist: {resolved}")
        digest = hashlib.sha256(str(resolved).encode()).hexdigest()[:12]
        module_name = f"_tooldock_project_{resolved.stem}_{digest}"
        spec = importlib.util.spec_from_file_location(module_name, resolved)
        if spec is None or spec.loader is None:
            raise ValueError(f"Could not import Python file: {resolved}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        parent = str(resolved.parent)
        inserted_path = parent not in sys.path
        if inserted_path:
            sys.path.insert(0, parent)
        try:
            spec.loader.exec_module(module)
        finally:
            if inserted_path:
                sys.path.remove(parent)
    else:
        module = importlib.import_module(module_ref)

    dock = getattr(module, attribute, None)
    if not isinstance(dock, ToolDock):
        raise TypeError(f"'{reference}' does not point to a ToolDock instance")
    return dock


def _load_or_exit(reference: str) -> ToolDock:
    try:
        return load_dock(reference)
    except Exception as error:
        typer.echo(f"Could not load {reference}: {error}", err=True)
        raise typer.Exit(code=2) from None


@app.command()
def dev(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
    host: str = typer.Option("127.0.0.1", help="Studio bind host"),
    port: int = typer.Option(8000, min=1, max=65535, help="Studio bind port"),
) -> None:
    """Open the REST API and visual Tool Studio in one local process."""
    dock = _load_or_exit(reference)
    studio = build_studio(dock, title=reference, project_ref=reference)
    typer.echo(f"ToolDock Studio: http://{host}:{port}/__tooldock__")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        typer.echo(
            "Warning: Studio has no built-in authentication; "
            "do not expose it to an untrusted network.",
            err=True,
        )
    uvicorn.run(studio, host=host, port=port)


@app.command("doctor")
def doctor_command(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
    strict: bool = typer.Option(False, help="Exit 1 when any finding remains"),
    json_output: bool = typer.Option(
        False, "--json", help="Emit machine-readable JSON"
    ),
) -> None:
    """Score tool portability, descriptions, and declared safety metadata."""
    report = run_doctor(_load_or_exit(reference))
    if json_output:
        typer.echo(json.dumps(report.to_dict(), indent=2))
    else:
        typer.echo(f"ToolDock Doctor: {report.score}/100 · {report.status}")
        for finding in report.findings:
            target = f" [{finding.tool_name}]" if finding.tool_name else ""
            typer.echo(f"- {finding.severity.upper()}{target} {finding.message}")
    if strict and not report.strict_pass:
        raise typer.Exit(code=1)


@app.command("manifest")
def manifest_command(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
) -> None:
    """Print the complete cross-interface contract as JSON."""
    typer.echo(json.dumps(build_manifest(_load_or_exit(reference)), indent=2))


@app.command()
def call(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
    tool_name: str = typer.Argument(..., help="Registered public tool name"),
    data: str = typer.Option("{}", help="Input as a JSON object"),
) -> None:
    """Invoke one tool from structured JSON."""
    dock = _load_or_exit(reference)
    try:
        payload = json.loads(data)
        if not isinstance(payload, dict):
            raise ValueError("Input JSON must be an object")
        spec = dock.get_spec(tool_name)
        import asyncio

        with execution_source("cli"):
            output = asyncio.run(dock.execute(tool_name, payload))
        typer.echo(json.dumps(serialize_output(spec, output), indent=2))
    except Exception as error:
        typer.echo(f"Call failed: {error}", err=True)
        raise typer.Exit(code=1) from None


@app.command()
def api(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
    host: str = typer.Option("127.0.0.1", help="API bind host"),
    port: int = typer.Option(8000, min=1, max=65535, help="API bind port"),
) -> None:
    """Serve every registered tool as a REST API."""
    uvicorn.run(build_api(_load_or_exit(reference)), host=host, port=port)


@app.command()
def mcp(
    reference: str = typer.Argument(
        ..., help="Registry as module:dock or file.py:dock"
    ),
) -> None:
    """Serve every registered tool over MCP stdio."""
    run_mcp(build_mcp(_load_or_exit(reference)))


def main() -> None:
    """Run the installed ``tooldock`` command."""
    app()


if __name__ == "__main__":
    main()
