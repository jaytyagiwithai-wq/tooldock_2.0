import pytest
from pydantic import BaseModel, ValidationError

from tooldock.inspector import inspect_function
from tooldock.schema import (
    build_field_definition,
    build_field_definitions,
    build_input_model,
    build_input_schema,
    build_output_model,
    build_output_schema,
    serialize_output,
    validate_input,
    validate_output,
)


def search_inventory(query: str, limit: int = 10) -> list[str]:
    """Search inventory records."""
    return [query] * limit


def test_builds_required_field_definition() -> None:
    spec = inspect_function(search_inventory)
    query_parameter = spec.parameters[0]

    result = build_field_definition(query_parameter)

    assert result[0] is str
    assert result[1] is Ellipsis


def test_builds_defaulted_field_definition() -> None:
    spec = inspect_function(search_inventory)
    limit_parameter = spec.parameters[1]

    result = build_field_definition(limit_parameter)

    assert result == (int, 10)


def test_builds_field_definitions_for_all_parameters() -> None:
    spec = inspect_function(search_inventory)

    result = build_field_definitions(spec)

    assert result == {
        "query": (str, ...),
        "limit": (int, 10),
    }


def test_builds_runtime_input_model() -> None:
    spec = inspect_function(search_inventory)

    model = build_input_model(spec)

    assert issubclass(model, BaseModel)
    assert model.model_fields["query"].is_required() is True
    assert model.model_fields["limit"].default == 10


def test_reuses_compiled_input_model_for_same_function() -> None:
    spec = inspect_function(search_inventory)

    first = build_input_model(spec)
    second = build_input_model(spec)

    assert first is second


def test_validates_and_coerces_raw_input() -> None:
    spec = inspect_function(search_inventory)

    clean_input = validate_input(
        spec,
        {"query": "keyboard", "limit": "3"},
    )

    assert clean_input == {"query": "keyboard", "limit": 3}
    assert isinstance(clean_input["limit"], int)


def test_validation_preserves_nested_python_objects_for_function_calls() -> None:
    class SearchFilter(BaseModel):
        categories: list[str]

    def filtered_search(filter: SearchFilter) -> list[str]:
        return filter.categories

    spec = inspect_function(filtered_search)
    clean_input = validate_input(
        spec,
        {"filter": {"categories": ["keyboards", "mice"]}},
    )

    assert isinstance(clean_input["filter"], SearchFilter)
    assert clean_input["filter"].categories == ["keyboards", "mice"]


def test_rejects_missing_required_input() -> None:
    spec = inspect_function(search_inventory)

    with pytest.raises(ValidationError) as exc_info:
        validate_input(spec, {"limit": 3})

    error = exc_info.value.errors()[0]
    assert error["loc"] == ("query",)
    assert error["type"] == "missing"


def test_rejects_input_with_invalid_type() -> None:
    spec = inspect_function(search_inventory)

    with pytest.raises(ValidationError) as exc_info:
        validate_input(spec, {"query": "keyboard", "limit": "many"})

    error = exc_info.value.errors()[0]
    assert error["loc"] == ("limit",)
    assert error["type"] == "int_parsing"


def test_rejects_unexpected_input() -> None:
    spec = inspect_function(search_inventory)

    with pytest.raises(ValidationError) as exc_info:
        validate_input(spec, {"query": "keyboard", "unexpected": True})

    error = exc_info.value.errors()[0]
    assert error["loc"] == ("unexpected",)
    assert error["type"] == "extra_forbidden"


def test_builds_json_schema_for_tool_inputs() -> None:
    spec = inspect_function(search_inventory)

    schema = build_input_schema(spec)

    assert schema["type"] == "object"
    assert schema["properties"]["query"]["type"] == "string"
    assert schema["properties"]["limit"]["type"] == "integer"
    assert schema["properties"]["limit"]["default"] == 10
    assert schema["required"] == ["query"]
    assert schema["additionalProperties"] is False


def test_strictly_validates_annotated_output() -> None:
    def item_count() -> int:
        return 42

    spec = inspect_function(item_count)

    assert validate_output(spec, 42) == 42

    with pytest.raises(ValidationError):
        validate_output(spec, "42")


def test_builds_mcp_output_envelope_schema() -> None:
    class SearchResult(BaseModel):
        items: list[str]

    def search() -> SearchResult:
        return SearchResult(items=["keyboard"])

    spec = inspect_function(search)
    model = build_output_model(spec)
    schema = build_output_schema(spec)

    assert model.model_fields["result"].is_required() is True
    assert schema["type"] == "object"
    assert schema["required"] == ["result"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["result"]["$ref"] == "#/$defs/SearchResult"


def test_serializes_validated_output_for_json_transports() -> None:
    class SearchResult(BaseModel):
        items: list[str]

    def search() -> SearchResult:
        return SearchResult(items=["keyboard"])

    spec = inspect_function(search)
    output = validate_output(spec, SearchResult(items=["keyboard"]))

    assert serialize_output(spec, output) == {"items": ["keyboard"]}
