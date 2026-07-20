# Changelog

This project follows [Semantic Versioning](https://semver.org/).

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
