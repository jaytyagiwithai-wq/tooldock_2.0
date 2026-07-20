import pytest

from tooldock.registry import ToolRegistry


def calculate_shipping(city: str, weight: float) -> float:
    """Calculate a shipping price."""
    return weight * 10


def test_register_stores_spec_and_preserves_original_function() -> None:
    registry = ToolRegistry()

    returned = registry.register(calculate_shipping)
    stored = registry.get("calculate_shipping")

    assert returned is calculate_shipping
    assert stored.name == "calculate_shipping"
    assert stored.function is calculate_shipping


def test_register_works_as_a_decorator() -> None:
    registry = ToolRegistry()

    @registry.register
    def greet(name: str) -> str:
        """Greet someone."""
        return f"Hello, {name}!"

    assert greet("Jay") == "Hello, Jay!"
    assert registry.get("greet").function is greet


def test_register_rejects_duplicate_tool_names() -> None:
    registry = ToolRegistry()

    def repeated_tool(value: int) -> int:
        return value

    registry.register(repeated_tool)

    # Defining it again creates a different function object with the same name.
    def repeated_tool(value: int) -> int:
        return value * 2

    with pytest.raises(ValueError, match="already registered"):
        registry.register(repeated_tool)


def test_all_returns_specs_in_registration_order() -> None:
    registry = ToolRegistry()

    def first_tool() -> str:
        return "first"

    def second_tool() -> str:
        return "second"

    registry.register(first_tool)
    registry.register(second_tool)

    result = registry.all()

    assert isinstance(result, tuple)
    assert [spec.name for spec in result] == ["first_tool", "second_tool"]


def test_register_rejects_parameter_without_annotation() -> None:
    registry = ToolRegistry()

    def untyped_tool(value) -> str:
        return str(value)

    with pytest.raises(TypeError, match=r"value.*annotation"):
        registry.register(untyped_tool)


def test_register_rejects_missing_return_annotation() -> None:
    registry = ToolRegistry()

    def untyped_return(value: str):
        return value

    with pytest.raises(TypeError, match=r"return.*annotation"):
        registry.register(untyped_return)


def test_register_rejects_unsupported_parameter_kinds() -> None:
    registry = ToolRegistry()

    def positional_only(value: str, /) -> str:
        return value

    def variadic_positional(*values: str) -> tuple[str, ...]:
        return values

    def variadic_keyword(**values: str) -> dict[str, str]:
        return values

    unsupported_tools = (
        positional_only,
        variadic_positional,
        variadic_keyword,
    )

    for tool in unsupported_tools:
        with pytest.raises(TypeError, match=r"not supported"):
            registry.register(tool)
