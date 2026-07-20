import inspect
from typing import Any

import pytest

from tooldock.inspector import build_parameter_spec, inspect_function
from tooldock.specs import ParameterSpec, ToolSpec


def top_level_field(result: Any, field_name: str) -> Any:
    """Temporary migration helper accepting the old dict or new ToolSpec."""
    if isinstance(result, dict):
        return result[field_name]
    return getattr(result, field_name)


def calculate_shipping(city: str, weight: float) -> float:
    """Calculate a shipping price."""
    return weight * 10


def undocumented_function(value: str) -> str:
    return value


def search_inventory(query: str, limit: int = 10) -> list[str]:
    """Search inventory records."""
    return [query] * limit


def optional_label(label: str | None = None) -> str | None:
    return label


def mixed_parameters(
    source: str,
    /,
    count: int = 1,
    *tags: str,
    enabled: bool = True,
    **metadata: str,
) -> None:
    return None


async def fetch_inventory(item_id: int) -> dict[str, int]:
    return {"item_id": item_id}


def no_return_annotation(value: str):
    return value


def test_extracts_function_name() -> None:
    result = inspect_function(calculate_shipping)

    assert top_level_field(result, "name") == "calculate_shipping"


def test_extracts_function_description() -> None:
    result = inspect_function(calculate_shipping)

    assert top_level_field(result, "description") == "Calculate a shipping price."


def test_normalizes_missing_docstring_to_empty_description() -> None:
    result = inspect_function(undocumented_function)

    assert top_level_field(result, "description") == ""


def test_extracts_parameter_names_and_annotations_in_definition_order() -> None:
    result = inspect_function(calculate_shipping)

    parameters = top_level_field(result, "parameters")

    assert [item.name for item in parameters] == ["city", "weight"]
    assert [item.annotation for item in parameters] == [str, float]


def test_extracts_parameter_defaults_and_required_status() -> None:
    result = inspect_function(search_inventory)
    query, limit = top_level_field(result, "parameters")

    assert query.default is inspect.Parameter.empty
    assert query.required is True

    assert limit.default == 10
    assert limit.required is False


def test_none_is_preserved_as_a_real_optional_default() -> None:
    result = inspect_function(optional_label)
    label = top_level_field(result, "parameters")[0]

    assert label.default is None
    assert label.required is False


def test_extracts_all_parameter_kinds() -> None:
    result = inspect_function(mixed_parameters)

    assert [item.kind for item in top_level_field(result, "parameters")] == [
        "POSITIONAL_ONLY",
        "POSITIONAL_OR_KEYWORD",
        "VAR_POSITIONAL",
        "KEYWORD_ONLY",
        "VAR_KEYWORD",
    ]


def test_variadic_parameters_are_not_required() -> None:
    result = inspect_function(mixed_parameters)
    parameters = top_level_field(result, "parameters")

    assert parameters[2].kind == "VAR_POSITIONAL"
    assert parameters[2].required is False
    assert parameters[4].kind == "VAR_KEYWORD"
    assert parameters[4].required is False


def test_extracts_and_preserves_return_annotation() -> None:
    typed = inspect_function(calculate_shipping)
    untyped = inspect_function(no_return_annotation)

    assert top_level_field(typed, "return_annotation") is float
    assert top_level_field(untyped, "return_annotation") is inspect.Signature.empty


def test_detects_async_functions() -> None:
    assert top_level_field(inspect_function(fetch_inventory), "is_async") is True
    assert top_level_field(inspect_function(calculate_shipping), "is_async") is False


def test_rejects_non_function_input_with_clear_error() -> None:
    with pytest.raises(TypeError, match="function"):
        inspect_function(42)


def test_builds_one_parameter_spec() -> None:
    parameter = inspect.signature(search_inventory).parameters["query"]

    result = build_parameter_spec("query", parameter)

    assert isinstance(result, ParameterSpec)
    assert result.name == "query"
    assert result.annotation is str
    assert result.default is inspect.Parameter.empty
    assert result.required is True
    assert result.kind == "POSITIONAL_OR_KEYWORD"


def test_inspector_collects_parameter_spec_objects() -> None:
    result = inspect_function(calculate_shipping)

    parameters = top_level_field(result, "parameters")

    assert isinstance(parameters, (list, tuple))
    assert all(isinstance(item, ParameterSpec) for item in parameters)


def test_inspector_returns_tool_spec_with_original_function() -> None:
    result = inspect_function(calculate_shipping)

    assert isinstance(result, ToolSpec)
    assert result.function is calculate_shipping
    assert isinstance(result.parameters, tuple)


def test_resolves_string_annotations_into_real_types() -> None:
    def count_items(items: "list[str]") -> "int":
        return len(items)

    result = inspect_function(count_items)

    assert result.parameters[0].annotation == list[str]
    assert result.return_annotation is int
