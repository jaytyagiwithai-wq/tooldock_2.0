"""Run a local ToolDock MCP server over stdio."""

from tooldock import ToolDock, build_mcp, run_mcp


dock = ToolDock()


@dock.tool
def calculate_shipping(
    city: str,
    weight: float,
    express: bool = False,
) -> dict[str, float | str]:
    """Calculate a shipping quote for a city and package weight."""
    city_multiplier = 1.2 if city.casefold() == "delhi" else 1.0
    speed_multiplier = 2.0 if express else 1.0
    price = weight * 10 * city_multiplier * speed_multiplier
    return {"city": city, "price": price}


server = build_mcp(dock, name="ToolDock shipping example")


if __name__ == "__main__":
    run_mcp(server)
