import asyncio

import pytest
from fastapi.testclient import TestClient
from mcp.shared.memory import create_connected_server_and_client_session
from pydantic import BaseModel

from tooldock import ToolDock, build_manifest, build_mcp, build_studio, run_doctor
from tooldock.errors import ToolExecutionError
from tooldock.history import execution_source


def test_configurable_decorator_adds_public_contract_metadata() -> None:
    dock = ToolDock()

    @dock.tool(
        name="find-order",
        description="Find one order without changing it.",
        risk="read",
        idempotent=True,
        open_world=False,
        tags=(" orders ", "orders", "support"),
    )
    def lookup(order_id: int) -> dict[str, int]:
        return {"order_id": order_id}

    spec = dock.get_spec("find-order")

    assert lookup(42) == {"order_id": 42}
    assert spec.function is lookup
    assert spec.description == "Find one order without changing it."
    assert spec.policy.to_dict() == {
        "risk": "read",
        "idempotent": True,
        "open_world": False,
        "tags": ["orders", "support"],
    }


def test_configurable_decorator_rejects_invalid_public_metadata() -> None:
    dock = ToolDock()

    with pytest.raises(ValueError, match="risk"):

        @dock.tool(risk="dangerous")  # type: ignore[arg-type]
        def invalid_risk() -> str:
            return "no"

    with pytest.raises(ValueError, match="Tool names"):

        @dock.tool(name="not a public name")
        def invalid_name() -> str:
            return "no"

    with pytest.raises(ValueError, match="tags"):

        @dock.tool(tags=("",))
        def invalid_tag() -> str:
            return "no"


def test_history_records_adapter_source_without_payloads() -> None:
    dock = ToolDock(history_size=2)

    @dock.tool
    def echo(secret: str) -> str:
        return secret

    with execution_source("studio"):
        assert asyncio.run(dock.execute("echo", {"secret": "never-store-me"})) == (
            "never-store-me"
        )
    asyncio.run(dock.execute("echo", {"secret": "second-secret"}))
    asyncio.run(dock.execute("echo", {"secret": "third-secret"}))

    records = dock.recent_calls()

    assert len(records) == 2
    assert records[0].source == "core"
    assert records[1].source == "core"
    assert "secret" not in records[0].to_dict()
    assert "output" not in records[0].to_dict()
    assert "never-store-me" not in repr(records)


def test_history_records_wrapped_failures() -> None:
    dock = ToolDock()

    @dock.tool
    def fail() -> str:
        raise RuntimeError("private detail")

    with pytest.raises(ToolExecutionError):
        asyncio.run(dock.execute("fail", {}))

    record = dock.recent_calls()[0]
    assert record.status == "error"
    assert record.error_type == "ToolExecutionError"


def test_manifest_unifies_cli_rest_mcp_schema_and_policy() -> None:
    dock = ToolDock()

    @dock.tool(risk="write", idempotent=True, tags=("orders",))
    def reserve(item: str, quantity: int = 1) -> bool:
        """Reserve inventory."""
        return True

    manifest = build_manifest(dock, title="Warehouse", api_prefix="/v2/actions")
    tool = manifest["tools"][0]

    assert manifest["tool_count"] == 1
    assert tool["input_schema"]["required"] == ["item"]
    assert tool["policy"]["risk"] == "write"
    assert tool["interfaces"]["cli"]["command"] == "reserve"
    assert tool["interfaces"]["rest"]["path"] == "/v2/actions/reserve"
    assert tool["interfaces"]["mcp"]["name"] == "reserve"


def test_doctor_finds_missing_docs_policy_and_cli_portability() -> None:
    class NestedInput(BaseModel):
        value: int

    dock = ToolDock()

    @dock.tool
    def incomplete(payload: NestedInput) -> int:
        return payload.value

    report = run_doctor(dock)
    codes = {finding.code for finding in report.findings}

    assert report.score == 35
    assert report.strict_pass is False
    assert codes == {
        "description.missing",
        "policy.idempotency_unknown",
        "policy.open_world_unknown",
        "policy.risk_unknown",
        "cli.incompatible",
    }


