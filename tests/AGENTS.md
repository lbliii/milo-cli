<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: tests

The suite is the proof that CLI, MCP, schema, and free-threading stay aligned.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| The suite runs with PYTHON_GIL=0. | P0 | machine-backed | `PYTHON_GIL=0 uv run pytest tests/ -q --tb=short --timeout=120` (`gil-tests`) |

Guardrail: Do not synchronize concurrency tests with sleeps or loosen a flaky assertion without a root cause.
