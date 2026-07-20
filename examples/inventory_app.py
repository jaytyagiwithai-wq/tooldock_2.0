"""An asynchronous inventory lookup exposed through CLI and REST."""

import asyncio

from tooldock import ToolDock, build_api, build_cli


dock = ToolDock()


@dock.tool
async def fetch_inventory(
    item_id: int, warehouse: str = "primary"
) -> dict[str, int | str]:
    """Fetch an inventory record without blocking the async server loop."""
    await asyncio.sleep(0.01)
    return {
        "item_id": item_id,
        "warehouse": warehouse,
        "available": 24,
    }


cli = build_cli(dock)
api = build_api(dock, title="Inventory Tools")


if __name__ == "__main__":
    cli()