def test_doctor_passes_a_complete_portable_contract() -> None:
    dock = ToolDock()

    @dock.tool(risk="read", idempotent=True, open_world=False)
    def ping(value: str) -> str:
        """Return a health-check value."""
        return value

    report = run_doctor(dock)

    assert report.score == 100
    assert report.status == "healthy"
    assert report.strict_pass is True


def test_rest_and_mcp_receive_declared_safety_metadata() -> None:
    dock = ToolDock()

    @dock.tool(
        risk="destructive",
        idempotent=False,
        open_world=True,
        tags=("admin",),
    )
    def purge(item_id: int) -> bool:
        """Permanently delete an item."""
        return True

    operation = build_studio(dock).openapi()["paths"]["/tools/purge"]["post"]
    assert operation["tags"] == ["tools", "admin"]
    assert operation["x-tooldock-policy"]["risk"] == "destructive"

    async def scenario() -> None:
        async with create_connected_server_and_client_session(
            build_mcp(dock)
        ) as client:
            listed = await client.list_tools()

        annotations = listed.tools[0].annotations
        assert annotations is not None
        assert annotations.readOnlyHint is False
        assert annotations.destructiveHint is True
        assert annotations.idempotentHint is False
        assert annotations.openWorldHint is True

    asyncio.run(scenario())


def test_studio_serves_ui_invokes_tools_and_records_source() -> None:
    dock = ToolDock()

    @dock.tool(risk="read", idempotent=True, open_world=False)
    def total(price: float, quantity: int = 1) -> float:
        """Calculate an order total."""
        return price * quantity

    client = TestClient(build_studio(dock, title="Shop Tools", project_ref="shop:dock"))

    home = client.get("/__tooldock__")
    manifest = client.get("/__tooldock__/manifest")
    response = client.post(
        "/__tooldock__/invoke/total",
        json={"price": "2.5", "quantity": "4"},
    )
    calls = client.get("/__tooldock__/calls")

    assert home.status_code == 200
    assert "TOOLDOCK / STUDIO" in home.text
    assert "shop:dock" in home.text
    assert "window.location.origin" in home.text
    assert "http://127.0.0.1:8000" not in home.text
    assert manifest.json()["title"] == "Shop Tools"
    assert response.status_code == 200
    assert response.json() == {"result": 10.0}
    assert calls.json()[0]["source"] == "studio"
    assert "price" not in calls.text


def test_studio_safely_embeds_project_reference() -> None:
    dock = ToolDock()
    malicious = "</script><script>window.pwned=true</script>"

    home = TestClient(build_studio(dock, project_ref=malicious)).get("/__tooldock__")

    assert malicious not in home.text
    assert "\\u003c/script\\u003e" in home.text


def test_studio_uses_safe_errors_and_unknown_tool_status() -> None:
    dock = ToolDock()

    @dock.tool(risk="read")
    def explode() -> str:
        """Fail without leaking implementation details."""
        raise RuntimeError("private database password")

    client = TestClient(build_studio(dock), raise_server_exceptions=False)

    missing = client.post("/__tooldock__/invoke/missing", json={})
    failed = client.post("/__tooldock__/invoke/explode", json={})

    assert missing.status_code == 404
    assert failed.status_code == 500
    assert failed.json() == {"detail": "Tool 'explode' execution failed"}
    assert "password" not in failed.text


def test_schema_cache_distinguishes_public_names_for_one_function() -> None:
    def shared(value: int) -> int:
        """Return one value."""
        return value

    first = ToolDock()
    second = ToolDock()
    first.tool(name="first-name", risk="read")(shared)
    second.tool(name="second-name", risk="read")(shared)

    assert first.input_schema("first-name")["title"] == "first-name_input"
    assert second.input_schema("second-name")["title"] == "second-name_input"
