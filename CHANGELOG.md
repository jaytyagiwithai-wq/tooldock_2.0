# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## 2.0.0 - 2026-07-25

### Added

- ToolDock Studio: a local contract explorer, JSON runner, result viewer,
  integration-snippet generator, portability report, and execution timeline.
- The installed `tooldock` launcher with `dev`, `doctor`, `manifest`, `call`,
  `api`, and `mcp` commands.
- Configurable `@dock.tool(...)` metadata for public names, descriptions, risk,
  idempotency, open-world behavior, and tags.
- Standard MCP safety annotations and OpenAPI `x-tooldock-policy` metadata.
- One cross-interface JSON manifest shared by Studio and automation.
- ToolDock Doctor with a deterministic score, structured findings, JSON
  output, and strict CI exit behavior.
- A bounded, thread-safe flight recorder that records status, source, and
  duration without retaining inputs or outputs.
- File-path registry loading in addition to importable Python modules.

### Changed

- Execution-source tracking now uses a context variable so existing
  `ToolDock.execute()` overrides remain compatible.
- The public release surface includes `build_studio`, `build_manifest`,
  `run_doctor`, `ToolPolicy`, and execution-record types.

## 1.0.0 - 2026-07-20

Initial public release.

### Added

- Explicit `@dock.tool` function registration.
- Runtime inspection of resolved type hints, defaults, docstrings, and async
  functions.
- Cached Pydantic input validation, JSON Schema, and strict output validation.
- Generated Typer CLI commands with structured output and exit-code handling.
- Generated FastAPI routes, OpenAPI metadata, and safe HTTP errors.
- MCP `tools/list` and `tools/call` over stdio with structured output and safe
  model-visible errors.
- Runnable examples, protocol integration tests, CI, and package verification.
