<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: docs

Agent docs are short commands that match the current public API.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| Tagged docs snippets are checked. | P1 | machine-backed | `uv run pytest tests/docs/test_snippets.py -q` (`docs-snippets`) |

Guardrail: Do not document a command, flag, or path that the public API, scaffold, or examples do not implement.
