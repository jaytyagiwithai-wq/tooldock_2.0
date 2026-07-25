"""Build runtime validation models from transport-independent tool metadata."""

from threading import RLock
from typing import Any
from weakref import WeakKeyDictionary

from pydantic import BaseModel, ConfigDict, TypeAdapter, create_model

from .specs import ParameterSpec, ToolSpec


_INPUT_MODEL_CACHE: WeakKeyDictionary[Any, dict[str, type[BaseModel]]] = (
    WeakKeyDictionary()
)
_OUTPUT_MODEL_CACHE: WeakKeyDictionary[Any, dict[str, type[BaseModel]]] = (
    WeakKeyDictionary()
)
_OUTPUT_ADAPTER_CACHE: WeakKeyDictionary[Any, TypeAdapter[Any]] = WeakKeyDictionary()
_CACHE_LOCK = RLock()


def build_field_definition(parameter: ParameterSpec) -> tuple[Any, Any]:
    """Convert one parameter into Pydantic's (annotation, default) format."""
    return (
        parameter.annotation,
        ... if parameter.required is True else parameter.default,
    )


def build_field_definitions(spec: ToolSpec) -> dict[str, tuple[Any, Any]]:
    """Build Pydantic field definitions for all parameters in one tool."""
    field_definitions: dict[str, tuple[Any, Any]] = {}

    for parameter in spec.parameters:
        field_definitions[parameter.name] = build_field_definition(parameter)

    return field_definitions


def build_input_model(spec: ToolSpec) -> type[BaseModel]:
    """Create a Pydantic model class for one tool's inputs."""
    with _CACHE_LOCK:
        cached = _INPUT_MODEL_CACHE.get(spec.function, {}).get(spec.name)
        if cached is not None:
            return cached

    model_name = f"{spec.name}_input"
    field_definitions = build_field_definitions(spec)
    model = create_model(
        model_name,
        __config__=ConfigDict(extra="forbid"),
        **field_definitions,
    )

    with _CACHE_LOCK:
        models = _INPUT_MODEL_CACHE.setdefault(spec.function, {})
        existing = models.get(spec.name)
        if existing is not None:
            return existing
        models[spec.name] = model

    return model


def build_input_schema(spec: ToolSpec) -> dict[str, Any]:
    """Return the JSON Schema describing one tool's accepted inputs."""
    model = build_input_model(spec)
    return model.model_json_schema()


def build_output_model(spec: ToolSpec) -> type[BaseModel]:
    """Create the object envelope required by MCP structured output."""
    with _CACHE_LOCK:
        cached = _OUTPUT_MODEL_CACHE.get(spec.function, {}).get(spec.name)
        if cached is not None:
            return cached

    model = create_model(
        f"{spec.name}_output",
        __config__=ConfigDict(extra="forbid"),
        result=(spec.return_annotation, ...),
    )

    with _CACHE_LOCK:
        models = _OUTPUT_MODEL_CACHE.setdefault(spec.function, {})
        existing = models.get(spec.name)
        if existing is not None:
            return existing
        models[spec.name] = model

    return model


def build_output_schema(spec: ToolSpec) -> dict[str, Any]:
    """Return JSON Schema for MCP's structured {"result": ...} envelope."""
    return build_output_model(spec).model_json_schema()


def validate_input(spec: ToolSpec, raw_input: dict[str, Any]) -> dict[str, Any]:
    """Return clean function kwargs after validating raw adapter input."""
    model = build_input_model(spec)
    validated = model.model_validate(raw_input)
    return {
        field_name: getattr(validated, field_name)
        for field_name in type(validated).model_fields
    }


def get_output_adapter(spec: ToolSpec) -> TypeAdapter[Any]:
    """Return the cached validator/serializer for a tool's output contract."""
    with _CACHE_LOCK:
        adapter = _OUTPUT_ADAPTER_CACHE.get(spec.function)
        if adapter is None:
            adapter = TypeAdapter(spec.return_annotation)
            _OUTPUT_ADAPTER_CACHE[spec.function] = adapter

    return adapter


def validate_output(spec: ToolSpec, raw_output: Any) -> Any:
    """Validate a function result against its declared return annotation."""
    return get_output_adapter(spec).validate_python(raw_output, strict=True)


def serialize_output(spec: ToolSpec, output: Any) -> Any:
    """Convert a validated result into JSON-compatible Python values."""
    return get_output_adapter(spec).dump_python(output, mode="json")
