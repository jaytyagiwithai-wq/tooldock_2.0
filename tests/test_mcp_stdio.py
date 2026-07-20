import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_example_mcp_server_works_over_real_stdio_transport() -> None:
    project_root = Path(__file__).resolve().parents[1]

    async def scenario() -> None:
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "examples.mcp_server"],
            cwd=project_root,
        )

        async with stdio_client(parameters) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                listed = await client.list_tools()
                result = await client.call_tool(
                    "calculate_shipping",
                    {"city": "Delhi", "weight": 2.5, "express": True},
                )

        assert [tool.name for tool in listed.tools] == ["calculate_shipping"]
        assert result.isError is False
        assert result.structuredContent == {"result": {"city": "Delhi", "price": 60.0}}

    asyncio.run(scenario())
