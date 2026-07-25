import asyncio

from tooldock import (
    ToolDock,
    __version__,
    build_api,
    build_cli,
    build_manifest,
    build_mcp,
    build_studio,
    run_doctor,
)


def test_public_release_surface_and_version() -> None:
    assert __version__ == "2.0.0"
    assert callable(build_cli)
    assert callable(build_api)
    assert callable(build_mcp)
    assert callable(build_manifest)
    assert callable(build_studio)
    assert callable(run_doctor)


def test_tool_decorator_registers_and_preserves_function() -> None:
    dock = ToolDock()

    @dock.tool
    def greet(name: str) -> str:
        """Greet someone."""
        return f"Hello, {name}!"

    stored = dock.get_spec("greet")

    assert greet("Jay") == "Hello, Jay!"
    assert stored.function is greet
    assert stored.description == "Greet someone."


def test_lists_tools_and_exposes_input_schema() -> None:
    dock = ToolDock()

    @dock.tool
    def search(query: str, limit: int = 10) -> list[str]:
        return [query] * limit

    tools = dock.list_tools()
    schema = dock.input_schema("search")

    assert [tool.name for tool in tools] == ["search"]
    assert schema["properties"]["query"]["type"] == "string"
    assert schema["properties"]["limit"]["default"] == 10


def test_executes_registered_tool_through_public_api() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_total(price: float, quantity: int = 1) -> float:
        return price * quantity

    result = asyncio.run(
        dock.execute(
            "calculate_total",
            {"price": "2.5", "quantity": "4"},
        )
    )

    assert result == 10.0
