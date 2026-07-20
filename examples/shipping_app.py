"""One synchronous function exposed through ToolDock's CLI and REST adapters."""

from tooldock import ToolDock, build_api, build_cli


dock = ToolDock()


@dock.tool
def calculate_shipping(
    city: str,
    weight: float,
    express: bool = False,
) -> float:
    """Calculate a simple shipping price."""
    city_multiplier = 1.2 if city.casefold() == "delhi" else 1.0
    speed_multiplier = 2.0 if express else 1.0
    return weight * 10 * city_multiplier * speed_multiplier


cli = build_cli(dock)
api = build_api(dock, title="Shipping Tools")


if __name__ == "__main__":
    cli()
