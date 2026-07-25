# ToolDock

[![CI](https://github.com/jaytyagiwithai-wq/tooldock_2.0/actions/workflows/ci.yml/badge.svg)](https://github.com/jaytyagiwithai-wq/tooldock_2.0/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**One typed Python function. Every way it needs to ship.**

ToolDock turns an explicitly registered function into a native CLI command, a
validated REST endpoint, and an MCP tool. Version 2.0 adds a local control plane
that lets you inspect, test, diagnose, and copy integration code for all three.

```text
typed function ──> one contract ──┬── CLI
                                  ├── REST + OpenAPI
                                  ├── MCP + safety hints
                                  └── Tool Studio
```

## See it in 60 seconds

Install from GitHub while the `tooldock-ai` PyPI release is being prepared:

```console
pip install "tooldock-ai @ git+https://github.com/jaytyagiwithai-wq/tooldock_2.0.git"
```

Create `tools.py`:

```python
from tooldock import ToolDock

dock = ToolDock()


@dock.tool(
    risk="read",
    idempotent=True,
    open_world=False,
    tags=("shipping",),
)
def calculate_shipping(
    city: str,
    weight: float,
    express: bool = False,
) -> float:
    """Calculate a shipping quote."""
    rate = 20 if express else 10
    return weight * rate
```

Launch the control plane:

```console
tooldock dev tools.py:dock
```

Open `http://127.0.0.1:8000/__tooldock__`. ToolDock Studio gives you:

- a generated JSON input workspace and live result viewer;
- copy-ready CLI, `curl`, and MCP client configuration;
- a portability score with concrete contract findings;
- declared risk badges and confirmation before destructive calls;
- a privacy-safe flight recorder that never stores arguments or results;
- the REST API at `/tools/...`, OpenAPI at `/openapi.json`, and Swagger at
  `/docs` in the same process.

No generated wrapper files. No second source of truth.

## The installed command

Every command accepts either `module:dock` or `path/to/file.py:dock`.

```console
# Visual Studio + REST API
tooldock dev tools.py:dock

# CI-friendly portability and safety check
tooldock doctor tools.py:dock --strict

# Complete machine-readable contract
tooldock manifest tools.py:dock

# Structured one-off invocation
tooldock call tools.py:dock calculate_shipping \
  --data '{"city":"Delhi","weight":2.5,"express":true}'

# REST-only server
tooldock api tools.py:dock

# MCP stdio server
tooldock mcp tools.py:dock
```

`doctor --strict` exits with status 1 until every tool has a description,
complete safety hints, and a CLI-compatible signature. Use `--json` when
another program needs the report.

## One contract, four surfaces

ToolDock reads the function name, resolved type hints, default values,
docstring, return annotation, async status, and declared policy once.
Pydantic then supplies the shared runtime input and output boundary.

| Surface | What ToolDock generates |
| --- | --- |
| CLI | Typer commands, arguments, options, help, output, and exit codes |
| REST | FastAPI routes, request models, response contracts, and OpenAPI |
| MCP | Tool discovery, structured results, safe errors, and policy hints |
| Studio | Manifest explorer, live runner, Doctor, snippets, and call timings |

Nested objects can be exposed through REST, MCP, and Studio even when Typer
cannot represent them naturally. Doctor reports that limitation instead of
blocking the other interfaces.

## Policies travel with the function

AI clients need more than a schema. They need to know what a tool can do.

```python
@dock.tool(
    name="delete-order",
    description="Permanently delete one order.",
    risk="destructive",
    idempotent=True,
    open_world=False,
    tags=("orders", "admin"),
)
def delete_order(order_id: int) -> bool:
    ...
```

The same policy appears in:

- standard MCP `ToolAnnotations`;
- the OpenAPI operation as `x-tooldock-policy`;
- Studio risk badges and destructive-call confirmation;
- the portable JSON manifest;
- Doctor's contract checks.

Policies are declarative hints, not authorization. Authentication, business
permissions, and user confirmation still belong in application code.

## Use the adapters directly

The small builder API remains available when your application owns its entry
points:

```python
from tooldock import build_api, build_cli, build_mcp, build_studio
from tools import dock

cli = build_cli(dock)
api = build_api(dock, title="Shipping API")
mcp_server = build_mcp(dock, name="Shipping Tools")
studio = build_studio(dock, title="Shipping Control Plane")
```

All adapters take a registry snapshot when built. Register tools first.

## Contract and failure guarantees

- Registration is an allowlist; ToolDock never exposes every callable in a
  module.
- Inputs are validated and coerced before user code runs.
- Return values are checked strictly against their declared annotation.
- Sync functions are moved off MCP's protocol event loop.
- REST and MCP hide exception text and invalid returned values.
- Studio call history is bounded, in memory, and contains no payload data.
- Positional-only parameters, `*args`, `**kwargs`, and missing annotations fail
  registration because they cannot form a dependable portable contract.

| Failure | CLI | REST | MCP |
| --- | --- | --- | --- |
| Invalid input | Message, exit 2 | HTTP 422 | Correctable tool error |
| Invalid function output | Message, exit 1 | Safe HTTP 500 | Safe tool error |
| Function exception | Message, exit 1 | Safe HTTP 500 | Safe tool error |

## Examples and docs

- [Control-plane showcase](examples/control_plane.py)
- [Studio and Doctor](docs/studio.md)
- [Architecture](docs/architecture.md)
- [Engineering study notes](docs/engineering-notes.md)
- [Public API](docs/api-reference.md)
- [MCP integration](docs/mcp.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Development

```console
git clone https://github.com/jaytyagiwithai-wq/tooldock_2.0.git
cd tooldock_2.0
uv sync --group dev
uv run ruff check src tests examples
uv run ruff format --check src tests examples
uv run pytest -q
uv build
uv run twine check dist/*
```

The suite includes real MCP client/server and child-process round trips in
addition to Studio, launcher, adapter, schema, and error-boundary tests.

ToolDock requires Python 3.11 or newer and is available under the
[MIT License](LICENSE). The distribution is named `tooldock-ai`; the import and
installed command are both `tooldock`.
