# Contributing

Contributions should preserve ToolDock's central rule: adapters translate the
same function contract; they do not create independent execution paths.

## Setup

```console
git clone https://github.com/jaytyagiwithai-wq/tooldock_2.0.git
cd tooldock_2.0
uv sync --group dev
```

## Before opening a pull request

```console
uv run ruff format src tests examples
uv run ruff check src tests examples
uv run pytest -q
uv build
uv run twine check dist/*
```

Behavior changes need tests at the public boundary. CLI changes should use
Typer's test runner, REST changes should use an ASGI test client, and MCP changes
should use an official SDK client session. Transport code must call the shared
ToolDock executor rather than invoking registered functions directly.

Keep pull requests focused. Explain the user-facing behavior, compatibility
impact, and verification performed. New public APIs require documentation and a
changelog entry.
