<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: examples

Examples are copy paths, and the README index names the ones that exist.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| Every example is referenced from the root README. | P1 | machine-backed | `uv run pytest tests/docs/test_readme_example_index.py -q` (`example-index`) |

Guardrail: Keep examples on the default install: no private paths, tokens, or extra runtime dependencies.
