import asyncio
import time
from typing import Any

from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import BaseModel

from tooldock import ToolDock, build_mcp


def test_mcp_advertises_only_tools_and_lists_tooldock_contract() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_total(price: float, quantity: int = 1) -> float:
        """Calculate a total price."""
        return price * quantity

    async def scenario() -> None:
        server = build_mcp(dock, name="shop-tools", version="1.2.3")
        capabilities = server.create_initialization_options().capabilities
        async with create_connected_server_and_client_session(server) as client:
            result = await client.list_tools()

        assert capabilities.tools is not None
        assert capabilities.tools.listChanged is False
        assert capabilities.resources is None
        assert capabilities.prompts is None
        assert len(result.tools) == 1
        tool = result.tools[0]
        assert tool.name == "calculate_total"
        assert tool.description == "Calculate a total price."
        assert tool.inputSchema == dock.input_schema("calculate_total")
        assert tool.outputSchema is not None
        assert tool.outputSchema["properties"]["result"]["type"] == "number"

    asyncio.run(scenario())


def test_mcp_executes_sync_tool_with_coercion_and_structured_output() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_total(price: float, quantity: int = 1) -> float:
        return price * quantity

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            result = await client.call_tool(
                "calculate_total",
                {"price": "2.5", "quantity": "4"},
            )

        assert result.isError is False
        assert result.structuredContent == {"result": 10.0}
        assert result.content[0].type == "text"
        assert result.content[0].text == "10.0"  # type: ignore[union-attr]

    asyncio.run(scenario())


def test_mcp_runs_sync_tool_off_the_protocol_event_loop() -> None:
    dock = ToolDock()

    @dock.tool
    def slow_sync_tool() -> str:
        time.sleep(0.05)
        return "done"

    async def scenario() -> None:
        heartbeat_ran = False

        async def heartbeat() -> None:
            nonlocal heartbeat_ran
            await asyncio.sleep(0.01)
            heartbeat_ran = True

        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            call_task = asyncio.create_task(client.call_tool("slow_sync_tool", {}))
            heartbeat_task = asyncio.create_task(heartbeat())
            await asyncio.gather(call_task, heartbeat_task)

        assert heartbeat_ran is True
        assert call_task.result().isError is False

    asyncio.run(scenario())


def test_mcp_awaits_async_tool_and_serializes_nested_model() -> None:
    class Status(BaseModel):
        item_id: int
        state: str

    dock = ToolDock()

    @dock.tool
    async def fetch_status(item_id: int) -> Status:
        await asyncio.sleep(0)
        return Status(item_id=item_id, state="ready")

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            result = await client.call_tool("fetch_status", {"item_id": "42"})

        assert result.isError is False
        assert result.structuredContent == {"result": {"item_id": 42, "state": "ready"}}

    asyncio.run(scenario())


def test_mcp_invalid_input_never_executes_function_or_echoes_value() -> None:
    calls: list[int] = []
    dock = ToolDock()

    @dock.tool
    def charge_card(amount: int) -> str:
        calls.append(amount)
        return "charged"

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            result = await client.call_tool("charge_card", {"amount": "private-value"})

        assert result.isError is True
        assert calls == []
        text = result.content[0].text  # type: ignore[union-attr]
        assert "Invalid input" in text
        assert "amount" in text
        assert "private-value" not in text

    asyncio.run(scenario())


def test_mcp_rejects_tools_registered_after_adapter_snapshot() -> None:
    dock = ToolDock()

    @dock.tool
    def first() -> str:
        return "first"

    server = build_mcp(dock)

    @dock.tool
    def late_tool() -> str:
        return "late"

    async def scenario() -> None:
        async with create_connected_server_and_client_session(server) as client:
            listed = await client.list_tools()
            result = await client.call_tool("late_tool", {})

        assert [tool.name for tool in listed.tools] == ["first"]
        assert result.isError is True
        assert result.content[0].text == "Unknown tool 'late_tool'"  # type: ignore[union-attr]

    asyncio.run(scenario())


def test_mcp_redacts_runtime_output_and_serialization_failures() -> None:
    dock = ToolDock()

    @dock.tool
    def reveal_secret() -> str:
        raise RuntimeError("database password was visible here")

    @dock.tool
    def broken_count() -> int:
        return "secret output"  # type: ignore[return-value]

    @dock.tool
    def unserializable() -> Any:
        return object()

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            runtime = await client.call_tool("reveal_secret", {})
            output = await client.call_tool("broken_count", {})
            serialization = await client.call_tool("unserializable", {})

        runtime_text = runtime.content[0].text  # type: ignore[union-attr]
        output_text = output.content[0].text  # type: ignore[union-attr]
        serialization_text = serialization.content[0].text  # type: ignore[union-attr]
        assert runtime.isError is True
        assert runtime_text == "Tool 'reveal_secret' execution failed"
        assert "password" not in runtime_text
        assert output.isError is True
        assert output_text == "Tool 'broken_count' produced invalid output"
        assert "secret output" not in output_text
        assert serialization.isError is True
        assert serialization_text == "Tool 'unserializable' produced invalid output"

    asyncio.run(scenario())


def test_mcp_serializes_none_scalar_list_dict_and_model_outputs() -> None:
    class Payload(BaseModel):
        value: int

    dock = ToolDock()

    @dock.tool
    def nothing() -> None:
        return None

    @dock.tool
    def scalar() -> int:
        return 7

    @dock.tool
    def items() -> list[str]:
        return ["a", "b"]

    @dock.tool
    def mapping() -> dict[str, int]:
        return {"count": 2}

    @dock.tool
    def model() -> Payload:
        return Payload(value=3)

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            results = {
                name: await client.call_tool(name, {})
                for name in ("nothing", "scalar", "items", "mapping", "model")
            }

        assert results["nothing"].content == []
        assert results["nothing"].structuredContent == {"result": None}
        assert results["scalar"].structuredContent == {"result": 7}
        assert results["items"].structuredContent == {"result": ["a", "b"]}
        assert results["mapping"].structuredContent == {"result": {"count": 2}}
        assert results["model"].structuredContent == {"result": {"value": 3}}

    asyncio.run(scenario())
