"""Structured output formatting from one ordinary text-analysis function."""

from tooldock import ToolDock, build_api, build_cli


dock = ToolDock()


@dock.tool
def analyze_text(text: str, lowercase: bool = False) -> dict[str, int | str]:
    """Count characters and words in a piece of text."""
    normalized = text.lower() if lowercase else text
    return {
        "text": normalized,
        "characters": len(normalized),
        "words": len(normalized.split()),
    }


cli = build_cli(dock)
api = build_api(dock, title="Text Tools")


if __name__ == "__main__":
    cli()
