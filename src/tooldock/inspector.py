"""Small experiments for learning how ToolDock reads Python functions."""

import inspect
from collections.abc import Callable
from typing import Any, get_type_hints

from .specs import ParameterSpec, ToolSpec


def build_parameter_spec(
    name: str,
    parameter: inspect.Parameter,
) -> ParameterSpec:
    """Convert one inspected Parameter into ToolDock metadata."""
    has_no_default = parameter.default is inspect.Parameter.empty
    is_variadic = parameter.kind in {
        inspect.Parameter.VAR_POSITIONAL,
        inspect.Parameter.VAR_KEYWORD,
    }

    return ParameterSpec(
        name=name,
        annotation=parameter.annotation,
        default=parameter.default,
        kind=parameter.kind.name,
        required=has_no_default and not is_variadic,
    )


def inspect_function(func: Callable[..., Any]) -> ToolSpec:
    """Return structured information about a Python function."""
    if not inspect.isfunction(func):
        raise TypeError(
            "ToolDock expects a python function, but got a non-function input."
        )

    is_async = inspect.iscoroutinefunction(func)
    description = inspect.getdoc(func)
    signature = inspect.signature(func)

    resolved_annotations: dict[str, Any] = get_type_hints(
        func,
        include_extras=True,
    )

    parameter_details = []

    for name, parameter in signature.parameters.items():
        # inspect.Parameter objects are immutable. `replace()` returns a copy
        # carrying the resolved type, while `.get()` preserves the original
        # sentinel if this particular parameter has no annotation.
        resolved_parameter = parameter.replace(
            annotation=resolved_annotations.get(name, parameter.annotation)
        )
        parameter_spec = build_parameter_spec(name, resolved_parameter)
        parameter_details.append(parameter_spec)

    return ToolSpec(
        func.__name__,
        description if description is not None else "",
        func,
        tuple(parameter_details),
        resolved_annotations.get("return", signature.return_annotation),
        is_async,
    )
