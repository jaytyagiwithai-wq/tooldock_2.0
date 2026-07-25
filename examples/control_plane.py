"""A small registry that demonstrates ToolDock 2.0 policy and Studio features."""

from tooldock import ToolDock


dock = ToolDock()


@dock.tool(
    risk="read",
    idempotent=True,
    open_world=False,
    tags=("orders",),
)
def find_order(order_id: int) -> dict[str, int | str]:
    """Find one order in the local demo catalog."""
    return {"order_id": order_id, "status": "packed", "customer": "Ada"}


@dock.tool(
    risk="write",
    idempotent=False,
    open_world=False,
    tags=("orders", "support"),
)
def add_order_note(order_id: int, note: str) -> dict[str, int | str]:
    """Add a support note to an order."""
    return {"order_id": order_id, "note": note, "status": "saved"}


@dock.tool(
    risk="destructive",
    idempotent=True,
    open_world=False,
    tags=("admin",),
)
def clear_demo_cache(region: str = "local") -> bool:
    """Clear one region of the disposable demo cache."""
    return bool(region)
