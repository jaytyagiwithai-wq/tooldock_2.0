import asyncio

import pytest
from click.utils import strip_ansi
from pydantic import BaseModel, ValidationError
from typer.testing import CliRunner

from tooldock import ToolDock, build_cli
from tooldock.errors import ToolInputValidationError


runner = CliRunner()


def test_build_cli_discovers_commands_and_preserves_signature() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_shipping(
        city: str,
        weight: float,
        express: bool = False,
    ) -> float:
        """Calculate a shipping price."""
        return weight * 10

    app = build_cli(dock)

    root_help = runner.invoke(app, ["--help"])
    command_help = runner.invoke(app, ["calculate-shipping", "--help"])
    root_output = strip_ansi(root_help.output)
    command_output = strip_ansi(command_help.output)

    assert root_help.exit_code == 0
    assert "calculate-shipping" in root_output
    assert "Calculate a shipping price." in root_output

    assert command_help.exit_code == 0
    assert "city" in command_output
    assert "weight" in command_output
    assert "--express" in command_output


def test_cli_executes_sync_tool_and_prints_scalar_output() -> None:
    dock = ToolDock()

    @dock.tool
    def calculate_total(price: float, quantity: int = 1) -> float:
        return price * quantity

    result = runner.invoke(
        build_cli(dock),
        ["calculate-total", "2.5", "--quantity", "4"],
    )

    assert result.exit_code == 0
    assert result.output.strip() == "10.0"


def test_cli_executes_async_tool() -> None:
    dock = ToolDock()

    @dock.tool
    async def fetch_status(item_id: int) -> str:
        await asyncio.sleep(0)
        return f"item-{item_id}-ready"

    result = runner.invoke(build_cli(dock), ["fetch-status", "42"])

    assert result.exit_code == 0
    assert result.output.strip() == "item-42-ready"


def test_cli_accepts_repeated_list_arguments() -> None:
    dock = ToolDock()

    @dock.tool
    def join_tags(tags: list[str]) -> str:
        return ",".join(tags)

    result = runner.invoke(build_cli(dock), ["join-tags", "red", "blue"])

    assert result.exit_code == 0
    assert result.output.strip() == "red,blue"


def test_cli_prints_structured_output_as_json() -> None:
    dock = ToolDock()

    @dock.tool
    def inventory_status(item_id: int) -> dict[str, int | str]:
        return {"item_id": item_id, "status": "ready"}

    result = runner.invoke(build_cli(dock), ["inventory-status", "7"])

    assert result.exit_code == 0
    assert '"item_id": 7' in result.output
    assert '"status": "ready"' in result.output


def test_cli_prints_nothing_for_none_output() -> None:
    dock = ToolDock()

    @dock.tool
    def perform_cleanup() -> None:
        return None

    result = runner.invoke(build_cli(dock), ["perform-cleanup"])

    assert result.exit_code == 0
    assert result.output == ""


def test_cli_reports_runtime_failure_with_exit_code_one() -> None:
    dock = ToolDock()

    @dock.tool
    def explode() -> str:
        raise RuntimeError("boom")

    result = runner.invoke(build_cli(dock), ["explode"])

    assert result.exit_code == 1
    assert "Tool 'explode' failed" in result.output
    assert "RuntimeError: boom" in result.output


def test_cli_reports_output_contract_failure_with_exit_code_one() -> None:
    dock = ToolDock()

    @dock.tool
    def broken_count() -> int:
        return "wrong"  # type: ignore[return-value]

    result = runner.invoke(build_cli(dock), ["broken-count"])

    assert result.exit_code == 1
    assert "Output validation failed" in result.output
    assert "return value" in result.output


def test_cli_rejects_invalid_terminal_type_before_execution() -> None:
    dock = ToolDock()
    calls: list[float] = []

    @dock.tool
    def calculate_tax(amount: float) -> float:
        calls.append(amount)
        return amount * 0.1

    result = runner.invoke(build_cli(dock), ["calculate-tax", "not-a-number"])

    assert result.exit_code == 2
    assert calls == []


def test_cli_maps_core_input_validation_to_exit_code_two() -> None:
    class InputData(BaseModel):
        limit: int

    class RejectingDock(ToolDock):
        async def execute(self, name: str, raw_input: dict[str, object]) -> object:
            try:
                InputData.model_validate({"limit": "not-an-integer"})
            except ValidationError as error:
                raise ToolInputValidationError(name, error) from error

            raise AssertionError("The invalid fixture should always raise")

    dock = RejectingDock()

    @dock.tool
    def set_limit(limit: int) -> int:
        return limit

    result = runner.invoke(build_cli(dock), ["set-limit", "1"])

    assert result.exit_code == 2
    assert "Input validation failed" in result.output
    assert "limit" in result.output


def test_build_cli_rejects_annotations_typer_cannot_represent() -> None:
    dock = ToolDock()

    @dock.tool
    def total_counts(counts: dict[str, int]) -> int:
        return sum(counts.values())

    with pytest.raises(TypeError, match=r"total_counts.*dict"):
        build_cli(dock)
