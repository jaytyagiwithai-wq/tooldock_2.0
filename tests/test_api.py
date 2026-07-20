import asyncio

from fastapi.testclient import TestClient
from pydantic import BaseModel

from tooldock import ToolDock, build_api


def test_api_generates_routes_and_openapi_schema() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_shipping(
        city: str,
        weight: float,
        express: bool = False,
    ) -> float:
        """Calculate a shipping price."""
        return weight * (20 if express else 10)

    app = build_api(dock, title="Shipping API", version="1.2.3")
    client = TestClient(app)

    response = client.get("/openapi.json")
    document = response.json()
    operation = document["paths"]["/tools/calculate-shipping"]["post"]

    assert response.status_code == 200
    assert document["info"] == {"title": "Shipping API", "version": "1.2.3"}
    assert operation["operationId"] == "calculate_shipping"
    assert operation["summary"] == "Calculate a shipping price."


def test_api_uses_package_version_by_default() -> None:
    app = build_api(ToolDock())

    assert app.version == "1.0.0"


def test_api_executes_sync_tool_with_validated_json_body() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_total(price: float, quantity: int = 1) -> float:
        return price * quantity

    client = TestClient(build_api(dock))
    response = client.post(
        "/tools/calculate-total",
        json={"price": "2.5", "quantity": "4"},
    )

    assert response.status_code == 200
    assert response.json() == 10.0


def test_api_executes_async_tool() -> None:
    dock = ToolDock()

    @dock.tool
    async def fetch_status(item_id: int) -> dict[str, int | str]:
        await asyncio.sleep(0)
        return {"item_id": item_id, "status": "ready"}

    client = TestClient(build_api(dock))
    response = client.post("/tools/fetch-status", json={"item_id": "42"})

    assert response.status_code == 200
    assert response.json() == {"item_id": 42, "status": "ready"}


def test_api_supports_nested_objects_that_cli_cannot_represent() -> None:
    class Order(BaseModel):
        item: str
        quantities: dict[str, int]

    dock = ToolDock()

    @dock.tool
    def count_order(order: Order) -> int:
        return sum(order.quantities.values())

    client = TestClient(build_api(dock))
    response = client.post(
        "/tools/count-order",
        json={"order": {"item": "keyboard", "quantities": {"blue": 2, "red": 3}}},
    )

    assert response.status_code == 200
    assert response.json() == 5


def test_api_rejects_invalid_body_before_function_execution() -> None:
    calls: list[float] = []
    dock = ToolDock()

    @dock.tool
    def charge_card(amount: float) -> str:
        calls.append(amount)
        return "charged"

    client = TestClient(build_api(dock))
    response = client.post("/tools/charge-card", json={"amount": "invalid"})

    assert response.status_code == 422
    assert calls == []
    assert response.json()["detail"][0]["loc"][-1] == "amount"


def test_api_hides_output_contract_details_behind_server_error() -> None:
    dock = ToolDock()

    @dock.tool
    def broken_count() -> int:
        return "wrong"  # type: ignore[return-value]

    client = TestClient(build_api(dock), raise_server_exceptions=False)
    response = client.post("/tools/broken-count", json={})

    assert response.status_code == 500
    assert response.json() == {"detail": "Tool 'broken_count' produced invalid output"}


def test_api_hides_runtime_exception_details() -> None:
    dock = ToolDock()

    @dock.tool
    def reveal_secret() -> str:
        raise RuntimeError("database password was visible here")

    client = TestClient(build_api(dock), raise_server_exceptions=False)
    response = client.post("/tools/reveal-secret", json={})

    assert response.status_code == 500
    assert response.json() == {"detail": "Tool 'reveal_secret' execution failed"}
    assert "password" not in response.text


def test_api_supports_custom_route_prefix() -> None:
    dock = ToolDock()

    @dock.tool
    def ping() -> str:
        return "pong"

    client = TestClient(build_api(dock, prefix="/v1/actions/"))
    response = client.post("/v1/actions/ping", json={})

    assert response.status_code == 200
    assert response.json() == "pong"
