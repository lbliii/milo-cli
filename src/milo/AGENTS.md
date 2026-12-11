<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: core

One typed function is the CLI, MCP, schema, and llms.txt contract.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| invoke, call, call_raw, and MCP tools/call agree on command results. | P0 | machine-backed | `uv run pytest tests/test_command_contract.py -q` (`command-contract`) |

Guardrail: Do not add a runtime dependency, a top-level import in `src/milo/__init__.py`, or a second schema source.
