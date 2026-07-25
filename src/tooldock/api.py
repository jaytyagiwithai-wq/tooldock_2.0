"""Generate a FastAPI application from registered ToolDock functions."""

import asyncio
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ._version import __version__
from .errors import (
    ToolExecutionError,
    ToolInputValidationError,
    ToolOutputValidationError,
)
from .facade import ToolDock
from .history import execution_source
from .schema import build_input_model
from .specs import ToolSpec


Endpoint = Callable[..., Any]


def _apply_endpoint_metadata(
    endpoint: Endpoint,
    spec: ToolSpec,
    input_model: type[BaseModel],
) -> None:
    """Give FastAPI the dynamic request and response contract to inspect."""
    endpoint.__name__ = f"{spec.name}_endpoint"
    endpoint.__doc__ = spec.description
    endpoint.__annotations__ = {
        "payload": input_model,
        "return": spec.return_annotation,
    }


def build_api_endpoint(dock: ToolDock, spec: ToolSpec) -> Endpoint:
    """Build one FastAPI endpoint that preserves sync/async scheduling."""
    input_model = build_input_model(spec)

    if spec.is_async:

        async def endpoint(payload: Any) -> Any:
            with execution_source("rest"):
                return await dock.execute(spec.name, dict(payload))

    else:

        def endpoint(payload: Any) -> Any:
            # FastAPI runs ordinary `def` endpoints in a worker thread. The
            # worker owns this short-lived loop, so the server loop is not
            # blocked by synchronous user code.
            with execution_source("rest"):
                return asyncio.run(dock.execute(spec.name, dict(payload)))

    _apply_endpoint_metadata(endpoint, spec, input_model)
    return endpoint


def _normalized_prefix(prefix: str) -> str:
    """Return either an empty prefix or one leading-slash path component."""
    stripped = prefix.strip("/")
    return f"/{stripped}" if stripped else ""


def build_api(
    dock: ToolDock,
    *,
    title: str = "ToolDock API",
    version: str = __version__,
    prefix: str = "/tools",
) -> FastAPI:
    """Build a FastAPI app exposing every currently registered tool."""
    app = FastAPI(title=title, version=version)
    route_prefix = _normalized_prefix(prefix)

    @app.exception_handler(ToolInputValidationError)
    async def handle_input_validation(
        _request: Request,
        error: ToolInputValidationError,
    ) -> JSONResponse:
        details = error.validation_error.errors(include_url=False)
        return JSONResponse(
            status_code=422,
            content={"detail": jsonable_encoder(details)},
        )

    @app.exception_handler(ToolOutputValidationError)
    async def handle_output_validation(
        _request: Request,
        error: ToolOutputValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": f"Tool '{error.tool_name}' produced invalid output"},
        )

    @app.exception_handler(ToolExecutionError)
    async def handle_execution_failure(
        _request: Request,
        error: ToolExecutionError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"detail": f"Tool '{error.tool_name}' execution failed"},
        )

    for spec in dock.list_tools():
        command_name = spec.name.replace("_", "-")
        path = f"{route_prefix}/{command_name}"
        summary = spec.description.splitlines()[0] if spec.description else spec.name

        policy = spec.policy.to_dict()
        app.add_api_route(
            path,
            build_api_endpoint(dock, spec),
            methods=["POST"],
            name=spec.name,
            operation_id=spec.name,
            summary=summary,
            description=spec.description or None,
            response_model=spec.return_annotation,
            responses={
                500: {"description": "Tool execution or output validation failed"}
            },
            tags=list(dict.fromkeys(("tools", *spec.policy.tags))),
            openapi_extra={"x-tooldock-policy": policy},
        )

    return app
