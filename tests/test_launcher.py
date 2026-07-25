from pathlib import Path

from typer.testing import CliRunner

from tooldock.launcher import app, load_dock


runner = CliRunner()


def write_project(path: Path, *, documented: bool = True) -> None:
    docstring = '    """Greet one person."""\n' if documented else ""
    path.write_text(
        "\n".join(
            [
                "from tooldock import ToolDock",
                "",
                "dock = ToolDock()",
                "",
                '@dock.tool(risk="read", idempotent=True, open_world=False)',
                "def greet(name: str) -> str:",
                f"{docstring}    return f'Hello, {{name}}!'",
                "",
            ]
        ),
        encoding="utf-8",
    )


def test_load_dock_supports_a_python_file_reference(tmp_path: Path) -> None:
    project = tmp_path / "my_tools.py"
    write_project(project)

    dock = load_dock(f"{project}:dock")

    assert dock.get_spec("greet").description == "Greet one person."


def test_file_reference_can_import_a_sibling_module(tmp_path: Path) -> None:
    helper = tmp_path / "helper.py"
    helper.write_text("MESSAGE = 'hello from sibling'\n", encoding="utf-8")
    project = tmp_path / "sibling_tools.py"
    project.write_text(
        "\n".join(
            [
                "from helper import MESSAGE",
                "from tooldock import ToolDock",
                "dock = ToolDock()",
                "@dock.tool",
                "def sibling() -> str:",
                '    """Read a sibling module."""',
                "    return MESSAGE",
            ]
        ),
        encoding="utf-8",
    )

    dock = load_dock(f"{project}:dock")

    assert dock.get_spec("sibling").function() == "hello from sibling"


def test_launcher_manifest_and_call_commands(tmp_path: Path) -> None:
    project = tmp_path / "my_tools.py"
    write_project(project)
    reference = f"{project}:dock"

    manifest = runner.invoke(app, ["manifest", reference])
    call = runner.invoke(
        app,
        ["call", reference, "greet", "--data", '{"name": "Jay"}'],
    )

    assert manifest.exit_code == 0
    assert '"tool_count": 1' in manifest.output
    assert call.exit_code == 0
    assert '"Hello, Jay!"' in call.output


def test_launcher_doctor_strict_sets_ci_friendly_exit_code(tmp_path: Path) -> None:
    project = tmp_path / "incomplete_tools.py"
    write_project(project, documented=False)

    result = runner.invoke(app, ["doctor", f"{project}:dock", "--strict"])

    assert result.exit_code == 1
    assert "description" in result.output.lower()


def test_launcher_rejects_invalid_reference() -> None:
    result = runner.invoke(app, ["manifest", "not-a-reference"])

    assert result.exit_code == 2
    assert "Expected a reference" in result.output
