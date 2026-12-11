<!-- generated from .stewards/manifest.toml — edit the manifest, not this file -->

# Steward: testing

Test helpers assert observable render, saga, and MCP results.

| Invariant | Sev | Backing | Proof |
| --- | --- | --- | --- |
| assert_saga fails if the saga stops before the expected steps. | P1 | machine-backed | `uv run pytest tests/test_testing.py -q` (`testing-helpers`) |

Guardrail: Do not bless a snapshot mismatch without naming the contract that changed.
