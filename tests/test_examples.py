from pathlib import Path
from runpy import run_path


EXAMPLES = Path(__file__).parents[1] / "examples"


def test_examples_build_real_adapter_objects() -> None:
    inventory_api = run_path(EXAMPLES / "inventory_app.py")["api"]
    shipping_cli = run_path(EXAMPLES / "shipping_app.py")["cli"]
    text_dock = run_path(EXAMPLES / "text_app.py")["dock"]
    control_dock = run_path(EXAMPLES / "control_plane.py")["dock"]

    assert any(route.path == "/tools/fetch-inventory" for route in inventory_api.routes)
    assert shipping_cli.registered_commands[0].name == "calculate-shipping"
    assert [spec.name for spec in text_dock.list_tools()] == ["analyze_text"]
    assert [spec.policy.risk for spec in control_dock.list_tools()] == [
        "read",
        "write",
        "destructive",
    ]
