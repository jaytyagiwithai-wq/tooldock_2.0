# Engineering study notes

This document explains the decisions behind ToolDock 2.0. It is meant to be
read beside the source, not as a second API reference.

## A decorator is registration, not replacement

`@dock.tool` receives a function object at import time. ToolDock inspects it,
stores a `ToolSpec`, and returns the exact same function. Returning the original
object preserves normal calls, identity, testability, and tooling behavior.

The configurable form is a decorator factory:

```python
@dock.tool(risk="read")
def lookup(order_id: int) -> str:
    ...
```

Python first evaluates `dock.tool(risk="read")`. That call returns the inner
`register` function. Python then passes `lookup` to `register`.

The overloads in `facade.py` tell type checkers about both valid shapes. They do
not change runtime behavior.

## Inspection creates an intermediate representation

CLI, REST, and MCP are different protocols, so none should own the function
metadata. `ToolSpec` is the intermediate representation between Python and the
adapters:

```text
Python function -> ToolSpec -> CLI / REST / MCP / manifest
```

This is the same broad technique used by compilers: translate a rich source
into one stable internal model, then generate several targets.

Frozen dataclasses make that model value-like. An adapter cannot accidentally
rename a tool or change a default after another adapter has built a schema.

## Why the registry is explicit

Scanning a module and publishing every callable is convenient until a helper,
database function, or administrative operation becomes public by accident.
Decoration makes the registry an allowlist. This is both a developer-experience
choice and a security boundary.

## Dynamic Pydantic models

The number and types of fields are unknown until ToolDock sees a user function.
`pydantic.create_model()` lets the schema layer build a model class at runtime.

Each field definition is a two-tuple:

```python
(annotation, default)
```

An ellipsis in the default position means “required” to Pydantic. Here the
ellipsis is a real singleton object, not the `...` used informally to mean
“code omitted.”

Input models reject extra fields. Without `extra="forbid"`, a misspelled JSON
key could be silently discarded and give the caller false confidence.

Models are cached because schema compilation is repeated by discovery and
execution. The cache key includes both function identity and public tool name:
the same function can legally be registered under different names in separate
registries. Weak keys avoid keeping temporary functions alive forever, and the
lock protects concurrent API/MCP access.

## Validation is not serialization

Input validation turns raw JSON-like data into Python values. A nested mapping
may become a Pydantic model before the function runs.

Output validation checks that the function honored its return annotation.
Serialization happens afterward at the adapter boundary. Keeping these phases
separate prevents transport concerns from leaking into business logic.

## Sync and async share one execution path

`dock.execute()` is async because it must be able to await an async user
function. A sync function can still run inside it normally.

Adapters decide how to enter that async boundary:

- CLI owns a short-lived event loop with `asyncio.run()`.
- FastAPI keeps async endpoints on its loop and sends sync endpoints to a
  worker.
- MCP awaits async functions and explicitly sends sync functions to a worker
  thread so they cannot freeze protocol traffic.

There are not two validation implementations. Scheduling differs; contracts do
not.

## Context variables label calls without breaking subclasses

Version 2.0 needs to know whether a call came from CLI, REST, MCP, or Studio.
Adding a required `source` parameter to `execute()` would break subclasses that
override the 1.0 method.

A `ContextVar` carries the adapter label instead. Context variables are scoped
to the current async context, unlike a mutable global that concurrent requests
would overwrite. The adapter sets a token, executes the call, and resets the
token in `finally`.

## The flight recorder is intentionally incomplete

Operational tools often need call duration and status, but storing payloads can
capture credentials, personal data, or proprietary output. The recorder keeps
only metadata and uses a bounded `deque`.

A bound prevents a long-running process from growing memory forever. An
`RLock` makes appends, reads, and clears safe across API and MCP worker threads.
This is observability with a privacy budget.

## Policy is data, not enforcement

Risk, idempotency, and open-world behavior are facts only the tool author can
declare reliably. ToolDock transports those facts to OpenAPI, MCP, Studio, and
the manifest.

They are hints. A malicious client can ignore a badge, and an incorrect
declaration is still incorrect. Real authorization belongs inside or around the
function. Doctor's job is to expose missing decisions, not pretend to enforce
business permissions.

## Doctor tests portability, not Python correctness

A nested object is a perfectly valid REST or MCP input but may not map cleanly
to a native terminal argument. ToolDock does not reject that function globally.
The manifest marks CLI compatibility independently, and Doctor reports the
limitation.

This is an important adapter-design rule: one target's limitation should not
silently reduce the power of every other target.

## Dynamic loading and the installed command

`module:dock` uses `importlib.import_module()`. A `file.py:dock` reference uses
`spec_from_file_location()` and temporarily adds the file's parent directory to
`sys.path`, matching normal script behavior for sibling imports.

Importing a project executes its module-level code. That is why the launcher
only loads a reference the developer explicitly supplies; it never scans and
imports arbitrary files.

## Studio is another adapter

Studio does not call Python functions directly. Its invoke route goes back
through `dock.execute()`, preserving validation, output checks, redaction, and
history.

Browser content is rendered with `textContent`, not `innerHTML`. Values embedded
in the initial script escape `<`, `>`, and `&` so a project reference cannot
terminate the script tag. These details matter even for a local developer tool:
metadata may still come from an untrusted package.
